"""Pluggable router: text in -> route + adapter + confidence out. Not an LLM.

A route is a label (e.g. `sql`) that points to an adapter. Which labels exist, what examples or patterns define them,
which adapter each one uses, and what happens when the router is unsure are all in `configs/serve/router.yaml`.
New classification methods plug in with `@register("name")` and a class with `fit()` and `scores()`.
"""
from __future__ import annotations

import json
import pathlib
import re
import statistics
import time
from dataclasses import dataclass, field

import yaml


@dataclass
class Route:
    name: str
    adapter: str
    train: list[str] = field(default_factory=list)  # jsonl files; the first user message of each line is an example
    examples: list[str] = field(default_factory=list)  # inline example prompts
    patterns: list[str] = field(default_factory=list)  # regexes (keywords backend)


@dataclass
class RouterConfig:
    backend: str = "tfidf-logreg"
    fallback: str = "base"  # adapter used when the router is unsure ("base" or an adapter name)
    min_confidence: float = 0.5
    window: int = 1  # how many of the latest user messages the router reads
    options: dict = field(default_factory=dict)
    routes: list[Route] = field(default_factory=list)


@dataclass
class Decision:
    route: str | None
    adapter: str
    confidence: float
    ms: float
    fell_back: bool
    scores: dict

    def to_dict(self) -> dict:
        return {"route": self.route, "adapter": self.adapter, "confidence": round(self.confidence, 4),
                "ms": round(self.ms, 3), "fell_back": self.fell_back,
                "scores": {k: round(v, 4) for k, v in self.scores.items()}}


BACKENDS: dict[str, type] = {}


def register(name: str):
    def deco(cls):
        BACKENDS[name] = cls
        return cls
    return deco


def load_router(path) -> RouterConfig:
    return config_from_dict(yaml.safe_load(pathlib.Path(path).read_text()) or {})


def config_from_dict(raw: dict) -> RouterConfig:
    routes = [Route(name=str(r["name"]), adapter=str(r["adapter"]), train=list(r.get("train") or []),
                    examples=list(r.get("examples") or []), patterns=list(r.get("patterns") or []))
              for r in raw.get("routes") or []]
    return RouterConfig(backend=raw.get("backend", "tfidf-logreg"), fallback=str(raw.get("fallback", "base")),
                        min_confidence=float(raw.get("min_confidence", 0.5)), window=int(raw.get("window", 1)),
                        options=dict(raw.get("options") or {}), routes=routes)


def problems(rc: RouterConfig, adapter_names: set[str]) -> list[str]:
    """Config mistakes that should stop startup. `adapter_names` = enabled adapters (base is always allowed)."""
    out, ok = [], adapter_names | {"base"}
    if rc.backend not in BACKENDS:
        out.append(f"unknown backend {rc.backend!r} (have {sorted(BACKENDS)})")
    if rc.fallback not in ok:
        out.append(f"fallback {rc.fallback!r} is not 'base' or an enabled adapter")
    names = [r.name for r in rc.routes]
    if len(set(names)) != len(names):
        out.append("duplicate route names")
    for r in rc.routes:
        if r.adapter not in ok:
            out.append(f"route {r.name!r} uses adapter {r.adapter!r}, which is not enabled in adapters.yaml")
        if rc.backend == "keywords" and not r.patterns:
            out.append(f"route {r.name!r} has no patterns")
        for pat in r.patterns:
            try:
                re.compile(pat)
            except re.error as e:
                out.append(f"route {r.name!r}: bad regex {pat!r}: {e}")
        if rc.backend != "keywords" and not (r.train or r.examples):
            out.append(f"route {r.name!r} has no train files or examples")
    if rc.backend != "keywords" and len(rc.routes) < 2:
        out.append("a classifier needs at least two routes")
    return out


def message_text(m: dict) -> str:
    c = m.get("content", "")
    if isinstance(c, list):
        return " ".join(p.get("text", "") for p in c if isinstance(p, dict))
    return str(c or "")


def routing_text(messages: list[dict], window: int = 1) -> str:
    users = [message_text(m) for m in messages if m.get("role") == "user"]
    return "\n".join(users[-max(1, window):])


def load_examples(route: Route, root: pathlib.Path) -> list[str]:
    texts = list(route.examples)
    for f in route.train:
        p = pathlib.Path(f)
        p = p if p.is_absolute() else root / p
        for line in p.read_text().splitlines():
            if not line.strip():
                continue
            obj = json.loads(line)
            if obj.get("text"):
                texts.append(obj["text"])
                continue
            users = [message_text(m) for m in obj.get("messages", []) if m.get("role") == "user"]
            if users:
                texts.append(users[0])
    return texts


@register("tfidf-logreg")
class TfidfLogReg:
    """Word + character TF-IDF features into logistic regression. Trains in well under a second on a few hundred prompts."""

    def fit(self, data: dict[str, list[str]], routes: list[Route], options: dict) -> None:
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.linear_model import LogisticRegression
        from sklearn.pipeline import FeatureUnion, make_pipeline

        x = [t for name in data for t in data[name]]
        y = [name for name in data for _ in data[name]]
        vec = FeatureUnion([
            ("w", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)),
            ("c", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True)),
        ])
        self.pipe = make_pipeline(vec, LogisticRegression(C=float(options.get("C", 10.0)), max_iter=2000))
        self.pipe.fit(x, y)

    def scores(self, text: str) -> dict[str, float]:
        p = self.pipe.predict_proba([text])[0]
        return {str(c): float(v) for c, v in zip(self.pipe.classes_, p)}


@register("keywords")
class Keywords:
    """No training: a route's score is the share of regex matches that belong to it. Good for explicit contexts."""

    def fit(self, data, routes: list[Route], options: dict) -> None:
        flags = 0 if options.get("case_sensitive") else re.IGNORECASE
        self.rules = {r.name: [re.compile(p, flags) for p in r.patterns] for r in routes}

    def scores(self, text: str) -> dict[str, float]:
        hits = {n: sum(len(p.findall(text)) for p in ps) for n, ps in self.rules.items()}
        total = sum(hits.values())
        return {n: h / total for n, h in hits.items() if h} if total else {}


class Router:
    def __init__(self, cfg: RouterConfig, backend):
        self.cfg, self.backend = cfg, backend
        self.adapter_of = {r.name: r.adapter for r in cfg.routes}

    @classmethod
    def from_config(cls, cfg: RouterConfig, root=".") -> "Router":
        root = pathlib.Path(root)
        backend = BACKENDS[cfg.backend]()
        data = {r.name: load_examples(r, root) for r in cfg.routes} if cfg.backend != "keywords" else {}
        backend.fit(data, cfg.routes, cfg.options)
        return cls(cfg, backend)

    def route(self, text: str) -> Decision:
        t0 = time.perf_counter()
        scores = self.backend.scores(text)
        top, conf = (max(scores.items(), key=lambda kv: kv[1]) if scores else (None, 0.0))
        fell_back = top is None or conf < self.cfg.min_confidence
        adapter = self.cfg.fallback if fell_back else self.adapter_of[top]
        return Decision(None if fell_back else top, adapter, conf, (time.perf_counter() - t0) * 1000, fell_back, scores)


def evaluate(router: Router, items: list[tuple[str, str]], thresholds=(0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9)) -> dict:
    """items = (prompt, true route). Returns accuracy, confusion, per-threshold coverage/accuracy, latency."""
    rows, ms = [], []
    for text, label in items:
        d = router.route(text)
        ms.append(d.ms)
        top = max(d.scores.items(), key=lambda kv: kv[1]) if d.scores else (None, 0.0)
        rows.append((label, top[0], top[1]))
    labels = sorted({r[0] for r in rows} | {r[1] for r in rows if r[1]})
    confusion = {a: {b: 0 for b in labels} for a in labels}
    for true, pred, _ in rows:
        if pred:
            confusion[true][pred] += 1
    by_t = {}
    for t in thresholds:
        kept = [r for r in rows if r[1] and r[2] >= t]
        by_t[t] = {"coverage": len(kept) / len(rows), "accuracy": (sum(r[0] == r[1] for r in kept) / len(kept)) if kept else None}
    return {"n": len(rows), "accuracy": sum(r[0] == r[1] for r in rows) / len(rows), "labels": labels,
            "confusion": confusion, "by_threshold": by_t,
            "ms_median": statistics.median(ms), "ms_p95": sorted(ms)[max(0, int(len(ms) * 0.95) - 1)]}

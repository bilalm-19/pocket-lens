"""pass@1 per domain with Wilson 95% intervals, failure-tag counts, and latency summaries."""
from __future__ import annotations

import math
import statistics
from collections import Counter


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    m = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return ((c - m) / d, (c + m) / d)


def percentile(values: list[float], q: float) -> float | None:
    if not values:
        return None
    v = sorted(values)
    if len(v) == 1:
        return v[0]
    pos = (len(v) - 1) * q
    lo, hi = math.floor(pos), math.ceil(pos)
    return v[lo] + (v[hi] - v[lo]) * (pos - lo)


def _quality(rows: list[dict]) -> dict:
    n = len(rows)
    k = sum(1 for r in rows if r["passed"])
    lo, hi = wilson(k, n)
    return {
        "n": n,
        "passed": k,
        "pass_at_1": (k / n) if n else None,
        "ci95": [round(lo, 4), round(hi, 4)],
        "failures": dict(Counter(r["tag"] for r in rows if not r["passed"])),
    }


def _lat(values: list[float]) -> dict:
    return {
        "median": statistics.median(values) if values else None,
        "p95": percentile(values, 0.95),
        "n": len(values),
    }


def summarize(records: list[dict]) -> dict:
    domains = sorted({r["domain"] for r in records})
    quality = {d: _quality([r for r in records if r["domain"] == d]) for d in domains}
    quality["overall"] = _quality(records)
    ok = [r for r in records if r.get("tag") != "request_error"]
    latency = {
        "total_s": _lat([r["total_s"] for r in ok]),
        "ttft_s": _lat([r["ttft_s"] for r in ok if r.get("ttft_s") is not None]),
        "router_ms": _lat([r["router_ms"] for r in ok if r.get("router_ms") is not None]),
        "gen_tok_s": _lat([r["gen_tok_s"] for r in ok if r.get("gen_tok_s") is not None]),
        "first_request_total_s": ok[0]["total_s"] if ok else None,
        "request_errors": len(records) - len(ok),
    }
    return {"quality": quality, "latency": latency}


def _f(x, nd=3):
    return "n/a" if x is None else f"{x:.{nd}f}"


def render_markdown(meta: dict, summary: dict) -> str:
    q, lat = summary["quality"], summary["latency"]
    lines = [
        f"# Run {meta['run_id']}",
        "",
        f"- name: {meta['name']}  |  split: {meta['split']}  |  tasks: {meta['n_tasks']}  |  eval hash: `{meta['dataset_hash']}`",
        f"- git: `{meta['git']}`  |  endpoint: {meta['endpoint']}  |  model: {meta['model']}",
        "",
        "## Quality (pass@1, Wilson 95% CI)",
        "",
        "| domain | n | passed | pass@1 | 95% CI | failures |",
        "|---|---|---|---|---|---|",
    ]
    for d, v in q.items():
        lines.append(
            f"| {d} | {v['n']} | {v['passed']} | {_f(v['pass_at_1'], 3)} | {v['ci95'][0]:.2f}-{v['ci95'][1]:.2f} | "
            f"{', '.join(f'{k}:{c}' for k, c in sorted(v['failures'].items())) or '-'} |"
        )
    lines += [
        "",
        "## Latency (client wall clock; request in -> last token out)",
        "",
        "| metric | median | p95 | n |",
        "|---|---|---|---|",
        f"| total (s) | {_f(lat['total_s']['median'])} | {_f(lat['total_s']['p95'])} | {lat['total_s']['n']} |",
        f"| TTFT (s) | {_f(lat['ttft_s']['median'])} | {_f(lat['ttft_s']['p95'])} | {lat['ttft_s']['n']} |",
        f"| router (ms) | {_f(lat['router_ms']['median'], 1)} | {_f(lat['router_ms']['p95'], 1)} | {lat['router_ms']['n']} |",
        f"| generation (tok/s) | {_f(lat['gen_tok_s']['median'], 1)} | {_f(lat['gen_tok_s']['p95'], 1)} | {lat['gen_tok_s']['n']} |",
        "",
        f"First (cold) request total: {_f(lat['first_request_total_s'])} s. Request errors: {lat['request_errors']}.",
        "",
    ]
    return "\n".join(lines)

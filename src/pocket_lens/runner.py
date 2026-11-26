"""Run the eval: prompt an endpoint for every task, grade the answer in the sandbox, write results to results/runs/."""
from __future__ import annotations

import datetime as dt
import json
import pathlib
import subprocess
import sys

import httpx
import yaml

from . import client, graders, scoring
from .tasks import Task, dataset_hash, load_tasks

SYSTEM_PROMPTS = {
    "python": "You are a coding assistant. Reply with Python code in a single ```python code block. "
    "Short comments are fine; no other prose.",
    "sql": "You are a coding assistant. Reply with a SQLite query in a single ```sql code block. No other prose.",
    "shell": "You are a coding assistant. Reply with a bash script in a single ```bash code block. No other prose.",
}


def _git_state() -> str:
    try:
        sha = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
        dirty = subprocess.run(["git", "status", "--porcelain"], capture_output=True, text=True).stdout.strip()
        return sha + ("+dirty" if dirty else "")
    except Exception:
        return "unknown"


def _versions() -> dict:
    """Library versions the sandbox uses: expected values in tests depend on them."""
    out = {"python": sys.version.split()[0]}
    for mod in ("pandas", "numpy", "sklearn", "matplotlib"):
        try:
            out[mod] = __import__(mod).__version__
        except Exception:
            out[mod] = None
    return out


def _server_props(endpoint: str) -> dict:
    """Best effort: llama-server exposes /props with the loaded model and chat template info."""
    try:
        base = endpoint.rstrip("/").removesuffix("/v1")
        r = httpx.get(base + "/props", timeout=5)
        if r.status_code == 200:
            d = r.json()
            return {"model_path": d.get("model_path"), "build_info": d.get("build_info")}
    except Exception:
        pass
    return {}


def build_messages(task: Task, cfg: dict) -> list[dict]:
    system = {**SYSTEM_PROMPTS, **cfg.get("system_prompts", {})}[task.runner]
    return [{"role": "system", "content": system}, {"role": "user", "content": task.prompt}]


def run_eval(cfg: dict, tasks_root, out_root, split="dev", domain=None, limit=None, log=sys.stderr) -> pathlib.Path:
    tasks = load_tasks(tasks_root, split=split, domain=domain)
    if limit:
        tasks = tasks[:limit]
    if not tasks:
        raise SystemExit("no tasks matched")
    run_id = f"{dt.datetime.now():%Y%m%d-%H%M%S}-{cfg['name']}"
    run_dir = pathlib.Path(out_root) / run_id
    run_dir.mkdir(parents=True, exist_ok=False)
    meta = {
        "run_id": run_id,
        "name": cfg["name"],
        "system": cfg.get("system", cfg["name"]),  # base | mixed | routed (for the scoreboard)
        "split": split,
        "domain": domain,
        "n_tasks": len(tasks),
        "dataset_hash": dataset_hash(tasks_root),
        "git": _git_state(),
        "endpoint": cfg["endpoint"],
        "model": cfg.get("model", ""),
        "server": _server_props(cfg["endpoint"]),
        "versions": _versions(),
        "started": dt.datetime.now().isoformat(timespec="seconds"),
    }
    (run_dir / "config.yaml").write_text(yaml.safe_dump(cfg, sort_keys=False))

    records = []
    with open(run_dir / "outputs.jsonl", "w") as out:
        for i, task in enumerate(tasks, 1):
            comp = client.chat(
                cfg["endpoint"],
                cfg.get("model", ""),
                build_messages(task, cfg),
                temperature=cfg.get("temperature", 0.0),
                seed=cfg.get("seed", 0),
                max_tokens=cfg.get("max_tokens", 1024),
                extra_body=cfg.get("extra_body"),
                headers=cfg.get("headers"),
                timeout=cfg.get("timeout_s", 300),
            )
            if comp.error:
                outcome = graders.Outcome(False, "request_error", comp.error, None)
            else:
                outcome = graders.grade(task, comp.text)
            rec = {
                "id": task.id,
                "domain": task.domain,
                "split": task.split,
                "persona": task.persona,
                "passed": outcome.passed,
                "tag": outcome.tag,
                "detail": outcome.detail,
                "response": comp.text,
                "code": outcome.code,
                "exec_s": round(outcome.exec_seconds, 3),
                "total_s": round(comp.total, 4),
                "ttft_s": None if comp.ttft is None else round(comp.ttft, 4),
                "router_ms": comp.router_ms,
                "completion_tokens": comp.completion_tokens,
                "gen_tok_s": None if comp.gen_tok_s is None else round(comp.gen_tok_s, 2),
                "finish_reason": comp.finish_reason,
            }
            records.append(rec)
            out.write(json.dumps(rec) + "\n")
            out.flush()
            mark = "PASS" if outcome.passed else f"FAIL[{outcome.tag}]"
            print(f"[{i}/{len(tasks)}] {task.id}: {mark}  ({comp.total:.1f}s)", file=log)

    summary = scoring.summarize(records)
    meta["finished"] = dt.datetime.now().isoformat(timespec="seconds")
    (run_dir / "summary.json").write_text(json.dumps({"meta": meta, "summary": summary}, indent=2))
    (run_dir / "summary.md").write_text(scoring.render_markdown(meta, summary))
    return run_dir

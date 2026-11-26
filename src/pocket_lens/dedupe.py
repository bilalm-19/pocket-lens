"""Leakage guard: drop training examples that duplicate or nearly duplicate any frozen eval task.

Training example format (JSONL, one object per line): id, domain, prompt, response, source, license.
Checked against every eval task (dev AND test): its prompt, and its reference solution (compared to the response).
Exact match is on normalized text; near match is Jaccard similarity of word shingles.
"""
from __future__ import annotations

import json
import pathlib
import re

from .tasks import load_tasks

PROMPT_THRESHOLD = 0.60  # shingle Jaccard on prompts
CODE_THRESHOLD = 0.80  # shingle Jaccard on response vs reference solution
SHINGLE = 4


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower()).strip()


def shingles(text: str, n: int = SHINGLE) -> set[str]:
    words = re.findall(r"\w+", text.lower())
    if len(words) <= n:
        return {" ".join(words)} if words else set()
    return {" ".join(words[i : i + n]) for i in range(len(words) - n + 1)}


def jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def check_example(ex: dict, eval_index: list[dict]) -> tuple[str, str] | None:
    """Return (reason, eval_task_id) if the example leaks an eval task, else None."""
    p_norm, r_norm = normalize(ex["prompt"]), normalize(ex.get("response", ""))
    p_sh, r_sh = shingles(ex["prompt"]), shingles(ex.get("response", ""))
    for t in eval_index:
        if p_norm == t["prompt_norm"]:
            return "exact prompt", t["id"]
        if r_norm and r_norm == t["ref_norm"]:
            return "exact reference", t["id"]
        if jaccard(p_sh, t["prompt_sh"]) >= PROMPT_THRESHOLD:
            return "near prompt", t["id"]
        if r_sh and jaccard(r_sh, t["ref_sh"]) >= CODE_THRESHOLD:
            return "near reference", t["id"]
    return None


def build_eval_index(tasks_root) -> list[dict]:
    return [
        {
            "id": t.id,
            "prompt_norm": normalize(t.prompt),
            "ref_norm": normalize(t.reference),
            "prompt_sh": shingles(t.prompt),
            "ref_sh": shingles(t.reference),
        }
        for t in load_tasks(tasks_root)
    ]


def dedupe_file(src, dst, report, tasks_root="evals/tasks") -> dict:
    """Write non-leaking examples to dst, and a JSON report of what was dropped and why."""
    index = build_eval_index(tasks_root)
    kept, dropped, seen = [], [], set()
    for line in pathlib.Path(src).read_text().splitlines():
        if not line.strip():
            continue
        ex = json.loads(line)
        key = (normalize(ex["prompt"]), normalize(ex.get("response", "")))
        if key in seen:
            dropped.append({"id": ex.get("id"), "reason": "duplicate within training data", "eval_id": None})
            continue
        seen.add(key)
        hit = check_example(ex, index)
        if hit:
            dropped.append({"id": ex.get("id"), "reason": hit[0], "eval_id": hit[1]})
        else:
            kept.append(ex)
    pathlib.Path(dst).write_text("".join(json.dumps(e) + "\n" for e in kept))
    summary = {"input": len(kept) + len(dropped), "kept": len(kept), "dropped": len(dropped), "dropped_items": dropped}
    pathlib.Path(report).write_text(json.dumps(summary, indent=2))
    return summary

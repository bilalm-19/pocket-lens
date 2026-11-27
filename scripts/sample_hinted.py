"""Hinted sampling pilot: for never-solved prompts, add a hint to the prompt, sample attempts, grade with the real tests.

Two hint forms, compared: "approach" (a plain-language description written from the verified solution) and "code"
(the verified stored solution, "write your own version"). Each passing attempt is compared with the stored solution
(similarity) so near-copies can be filtered. The hint is only used for sampling; training would use the ORIGINAL prompt.
Usage: python scripts/sample_hinted.py OUT.jsonl [--k 8] [--workers 4]
"""
from __future__ import annotations

import argparse
import collections
import concurrent.futures as cf
import difflib
import json
import sys

import httpx

sys.path.insert(0, "src")
from pocket_lens import graders  # noqa: E402
from pocket_lens.extract import extract_code  # noqa: E402
from pocket_lens.runner import SYSTEM_PROMPTS  # noqa: E402
from pocket_lens.tasks import Task  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("out")
ap.add_argument("--endpoint", default="http://localhost:8099/v1")
ap.add_argument("--k", type=int, default=8)
ap.add_argument("--temp", type=float, default=0.8)
ap.add_argument("--workers", type=int, default=4)
ap.add_argument("--tests", default="data/train_tests/tests.jsonl")
ap.add_argument("--ids", default="data/hints/pilot_ids.json", help="JSON list of prompt ids, or a hints JSON object")
ap.add_argument("--hints", default="data/hints/pilot_hints.json")
ap.add_argument("--variants", nargs="*", default=["approach", "code"])
a = ap.parse_args()

RUNNER = {"data-science": "python", "sql": "sql", "shell": "shell"}
LANG = {"python": "python", "sql": "sql", "shell": "bash"}
tests = {t["id"]: t for t in map(json.loads, open(a.tests))}
hints = json.load(open(a.hints))
ids = json.load(open(a.ids))
if isinstance(ids, dict):
    ids = list(ids)


def task_of(t):
    return Task(id=t["id"], domain=t["domain"], split="dev", prompt=t["prompt"], reference="", broken="",
                files=t.get("files", {}), db_setup=t.get("db_setup", ""), test=t.get("test", ""),
                expect=t.get("expect", {}), timeout=20.0)


def user_message(t, variant):
    stored = extract_code(t["stored"], RUNNER[t["domain"]]) or ""
    if variant == "approach":
        return t["prompt"] + "\n\nHint: " + hints[t["id"]]
    return (t["prompt"] + "\n\nA reference solution is shown below. Write your own solution in the required format; "
            f"do not just copy it.\n```{LANG[RUNNER[t['domain']]]}\n{stored}\n```")


def attempt(i, variant, idx):
    t = tests[i]
    body = {"model": "x", "temperature": a.temp, "top_p": 0.95, "max_tokens": 1024, "seed": 1000 + idx,
            "messages": [{"role": "system", "content": SYSTEM_PROMPTS[RUNNER[t["domain"]]]},
                         {"role": "user", "content": user_message(t, variant)}],
            "chat_template_kwargs": {"enable_thinking": False}}
    r = httpx.post(f"{a.endpoint}/chat/completions", json=body, timeout=300)
    r.raise_for_status()
    text = r.json()["choices"][0]["message"]["content"]
    o = graders.grade(task_of(t), text)
    code = extract_code(text, RUNNER[t["domain"]]) or ""
    stored = extract_code(t["stored"], RUNNER[t["domain"]]) or ""
    sim = difflib.SequenceMatcher(None, code, stored).ratio() if code else 0.0
    return {"id": i, "domain": t["domain"], "variant": variant, "attempt": idx, "passed": o.passed, "tag": o.tag,
            "similarity": round(sim, 3), "len": len(code), "stored_len": len(stored), "response": text}


jobs = [(i, v, k) for i in ids for v in a.variants for k in range(a.k)]
print(len(jobs), "requests", flush=True)
rows = []
with open(a.out, "w") as f, cf.ThreadPoolExecutor(a.workers) as ex:
    for n, fu in enumerate(cf.as_completed([ex.submit(attempt, *j) for j in jobs]), 1):
        r = fu.result()
        rows.append(r)
        f.write(json.dumps(r) + "\n")
        f.flush()
        if n % 100 == 0:
            print(f"  {n}/{len(jobs)}", flush=True)

print("\nHINTED SAMPLING (30 never-solved prompts, 8 attempts each)")
print(f"{'variant':9} {'domain':13} {'prompts solved':>14} {'pass rate':>10} {'near-copy passes':>17} {'median len vs stored':>21}")
for v in a.variants:
    for d in RUNNER:
        by = collections.defaultdict(list)
        for r in rows:
            if r["variant"] == v and r["domain"] == d:
                by[r["id"]].append(r)
        n = len(by)
        solved = sum(1 for x in by.values() if any(y["passed"] for y in x))
        allr = [y for x in by.values() for y in x]
        pr = sum(y["passed"] for y in allr) / max(1, len(allr))
        passes = [y for y in allr if y["passed"]]
        copies = sum(1 for y in passes if y["similarity"] >= 0.8)
        ratios = sorted(y["len"] / max(1, y["stored_len"]) for y in passes)
        med = f"{ratios[len(ratios) // 2]:.2f}x" if ratios else "-"
        print(f"{v:9} {d:13} {solved:>8}/{n:<5} {pr:>10.2f} {copies:>8}/{len(passes):<8} {med:>21}")

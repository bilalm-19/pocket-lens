"""Sample several attempts per training prompt from a served model and grade each with the eval-style tests.

Usage: python scripts/sample_attempts.py OUT.jsonl [--per-domain 40] [--k 8] [--temp 0.8] [--workers 4] [--part train]
Always includes one greedy (temperature 0) attempt per prompt. Output: one JSON line per attempt.
Prints a headroom summary: greedy pass rate, mean sampled pass rate, best-of-k rate, prompts never solved.
"""
from __future__ import annotations

import argparse
import collections
import concurrent.futures as cf
import json
import pathlib
import random
import sys
import threading

import httpx

sys.path.insert(0, "src")
from pocket_lens import graders  # noqa: E402
from pocket_lens.runner import SYSTEM_PROMPTS  # noqa: E402
from pocket_lens.tasks import Task  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("out")
ap.add_argument("--endpoint", default="http://localhost:8099/v1")
ap.add_argument("--per-domain", type=int, default=40)
ap.add_argument("--k", type=int, default=8)
ap.add_argument("--temp", type=float, default=0.8)
ap.add_argument("--top-p", type=float, default=0.95)
ap.add_argument("--workers", type=int, default=4)
ap.add_argument("--part", default="train")
ap.add_argument("--seed", type=int, default=0)
ap.add_argument("--exclude-file", nargs="*", default=[], help="attempts files whose prompt ids are skipped")
ap.add_argument("--tests", default="data/train_tests/tests.jsonl")
ap.add_argument("--ids-file", help="JSON list of prompt ids to use (all other prompts are skipped)")
ap.add_argument("--domains", nargs="*", default=None, help="only these domains (default: all three)")
a = ap.parse_args()
EXCLUDE = {json.loads(l)["id"] for p in a.exclude_file for l in open(p)}
ONLY = set(json.load(open(a.ids_file))) if a.ids_file else None

RUNNER = {"data-science": "python", "sql": "sql", "shell": "shell"}
tests = [json.loads(l) for l in open(a.tests)]
rng = random.Random(a.seed)
chosen = []
DOMAINS = a.domains or list(RUNNER)
for d in DOMAINS:
    pool = [t for t in tests if t["domain"] == d and (a.part == "any" or t["part"] == a.part) and t["id"] not in EXCLUDE
            and (ONLY is None or t["id"] in ONLY)]
    rng.shuffle(pool)
    chosen += pool[: a.per_domain]


def task_of(t):
    return Task(id=t["id"], domain=t["domain"], split="dev", prompt=t["prompt"], reference="", broken="",
                files=t.get("files", {}), db_setup=t.get("db_setup", ""), test=t.get("test", ""),
                expect=t.get("expect", {}), timeout=20.0)


def attempt(t, idx):
    temp = 0.0 if idx == 0 else a.temp
    body = {
        "model": "x", "temperature": temp, "top_p": a.top_p if temp > 0 else 1.0, "max_tokens": 1024,
        "seed": a.seed * 1000 + idx,
        "messages": [{"role": "system", "content": SYSTEM_PROMPTS[RUNNER[t["domain"]]]}, {"role": "user", "content": t["prompt"]}],
        "chat_template_kwargs": {"enable_thinking": False},
    }
    r = httpx.post(f"{a.endpoint}/chat/completions", json=body, timeout=300)
    r.raise_for_status()
    text = r.json()["choices"][0]["message"]["content"]
    o = graders.grade(task_of(t), text)
    return {"id": t["id"], "domain": t["domain"], "attempt": idx, "temperature": temp, "passed": o.passed,
            "tag": o.tag, "response": text}


lock = threading.Lock()
rows = []
jobs = [(t, i) for t in chosen for i in range(a.k + 1)]
print(f"{len(chosen)} prompts x {a.k + 1} attempts = {len(jobs)} requests", flush=True)
with open(a.out, "w") as f, cf.ThreadPoolExecutor(a.workers) as ex:
    futs = [ex.submit(attempt, t, i) for t, i in jobs]
    for n, fu in enumerate(cf.as_completed(futs), 1):
        r = fu.result()
        with lock:
            rows.append(r)
            f.write(json.dumps(r) + "\n")
            f.flush()
        if n % 100 == 0:
            print(f"  {n}/{len(jobs)}", flush=True)

print("\nHEADROOM (per domain)")
print(f"{'domain':13} {'prompts':>7} {'greedy':>7} {'sampled':>8} {'best-of-%d' % a.k:>9} {'never solved':>13}")
tot = collections.Counter()
for d in DOMAINS:
    by = collections.defaultdict(list)
    for r in rows:
        if r["domain"] == d:
            by[r["id"]].append(r)
    n = len(by)
    greedy = sum(1 for v in by.values() if any(x["attempt"] == 0 and x["passed"] for x in v))
    samp = [x["passed"] for v in by.values() for x in v if x["attempt"] > 0]
    best = sum(1 for v in by.values() if any(x["passed"] for x in v if x["attempt"] > 0))
    anyp = sum(1 for v in by.values() if any(x["passed"] for x in v))
    sm = f"{sum(samp) / len(samp):>8.2f}" if samp else f"{'-':>8}"
    print(f"{d:13} {n:>7} {greedy / n:>7.2f} {sm} {best / n:>9.2f} {n - anyp:>13}")

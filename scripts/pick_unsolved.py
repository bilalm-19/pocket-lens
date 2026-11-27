"""Pick never-solved training prompts (0 of 8 sampled attempts passed) for the hinted-sampling test.
Usage: python scripts/pick_unsolved.py N_PER_DOMAIN OUT.json [--show]
"""
from __future__ import annotations

import collections
import json
import random
import sys

n, out = int(sys.argv[1]), sys.argv[2]
res = collections.defaultdict(list)
for r in map(json.loads, open("data/attempts/base-all.jsonl")):
    if r["attempt"] > 0:
        res[r["id"]].append(r["passed"])
tests = {t["id"]: t for t in map(json.loads, open("data/train_tests/tests.jsonl"))}
never = sorted(i for i, v in res.items() if sum(v) == 0)
rng = random.Random(0)
chosen = []
for d in ("data-science", "sql", "shell"):
    pool = [i for i in never if tests[i]["domain"] == d]
    rng.shuffle(pool)
    chosen += pool[:n]
json.dump(chosen, open(out, "w"))
if "--show" in sys.argv:
    for i in chosen:
        t = tests[i]
        print("=" * 70)
        print("ID:", i, "|", t["domain"])
        print("PROMPT:", t["prompt"][:700])
        print("STORED:", t["stored"][:900])

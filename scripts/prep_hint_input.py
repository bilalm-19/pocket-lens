"""Collect the prompts the base model never solved (0 of 8 sampled attempts) on the repaired training prompts,
with their verified stored solutions, so approach hints can be written. Usage: python scripts/prep_hint_input.py OUT.jsonl
"""
from __future__ import annotations

import collections
import json
import sys

sys.path.insert(0, "src")
from pocket_lens.extract import extract_code  # noqa: E402

RUNNER = {"data-science": "python", "sql": "sql", "shell": "shell"}
res = collections.defaultdict(list)
for r in map(json.loads, open("data/attempts/v2-base-train.jsonl")):
    if r["attempt"] > 0:
        res[r["id"]].append(r["passed"])
tests = {t["id"]: t for t in map(json.loads, open("data/train_tests/tests_v2.jsonl"))}
never = sorted(i for i, v in res.items() if sum(v) == 0)
with open(sys.argv[1], "w") as f:
    for i in never:
        t = tests[i]
        f.write(json.dumps({"id": i, "domain": t["domain"], "prompt": t["prompt"],
                            "verified_solution": extract_code(t["stored"], RUNNER[t["domain"]])}) + "\n")
print(len(never), dict(collections.Counter(tests[i]["domain"] for i in never)))

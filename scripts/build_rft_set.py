"""Build a training set from the model's OWN attempts that passed their tests (rejection sampling).

For each prompt with at least one passing sampled attempt, keep ONE passing attempt (random, seeded; not the shortest,
so we do not bias toward terse answers). Same chat format as every other training set.
Usage: python scripts/build_rft_set.py ATTEMPTS.jsonl OUT.jsonl
"""
from __future__ import annotations

import collections
import json
import random
import sys

sys.path.insert(0, "src")
from pocket_lens.runner import SYSTEM_PROMPTS  # noqa: E402

RUNNER = {"data-science": "python", "sql": "sql", "shell": "shell"}
att, out = sys.argv[1], sys.argv[2]
tests_path = sys.argv[3] if len(sys.argv) > 3 else "data/train_tests/tests.jsonl"
tests = {t["id"]: t for t in map(json.loads, open(tests_path))}
by = collections.defaultdict(list)
for r in map(json.loads, open(att)):
    if r["passed"] and r["attempt"] > 0:
        by[r["id"]].append(r)
rng = random.Random(0)
rows = []
for i in sorted(by):
    r = rng.choice(by[i])
    t = tests[i]
    rows.append({"id": i, "domain": t["domain"], "messages": [
        {"role": "system", "content": SYSTEM_PROMPTS[RUNNER[t["domain"]]]},
        {"role": "user", "content": t["prompt"]},
        {"role": "assistant", "content": r["response"].strip()}]})
rng.shuffle(rows)
with open(out, "w") as f:
    for r in rows:
        f.write(json.dumps(r) + "\n")
print(len(rows), "examples:", dict(collections.Counter(r["domain"] for r in rows)))

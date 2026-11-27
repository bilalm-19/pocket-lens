"""Build the hinted-round training set.

For each never-solved prompt with at least one passing HINTED attempt that is not a near-copy of the verified solution
(similarity < 0.8), keep one such attempt (random, seeded). The training example uses the ORIGINAL (repaired) prompt, the
hint is NOT included. Then append the base's own passing answers (no hint) from the earlier round.
Usage: python scripts/build_hint_set.py HINT_ATTEMPTS.jsonl OWN_SET.jsonl OUT.jsonl
"""
from __future__ import annotations

import collections
import json
import random
import sys

sys.path.insert(0, "src")
from pocket_lens.runner import SYSTEM_PROMPTS  # noqa: E402

RUNNER = {"data-science": "python", "sql": "sql", "shell": "shell"}
hint_att, own, out = sys.argv[1], sys.argv[2], sys.argv[3]
tests = {t["id"]: t for t in map(json.loads, open("data/train_tests/tests_v2.jsonl"))}
by = collections.defaultdict(list)
seen = collections.Counter()
for r in map(json.loads, open(hint_att)):
    if r["passed"]:
        seen["passed"] += 1
        if r["similarity"] < 0.8:
            by[r["id"]].append(r)
        else:
            seen["near-copy dropped"] += 1
rng = random.Random(0)
rows = []
for i in sorted(by):
    r = rng.choice(by[i])
    t = tests[i]
    rows.append({"id": i, "domain": t["domain"], "source": "hinted", "messages": [
        {"role": "system", "content": SYSTEM_PROMPTS[RUNNER[t["domain"]]]},
        {"role": "user", "content": t["prompt"]},
        {"role": "assistant", "content": r["response"].strip()}]})
n_hint = len(rows)
for l in open(own):
    rows.append(json.loads(l))
rng.shuffle(rows)
with open(out, "w") as f:
    for r in rows:
        f.write(json.dumps(r) + "\n")
print(f"hinted examples: {n_hint} {dict(collections.Counter(r['domain'] for r in rows if r.get('source') == 'hinted'))}; "
      f"passing hinted attempts {seen['passed']}, near-copies dropped {seen['near-copy dropped']}; total set {len(rows)}")

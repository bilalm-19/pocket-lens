"""Split the FROZEN training set (the base's own passing answers on the repaired prompts) by domain for the lenses.

The mixed adapter trained on data/splits_rft/v2.train.jsonl (166 examples). The three lenses together use exactly the same
examples, split by domain, so total data and (with the shared recipe's epochs) total compute are identical.
Usage: python scripts/build_lens_sets.py
"""
from __future__ import annotations

import collections
import json

rows = [json.loads(l) for l in open("data/splits_rft/v2.train.jsonl")]
by = collections.defaultdict(list)
for r in rows:
    by[r["domain"]].append(r)
for d, rs in by.items():
    with open(f"data/splits_rft/lens-{d}.train.jsonl", "w") as f:
        for r in rs:
            f.write(json.dumps(r) + "\n")
print({d: len(rs) for d, rs in by.items()}, "total", sum(len(v) for v in by.values()))

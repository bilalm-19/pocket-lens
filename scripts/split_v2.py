"""Split the repaired training prompts into train and held-out (about 25% per domain, seeded).
Held-out prompts are never trained on; they are scored for base vs adapters. Writes data/train_tests/split_v2.json.
"""
from __future__ import annotations

import collections
import json
import random

tests = [json.loads(l) for l in open("data/train_tests/tests_v2.jsonl")]
rng = random.Random(0)
train, held = [], []
for d in ("data-science", "sql", "shell"):
    ids = sorted(t["id"] for t in tests if t["domain"] == d)
    rng.shuffle(ids)
    n = round(len(ids) * 0.25)
    held += ids[:n]
    train += ids[n:]
json.dump(train, open("data/train_tests/train_ids_v2.json", "w"))
json.dump(held, open("data/train_tests/heldout_ids_v2.json", "w"))
print("train", dict(collections.Counter(i.split("-")[0] for i in train)), "| held-out", dict(collections.Counter(i.split("-")[0] for i in held)))

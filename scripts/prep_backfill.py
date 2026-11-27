"""Pick replacement Gretel SQL candidates for examples that failed the independent check, and prepare check inputs.

Spare pool = verified Gretel examples that are neither selected for training nor already checked. Stratified by
complexity in proportion to the original quotas; seeded. Writes data/check/sql2-input.jsonl / sql2-stored.jsonl.
Usage: python scripts/prep_backfill.py [n_candidates]
"""
from __future__ import annotations

import collections
import json
import pathlib
import random
import sys

import pandas as pd

N = int(sys.argv[1]) if len(sys.argv) > 1 else 90
C, V, S = pathlib.Path("data/check"), pathlib.Path("data/verified"), pathlib.Path("data/splits")
used = set()
for f in list(C.glob("sql*-input.jsonl")):
    used |= {json.loads(l)["id"] for l in open(f)}
for part in ("train", "val"):
    used |= {json.loads(l)["id"] for l in open(S / f"sql.{part}.jsonl")}
pool = [json.loads(l) for l in open(V / "sql-gretel.jsonl")]
spare = [r for r in pool if r["id"] not in used]
by = collections.defaultdict(list)
for r in spare:
    by[r["sql_complexity"]].append(r)
rng = random.Random(1)
chosen = []
for k, g in sorted(by.items()):
    rng.shuffle(g)
    chosen += g[: max(1, round(N * len(g) / len(spare)))]
rng.shuffle(chosen)
chosen = chosen[:N]
gre = pd.read_parquet("data/public/gretel_train.parquet").set_index("id")
with open(C / "sql2-input.jsonl", "w") as fi, open(C / "sql2-stored.jsonl", "w") as fs:
    for r in chosen:
        ctx = gre.loc[int(r["id"].rsplit("-", 1)[1]), "sql_context"]
        fi.write(json.dumps({"id": r["id"], "prompt": r["prompt"], "db_setup": ctx}) + "\n")
        fs.write(json.dumps({"id": r["id"], "response": r["response"]}) + "\n")
print(f"spare {len(spare)}, candidates {len(chosen)}:", dict(collections.Counter(r["sql_complexity"] for r in chosen)))

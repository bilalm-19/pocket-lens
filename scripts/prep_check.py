"""Prepare inputs for the independent correctness check of data-science and Gretel-SQL training examples.

Writes data/check/<domain>-input.jsonl (what the independent solver may see: request + data, NOT the stored answer)
and data/check/<domain>-stored.jsonl (the stored answers, to be compared only after the solver has answered).
Covers the examples currently selected for training/validation. Usage: python scripts/prep_check.py
"""
from __future__ import annotations

import json
import pathlib

import pandas as pd

S, V, C = pathlib.Path("data/splits"), pathlib.Path("data/verified"), pathlib.Path("data/check")
C.mkdir(parents=True, exist_ok=True)


def ids(domain):
    out = []
    for part in ("train", "val"):
        out += [json.loads(l)["id"] for l in open(S / f"{domain}.{part}.jsonl")]
    return out


def write(name, rows):
    with open(C / name, "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    print(name, len(rows))


# data-science: request + input files
pool = {json.loads(l)["id"]: json.loads(l) for l in open(V / "ds-clean.jsonl")}
sel = [pool[i] for i in ids("data-science")]
write("data-science-input.jsonl", [{"id": r["id"], "prompt": r["prompt"], "files": r.get("files") or {}} for r in sel])
write("data-science-stored.jsonl", [{"id": r["id"], "response": r["response"]} for r in sel])

# sql (Gretel only; the ChatGPT SQL examples were already checked against expected rows)
gre = pd.read_parquet("data/public/gretel_train.parquet").set_index("id")
sql_ids = [i for i in ids("sql") if i.startswith("sql-gretel-")]
pool = {json.loads(l)["id"]: json.loads(l) for l in open(V / "sql-gretel.jsonl")}
rows_in, rows_st = [], []
for i in sql_ids:
    r = pool[i]
    ctx = gre.loc[int(i.rsplit("-", 1)[1]), "sql_context"]
    rows_in.append({"id": i, "prompt": r["prompt"], "db_setup": ctx})
    rows_st.append({"id": i, "response": r["response"]})
write("sql-input.jsonl", rows_in)
write("sql-stored.jsonl", rows_st)

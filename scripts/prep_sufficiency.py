"""Prepare inputs for the prompt-sufficiency review: can the prompt ALONE determine the expected output?

One file per domain in data/check/suff-<domain>-input.jsonl with: id, prompt, the data (files or db_setup), the
expected output, and the stored solution. Covers every training prompt that has a test.
Usage: python scripts/prep_sufficiency.py
"""
from __future__ import annotations

import json
import pathlib

C = pathlib.Path("data/check")
tests = [json.loads(l) for l in open("data/train_tests/tests.jsonl")]
by = {"data-science": [], "sql": [], "shell": []}
for t in tests:
    rec = {"id": t["id"], "prompt": t["prompt"], "stored_solution": t["stored"]}
    if t["domain"] == "shell":
        rec["files"] = t["files"]
        rec["expected_stdout"] = t["expect"]["stdout"]
    elif t["domain"] == "sql":
        rec["db_setup"] = t["db_setup"]
        rec["expected_rows"] = t["expect"]["rows"]
        rec["rows_ordered"] = t["expect"].get("ordered", False)
        if "post_query" in t["expect"]:
            rec["note"] = "DML: result is judged by the contents of the table after the statement runs: " + t["expect"]["post_query"]
    else:
        rec["files"] = {k: v[:1500] for k, v in t["files"].items()}
        rec["note"] = "result is the value of the variable the prompt names; extra columns and column names the prompt leaves open are tolerated by the test"
    by[t["domain"]].append(rec)
for d, rows in by.items():
    with open(C / f"suff-{d}-input.jsonl", "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    print(d, len(rows))

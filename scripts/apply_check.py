"""Turn the independent-solver verdicts into data/check/clean_ids.json for build_splits.py.

Rule (agreed with the user): drop every example whose verdict is not "agree" (disagree, ambiguous, broken_prompt,
stored_fails). The first SQL solver also listed 8 "agree" examples whose bug was hidden by tiny sample data; those are
dropped too. Gretel SQL examples are kept ONLY if checked and agreed; ChatGPT SQL (checked against expected rows) and
shell (checked against expected stdout) are unaffected. Usage: python scripts/apply_check.py
"""
from __future__ import annotations

import json
import pathlib

C = pathlib.Path("data/check")
LATENT = [16691, 62748, 50517, 31800, 10111, 77873, 97322, 19401]  # reported by the solver; verdict agree but buggy


def verdicts(name):
    return {r["id"]: r["verdict"] for r in map(json.loads, open(C / name))}


ds = verdicts("data-science-verdicts.jsonl")
sql = {**verdicts("sql-verdicts.jsonl"), **verdicts("sql2-verdicts.jsonl")}
latent = {f"sql-gretel-{n}" for n in LATENT}
drop_ds = sorted(i for i, v in ds.items() if v != "agree")
keep_gretel = sorted(i for i, v in sql.items() if v == "agree" and i not in latent)
out = {"drop_ds": drop_ds, "keep_gretel": keep_gretel}
(C / "clean_ids.json").write_text(json.dumps(out, indent=1))
print(f"data-science: checked {len(ds)}, dropping {len(drop_ds)}")
print(f"gretel sql: checked {len(sql)}, keeping {len(keep_gretel)} (dropped {len(sql) - len(keep_gretel)})")

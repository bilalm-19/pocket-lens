"""Read-only inputs for a sufficiency review of the FROZEN eval tasks (nothing in evals/ is changed).
Writes data/check/evalsuff-<group>-input.jsonl for groups: python (data-science + regression), sql, shell.
"""
from __future__ import annotations

import json
import pathlib
import sys

sys.path.insert(0, "src")
from pocket_lens.tasks import load_tasks  # noqa: E402

C = pathlib.Path("data/check")
groups = {"python": [], "sql": [], "shell": []}
for t in load_tasks("evals/tasks"):
    rec = {"id": t.id, "domain": t.domain, "split": t.split, "prompt": t.prompt, "reference_solution": t.reference}
    if t.runner == "python":
        rec["files"] = {k: v[:1500] for k, v in t.files.items()}
        rec["test_code_that_grades_the_answer"] = t.test
    elif t.runner == "sql":
        rec["db_setup"] = t.db_setup
        rec["expect"] = t.expect
    else:
        rec["files"] = t.files
        rec["expect"] = t.expect
    groups[t.runner].append(rec)
for g, rows in groups.items():
    with open(C / f"evalsuff-{g}-input.jsonl", "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    print(g, len(rows))

"""Apply the prompt-sufficiency review to the training tests.

- "sufficient": prompt kept as is
- "repairable": prompt replaced by the reviewer's repaired prompt (the original is kept in `orig_prompt`)
- "contradiction" / "unreasonable": dropped
Writes data/train_tests/tests_v2.jsonl (same format as tests.jsonl) and prints counts. The stored solutions and their
tests are unchanged; each stored solution is re-run against its test as a safety check.
Usage: python scripts/apply_repairs.py
"""
from __future__ import annotations

import collections
import json
import pathlib
import sys

sys.path.insert(0, "src")
from pocket_lens import graders  # noqa: E402
from pocket_lens.tasks import Task  # noqa: E402

C = pathlib.Path("data/check")
verdict = {}
for d in ("shell", "sql", "data-science"):
    p = C / f"suff-{d}-verdicts.jsonl"
    if p.exists():
        for r in map(json.loads, open(p)):
            verdict[r["id"]] = r

counts = collections.Counter()
out = []
for t in map(json.loads, open("data/train_tests/tests.jsonl")):
    v = verdict.get(t["id"])
    if v is None:
        counts[(t["domain"], "not reviewed (kept as is)")] += 1
        out.append(t)
        continue
    counts[(t["domain"], v["verdict"])] += 1
    if v["verdict"] == "sufficient":
        out.append(t)
    elif v["verdict"] == "repairable" and v.get("repaired_prompt"):
        t = dict(t)
        t["orig_prompt"] = t["prompt"]
        t["prompt"] = v["repaired_prompt"]
        out.append(t)

bad = 0
for t in out:
    task = Task(id=t["id"], domain=t["domain"], split="dev", prompt=t["prompt"], reference="", broken="",
                files=t.get("files", {}), db_setup=t.get("db_setup", ""), test=t.get("test", ""),
                expect=t.get("expect", {}), timeout=20.0)
    if not graders.grade(task, t["stored"]).passed:
        bad += 1
        print("SELF-TEST FAIL", t["id"])
with open("data/train_tests/tests_v2.jsonl", "w") as f:
    for t in out:
        f.write(json.dumps(t) + "\n")
for k, v in sorted(counts.items()):
    print(k, v)
print("final prompts:", dict(collections.Counter(t["domain"] for t in out)), "| self-test failures:", bad)

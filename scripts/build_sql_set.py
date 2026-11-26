"""Build the SQL training pool from gretelai/synthetic_text_to_sql (Apache 2.0).

Every kept example must run on SQLite (in memory, from its own schema + data): no error, and a SELECT must return at
least one row. Prompt format matches the eval: a compact schema line, then the question. Stratified by complexity
with a fixed seed. Output JSONL: id, domain, prompt, response, source, license, sql_complexity.
Usage: python scripts/build_sql_set.py data/public/gretel_train.parquet data/verified/sql-gretel.jsonl [per_stratum_scale]
"""
from __future__ import annotations

import json
import sqlite3
import sys
import time

import pandas as pd

QUOTAS = {  # complexity -> examples kept (all execution-verified)
    "basic SQL": 40,
    "aggregation": 60,
    "single join": 60,
    "multiple_joins": 30,
    "subqueries": 50,
    "window functions": 50,
    "set operations": 20,
    "CTEs": 20,
}
DML_QUOTA = 30  # data manipulation (insert/update/delete), checked only for running cleanly
SEED = 0


def run_one(context: str, sql: str):
    """Return (ok, n_rows, schema_line). In-memory SQLite, 3 s budget."""
    con = sqlite3.connect(":memory:")
    deadline = time.time() + 3
    con.set_progress_handler(lambda: 1 if time.time() > deadline else 0, 10000)
    try:
        con.executescript(context)
        cur = con.execute(sql.strip().rstrip(";"))
        is_select = sql.lstrip().lower().startswith(("select", "with"))
        rows = cur.fetchall() if is_select else []
        tables = [r[0] for r in con.execute("select name from sqlite_master where type='table' order by rowid")]
        parts = []
        for t in tables:
            cols = [c[1] for c in con.execute(f'pragma table_info("{t}")')]
            parts.append(f"{t}({', '.join(cols)})")
        return True, (len(rows) if is_select else -1), ". ".join(parts)
    except Exception:
        return False, 0, ""
    finally:
        con.close()


def main(src, dst):
    df = pd.read_parquet(src).sample(frac=1.0, random_state=SEED).reset_index(drop=True)
    kept, counts, seen = [], {}, set()
    quotas = dict(QUOTAS)
    quotas["__dml__"] = DML_QUOTA
    tried = 0
    for _, r in df.iterrows():
        is_dml = r["sql_task_type"] == "data manipulation"
        key = "__dml__" if is_dml else r["sql_complexity"]
        if key not in quotas or counts.get(key, 0) >= quotas[key]:
            continue
        if is_dml and not r["sql"].lstrip().lower().startswith(("insert", "update", "delete")):
            continue
        tried += 1
        ok, nrows, schema = run_one(r["sql_context"], r["sql"])
        if not ok or nrows == 0 or not schema:
            continue
        prompt = f"{schema}. {r['sql_prompt'].strip()}"
        if prompt in seen:
            continue
        seen.add(prompt)
        counts[key] = counts.get(key, 0) + 1
        kept.append({
            "id": f"sql-gretel-{r['id']}",
            "domain": "sql",
            "prompt": prompt,
            "response": f"```sql\n{r['sql'].strip()}\n```",
            "source": "gretelai/synthetic_text_to_sql",
            "license": "Apache-2.0",
            "sql_complexity": key,
        })
        if all(counts.get(k, 0) >= q for k, q in quotas.items()):
            break
    with open(dst, "w") as f:
        for e in kept:
            f.write(json.dumps(e) + "\n")
    print(f"tried {tried}, kept {len(kept)}; per stratum: {counts}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])

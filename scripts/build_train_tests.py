"""Build an automatic test for every checked training prompt that can have one.

A "test" here is an eval-style Task (same graders as the frozen eval: run the code, compare the RESULT):
- shell: the expected stdout ChatGPT supplied (already verified against its own script)
- sql (ChatGPT batch): expected rows supplied
- sql (Gretel): expected rows obtained by running the stored statement (only examples the independent solver agreed with)
- data-science: the value of the variable the request names, obtained by running the stored solution on the input files.
  Only prompts that read an input file can be tested (prompts whose data is invented inside the script have no fixed answer).
  Comparison tolerates extra columns and different column names: every expected column's VALUES must appear in the answer.
Each stored solution must pass its own test; those that do not are reported and left out.
Usage: python scripts/build_train_tests.py   -> data/train_tests/tests.jsonl + coverage report
"""
from __future__ import annotations

import ast
import base64
import collections
import json
import pathlib
import pickle
import re
import sys

import pandas as pd

sys.path.insert(0, "src")
from pocket_lens import graders, sandbox  # noqa: E402
from pocket_lens.extract import extract_code  # noqa: E402
from pocket_lens.tasks import Task  # noqa: E402

S, V, OUT = pathlib.Path("data/splits"), pathlib.Path("data/verified"), pathlib.Path("data/train_tests")
OUT.mkdir(parents=True, exist_ok=True)

HELPER = r'''
import base64 as _b64, pickle as _pk
import numpy as _np, pandas as _pd

def _isnum(s):
    return _pd.api.types.is_numeric_dtype(s) and not _pd.api.types.is_bool_dtype(s)

def _colsame(a, b):
    if len(a) != len(b):
        return False
    if _isnum(a) and _isnum(b):
        return bool(_np.allclose(a.astype(float).to_numpy(), b.astype(float).to_numpy(), rtol=1e-6, atol=1e-9, equal_nan=True))
    try:
        return a.astype(str).str.strip().tolist() == b.astype(str).str.strip().tolist()
    except Exception:
        return False

def _frame(x):
    if isinstance(x, _pd.Series):
        x = x.to_frame(name=x.name if x.name is not None else "value")
    if not isinstance(x, _pd.DataFrame):
        raise AssertionError("answer is not a DataFrame/Series")
    if not isinstance(x.index, _pd.RangeIndex):
        x = x.reset_index()
    return x.reset_index(drop=True)

def _same(got, exp):
    if isinstance(exp, (_pd.DataFrame, _pd.Series)):
        g, e = _frame(got), _frame(exp)
        assert len(g) == len(e), f"row count {len(g)} != {len(e)}"
        used = set()
        for ec in e.columns:
            hit = None
            for gc in g.columns:
                if gc not in used and _colsame(g[gc], e[ec]):
                    hit = gc
                    break
            assert hit is not None, f"no column in the answer matches expected column {ec!r}"
            used.add(hit)
        return True
    if isinstance(exp, _np.ndarray):
        return _np.allclose(_np.asarray(got, dtype=float), exp.astype(float), rtol=1e-6, equal_nan=True)
    if isinstance(exp, (int, float, _np.integer, _np.floating)) and not isinstance(exp, bool):
        return bool(_np.isclose(float(got), float(exp), rtol=1e-6))
    return got == exp
'''


def ids(domain):
    out = {}
    for part in ("train", "val"):
        for l in open(S / f"{domain}.{part}.jsonl"):
            out[json.loads(l)["id"]] = part
    return out


def load(p):
    return {r["id"]: r for r in map(json.loads, open(p))}


def sql_rows(setup, query, post=None):
    cfg = {"setup": setup, "query": query, "post_query": post}
    res = sandbox.run_python(graders._SQL_RUNNER, {"cfg.json": json.dumps(cfg)}, 10)
    line = next((l for l in res.stdout.splitlines() if l.startswith("@@RESULT@@")), None)
    if line is None:
        return None
    out = json.loads(line[len("@@RESULT@@"):])
    return None if out["error"] else out["rows"]


def ds_variable(code, prompt):
    names = []
    for node in ast.parse(code).body:
        targets = node.targets if isinstance(node, ast.Assign) else [node.target] if isinstance(node, (ast.AnnAssign, ast.AugAssign)) else []
        for t in targets:
            if isinstance(t, ast.Name):
                names.append(t.id)
    cands = [n for n in names if re.search(rf"(?<![A-Za-z0-9_]){re.escape(n)}(?![A-Za-z0-9_])", prompt)]
    return cands[-1] if cands else None


def main():
    tests, cover = [], collections.defaultdict(collections.Counter)
    # ---- shell
    pool = load(V / "sh-clean.jsonl")
    for i, part in ids("shell").items():
        r = pool[i]
        tests.append(dict(id=i, domain="shell", part=part, prompt=r["prompt"], files=r.get("files") or {},
                          expect={"stdout": r["expected_stdout"]}, stored=r["response"]))
        cover["shell"]["tested"] += 1
    # ---- sql
    pool = load(V / "sql-pool.jsonl")
    gre = pd.read_parquet("data/public/gretel_train.parquet").set_index("id")
    for i, part in ids("sql").items():
        r = pool[i]
        if "expected_rows" in r:  # ChatGPT SQLite batch
            tests.append(dict(id=i, domain="sql", part=part, prompt=r["prompt"], db_setup=r["db_setup"],
                              expect={"rows": r["expected_rows"], "ordered": bool(r.get("ordered", False))}, stored=r["response"]))
            cover["sql"]["tested"] += 1
            continue
        ctx = gre.loc[int(i.rsplit("-", 1)[1]), "sql_context"]
        code = extract_code(r["response"], "sql")
        post = None
        m = re.match(r"\s*(?:insert\s+into|update|delete\s+from)\s+([A-Za-z_][A-Za-z0-9_]*)", code, re.I)
        if m:
            post = f"SELECT * FROM {m.group(1)}"
        rows = sql_rows(ctx, code, post)
        if rows is None:
            cover["sql"]["untestable: stored statement gave no rows"] += 1
            continue
        tests.append(dict(id=i, domain="sql", part=part, prompt=r["prompt"], db_setup=ctx,
                          expect={"rows": rows, "ordered": False, **({"post_query": post} if post else {})}, stored=r["response"]))
        cover["sql"]["tested"] += 1
    # ---- data-science
    pool = load(V / "ds-clean.jsonl")
    for i, part in ids("data-science").items():
        r = pool[i]
        files = r.get("files") or {}
        if not files:
            cover["data-science"]["untestable: data made inside the script"] += 1
            continue
        code = extract_code(r["response"], "python")
        var = ds_variable(code, r["prompt"])
        if var is None:
            cover["data-science"]["untestable: cannot find the named variable"] += 1
            continue
        dump = (f"\nimport base64 as _b, pickle as _p\nprint('@@V@@' + _b.b64encode(_p.dumps({var})).decode())\n")
        res = sandbox.run_python(code + dump, files, 30)
        line = next((l for l in res.stdout.splitlines() if l.startswith("@@V@@")), None)
        if res.returncode != 0 or line is None:
            cover["data-science"]["untestable: stored solution did not run"] += 1
            continue
        blob = line[5:]
        test = HELPER + f"\n_exp = _pk.loads(_b64.b64decode({blob!r}))\nassert _same({var}, _exp)\n"
        tests.append(dict(id=i, domain="data-science", part=part, prompt=r["prompt"], files=files, test=test, stored=r["response"]))
        cover["data-science"]["tested"] += 1

    # ---- every stored solution must pass its own test
    good = []
    for t in tests:
        task = Task(id=t["id"], domain=t["domain"], split="dev", prompt=t["prompt"], reference="", broken="",
                    files=t.get("files", {}), db_setup=t.get("db_setup", ""), test=t.get("test", ""),
                    expect=t.get("expect", {}), timeout=20.0)
        o = graders.grade(task, t["stored"])
        if o.passed:
            good.append(t)
        else:
            cover[t["domain"]]["stored solution fails its own test (dropped)"] += 1
            print("SELF-TEST FAIL", t["id"], o.tag, o.detail[:150])
    with open(OUT / "tests.jsonl", "w") as f:
        for t in good:
            f.write(json.dumps(t) + "\n")
    print("\nCOVERAGE")
    for d, c in cover.items():
        print(" ", d, dict(c))
    n = collections.Counter((t["domain"], t["part"]) for t in good)
    print("final tests:", dict(n))


if __name__ == "__main__":
    main()

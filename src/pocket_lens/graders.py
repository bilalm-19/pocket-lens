"""Grade one model response against one task by executing it in the sandbox.

Failure tags (heuristic, from error text): format_error, timeout, wrong_api, deprecated_api, logic_error, crash.
Python tasks: solution + test run in one script; a random sentinel printed after the test proves the test ran to the end
(so `sys.exit(0)` in model code cannot fake a pass). SQL and shell tasks are compared by the parent, not by model code.
"""
from __future__ import annotations

import json
import math
import re
import uuid
from dataclasses import dataclass

from . import sandbox
from .extract import extract_code
from .tasks import Task


@dataclass
class Outcome:
    passed: bool
    tag: str | None
    detail: str
    code: str | None
    exec_seconds: float = 0.0


def _fail(tag: str, detail: str, code: str | None, secs: float = 0.0) -> Outcome:
    return Outcome(False, tag, detail[:600], code, secs)


_WRONG_API = re.compile(
    r"AttributeError|ImportError|ModuleNotFoundError|unexpected keyword|got an unexpected|"
    r"has no attribute|command not found|no such function|no such column|no such table",
    re.I,
)
_DEPRECATED = re.compile(r"DeprecationWarning|FutureWarning", re.I)


def _classify_error(stderr: str) -> str:
    if re.search(r"SyntaxError|IndentationError|syntax error|unexpected EOF", stderr, re.I):
        return "format_error"
    if _WRONG_API.search(stderr):
        return "wrong_api"
    if _DEPRECATED.search(stderr):
        return "deprecated_api"
    if "AssertionError" in stderr:
        return "logic_error"
    return "crash"


def grade_python(task: Task, code: str) -> Outcome:
    token = uuid.uuid4().hex
    script = f"{code}\n\n# ---- harness test ----\n{task.test}\nprint(\"PASS_{token}\")\n"
    res = sandbox.run_python(script, task.files, task.timeout)
    if res.timed_out:
        return _fail("timeout", f"exceeded {task.timeout}s", code, res.duration)
    if res.returncode == 0 and f"PASS_{token}" in res.stdout:
        return Outcome(True, None, "", code, res.duration)
    if res.returncode == 0:
        return _fail("logic_error", "exited before the test ran", code, res.duration)
    return _fail(_classify_error(res.stderr), res.stderr[-600:], code, res.duration)


_SQL_RUNNER = r'''
import json, math, sqlite3
cfg = json.load(open("cfg.json"))

def norm(v):
    if isinstance(v, float):
        if math.isfinite(v):
            v = round(v, 6)
            return int(v) if v == int(v) else v
        return str(v)
    if isinstance(v, bytes):
        return v.hex()
    return v

out = {"error": None, "rows": None}
try:
    con = sqlite3.connect(":memory:")
    con.executescript(cfg["setup"])
    rows, buf = None, ""
    for line in cfg["query"].splitlines(keepends=True):
        buf += line
        if sqlite3.complete_statement(buf):
            cur = con.execute(buf)
            if cur.description is not None:
                rows = cur.fetchall()
            buf = ""
    if buf.strip():
        cur = con.execute(buf)
        if cur.description is not None:
            rows = cur.fetchall()
    if cfg.get("post_query"):
        rows = con.execute(cfg["post_query"]).fetchall()
    out["rows"] = None if rows is None else [[norm(v) for v in r] for r in rows]
except Exception as e:
    out["error"] = type(e).__name__ + ": " + str(e)
print("@@RESULT@@" + json.dumps(out, default=str))
'''


def _norm_num(v):
    if isinstance(v, float):
        if math.isfinite(v):
            v = round(v, 6)
            return int(v) if v == int(v) else v
        return str(v)
    return v


def _rows_equal(got: list, want: list, ordered: bool) -> bool:
    g = [[_norm_num(v) for v in r] for r in got]
    w = [[_norm_num(v) for v in r] for r in want]
    if not ordered:
        g = sorted(g, key=lambda r: json.dumps(r, default=str))
        w = sorted(w, key=lambda r: json.dumps(r, default=str))
    return g == w


def grade_sql(task: Task, code: str) -> Outcome:
    exp = task.expect
    cfg = {"setup": task.db_setup, "query": code, "post_query": exp.get("post_query")}
    res = sandbox.run_python(_SQL_RUNNER, {"cfg.json": json.dumps(cfg)}, task.timeout)
    if res.timed_out:
        return _fail("timeout", f"exceeded {task.timeout}s", code, res.duration)
    marker = "@@RESULT@@"
    line = next((l for l in res.stdout.splitlines() if l.startswith(marker)), None)
    if line is None:
        return _fail("crash", res.stderr[-400:] or "runner produced no result", code, res.duration)
    out = json.loads(line[len(marker):])
    if out["error"]:
        return _fail(_classify_error(out["error"]), out["error"], code, res.duration)
    if out["rows"] is None:
        return _fail("logic_error", "query returned no rows/result set", code, res.duration)
    if _rows_equal(out["rows"], exp["rows"], bool(exp.get("ordered", False))):
        return Outcome(True, None, "", code, res.duration)
    return _fail("logic_error", f"got {out['rows'][:5]} expected {exp['rows'][:5]}", code, res.duration)


def _norm_text(s: str) -> str:
    return "\n".join(l.rstrip() for l in (s or "").strip().splitlines())


def grade_shell(task: Task, code: str) -> Outcome:
    exp = task.expect
    want_files = exp.get("files", {})
    want_gz = exp.get("gz_files", {})
    want_absent = exp.get("absent", [])
    res = sandbox.run_bash(
        code, task.files, task.timeout, collect=list(want_files), collect_gz=list(want_gz), absent=list(want_absent)
    )
    if res.timed_out:
        return _fail("timeout", f"exceeded {task.timeout}s", code, res.duration)
    want_rc = int(exp.get("exit_code", 0))
    if res.returncode != want_rc:
        return _fail(_classify_error(res.stderr), f"exit {res.returncode}: {res.stderr[-300:]}", code, res.duration)
    if "stdout" in exp:
        got, want = _norm_text(res.stdout), _norm_text(exp["stdout"])
        if exp.get("stdout_sorted"):
            got, want = "\n".join(sorted(got.splitlines())), "\n".join(sorted(want.splitlines()))
        if got != want:
            return _fail("logic_error", f"stdout {got[:200]!r} != {want[:200]!r}", code, res.duration)
    for name, content in want_files.items():
        got = res.files.get(name)
        if got is None or _norm_text(got) != _norm_text(content):
            return _fail("logic_error", f"file {name}: {str(got)[:200]!r} != {content[:200]!r}", code, res.duration)
    for name, content in want_gz.items():
        got = res.gz_files.get(name)
        if got is None or _norm_text(got) != _norm_text(content):
            return _fail("logic_error", f"gz file {name}: {str(got)[:200]!r} != {content[:200]!r}", code, res.duration)
    for name in res.still_present:
        return _fail("logic_error", f"{name} should not exist after the script", code, res.duration)
    return Outcome(True, None, "", code, res.duration)


GRADERS = {"python": grade_python, "sql": grade_sql, "shell": grade_shell}


def grade(task: Task, response: str) -> Outcome:
    code = extract_code(response, task.runner)
    if not code or not code.strip():
        return _fail("format_error", "no usable code block in the response", None)
    return GRADERS[task.runner](task, code)

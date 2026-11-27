"""Intake for pasted (ChatGPT) training batches: repair chat-UI escaping, parse, execution-verify.

Chat UIs often turn JSONL into markdown: backticks, dots, underscores and asterisks get a backslash, quotes inside
strings get doubled escapes, and lines are run together. `repair` undoes that; `parse_batch` then decodes objects one
by one. `verify_file` keeps only examples whose code runs cleanly in the sandbox (python domains).
Nothing is fixed by hand: an example that still fails to parse or run is dropped and counted.
"""
from __future__ import annotations

import json
import pathlib
import re

from .extract import extract_code
from .sandbox import run_bash, run_python

# The chat UI copies text through markdown, which doubles every backslash that sits directly before ASCII
# punctuation (including another backslash) and also inserts a backslash before characters like ` * _ . : ~.
# Backslashes before letters/digits are left alone. So a run of k backslashes followed by char c came from:
#   c is punctuation: k // 2 original backslashes (odd k = one inserted markdown escape on top)
#   otherwise:        (k + 1) // 2 original backslashes (all but the last were doubled)
# Verified on real pastes: \\2 arrived as \\\2, \\n as \\\n, \" as \\", and ` as \`.
_PUNCT = set("!\"#$%&'()*+,-./:;<=>?@[]^_`{|}~")
_RUN = re.compile(r"(\\+)(.?)", re.S)


def repair(text: str) -> str:
    def undo(m):
        k, c = len(m.group(1)), m.group(2)
        j = k // 2 if c in _PUNCT else (k + 1) // 2
        return "\\" * j + c

    return _RUN.sub(undo, text)


def parse_batch(text: str) -> tuple[list[dict], int]:
    """Decode concatenated / newline-separated JSON objects. Returns (objects, undecodable_fragments)."""
    text = repair(text)
    dec, i, out, bad = json.JSONDecoder(), 0, [], 0
    while True:
        i = text.find("{", i)
        if i < 0:
            return out, bad
        try:
            obj, end = dec.raw_decode(text, i)
        except json.JSONDecodeError:
            bad += 1
            i += 1
            continue
        if isinstance(obj, dict) and "prompt" in obj and "response" in obj:
            if obj.get("files"):  # real files end with a newline; `while read` drops an unterminated last line
                obj["files"] = {k: (v if v == "" or v.endswith("\n") else v + "\n") for k, v in obj["files"].items()}
            out.append(obj)
        i = end


_SQL_RUNNER = (
    "import sqlite3, json\n"
    "con = sqlite3.connect(':memory:')\n"
    "con.executescript(open('setup.sql').read())\n"
    "rows = con.execute(open('q.sql').read().strip().rstrip(';')).fetchall()\n"
    "print(json.dumps(rows))\n"
)


def _norm_rows(rows, ordered: bool):
    def norm(v):
        return round(v, 6) if isinstance(v, float) else v

    out = [[norm(v) for v in r] for r in rows]
    return out if ordered else sorted(out, key=repr)


def _verify_sql(ex: dict, timeout: float) -> tuple[bool, str]:
    code = extract_code(ex["response"], "sql")
    if not code:
        return False, "no sql block"
    if "db_setup" not in ex or "expected_rows" not in ex:
        return False, "missing db_setup / expected_rows"
    res = run_python(_SQL_RUNNER, files={"setup.sql": ex["db_setup"], "q.sql": code}, timeout=timeout)
    if res.timed_out:
        return False, "timeout"
    if res.returncode != 0:
        lines = [l for l in res.stderr.strip().splitlines() if l.strip()]
        return False, (lines[-1] if lines else "nonzero exit")[:200]
    got = json.loads(res.stdout.strip().splitlines()[-1])
    ordered = bool(ex.get("ordered", False))
    if _norm_rows(got, ordered) != _norm_rows(ex["expected_rows"], ordered):
        return False, "rows differ from expected_rows"
    return True, ""


def _verify_shell(ex: dict, timeout: float) -> tuple[bool, str]:
    code = extract_code(ex["response"], "shell")
    if not code:
        return False, "no bash block"
    if "expected_stdout" not in ex:
        return False, "missing expected_stdout"
    res = run_bash(code, files=ex.get("files") or None, timeout=timeout)
    if res.timed_out:
        return False, "timeout"
    if res.returncode != 0:
        return False, f"exit {res.returncode}: {res.stderr.strip().splitlines()[-1][:150] if res.stderr.strip() else ''}"
    if res.stdout.strip() != ex["expected_stdout"].strip():
        return False, "stdout differs from expected_stdout"
    return True, ""


def verify_example(ex: dict, timeout: float = 20.0) -> tuple[bool, str]:
    if ex.get("domain") == "sql":
        return _verify_sql(ex, timeout)
    if ex.get("domain") == "shell":
        return _verify_shell(ex, timeout)
    code = extract_code(ex["response"], "python")
    if not code:
        return False, "no python block"
    res = run_python(code, files=ex.get("files") or None, timeout=timeout)
    if res.timed_out:
        return False, "timeout"
    if res.returncode != 0:
        lines = [l for l in res.stderr.strip().splitlines() if l.strip()]
        return False, (lines[-1] if lines else "nonzero exit")[:200]
    return True, ""


def verify_file(src, dst, report) -> dict:
    objs, bad = parse_batch(pathlib.Path(src).read_text())
    kept, dropped = [], []
    for ex in objs:
        ok, why = verify_example(ex)
        (kept if ok else dropped).append(ex if ok else {"id": ex.get("id"), "reason": why})
    pathlib.Path(dst).parent.mkdir(parents=True, exist_ok=True)
    pathlib.Path(dst).write_text("".join(json.dumps(e) + "\n" for e in kept))
    summary = {"parsed": len(objs), "undecodable": bad, "kept": len(kept), "dropped": len(dropped), "dropped_items": dropped}
    pathlib.Path(report).write_text(json.dumps(summary, indent=2))
    return summary

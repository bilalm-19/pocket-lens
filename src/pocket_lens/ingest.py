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
from .sandbox import run_python

_MD_ESCAPE = re.compile(r"(?<!\\)\\([`*._\[\]#~<>-])")


def repair(text: str) -> str:
    text = text.replace('\\\\"', '\\"')  # \\"  ->  \"   (doubled escape before a quote)
    return _MD_ESCAPE.sub(r"\1", text)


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
            out.append(obj)
        i = end


def verify_example(ex: dict, timeout: float = 20.0) -> tuple[bool, str]:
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

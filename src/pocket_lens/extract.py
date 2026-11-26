"""Pull the answer code out of a model response. Same rules for every system under test."""
from __future__ import annotations

import re

FENCE = re.compile(r"```([A-Za-z0-9_+-]*)[ \t]*\n(.*?)(?:```|\Z)", re.S)
THINK = re.compile(r"<think>.*?</think>", re.S)
LANGS = {
    "python": {"python", "py", "python3"},
    "sql": {"sql", "sqlite", "postgresql", "mysql", "plpgsql"},
    "shell": {"bash", "sh", "shell", "zsh", "console"},
}
SQL_START = re.compile(r"(?is)\s*(select|with|insert|update|delete|create|drop|alter|pragma)\b")


def extract_code(text: str, runner: str) -> str | None:
    text = THINK.sub("", text or "")
    blocks = FENCE.findall(text)
    want = LANGS[runner]
    for lang, body in blocks:  # first block in the right language
        if lang.lower() in want and body.strip():
            return body
    for lang, body in blocks:  # first untagged block
        if lang == "" and body.strip():
            return body
    if blocks:  # fenced, but only in some other language
        return None
    raw = text.strip()
    if not raw:
        return None
    if runner == "python":
        try:
            compile(raw, "<response>", "exec")
            return raw
        except SyntaxError:
            return None
    if runner == "sql" and SQL_START.match(raw):
        return raw
    return None

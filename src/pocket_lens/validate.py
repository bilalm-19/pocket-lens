"""Check the tests themselves: every reference solution must pass and every broken solution must fail."""
from __future__ import annotations

from . import graders
from .tasks import Task

FENCE_LANG = {"python": "python", "sql": "sql", "shell": "bash"}


def _as_response(task: Task, code: str) -> str:
    return f"```{FENCE_LANG[task.runner]}\n{code.rstrip()}\n```"


def validate_tasks(tasks: list[Task]) -> list[str]:
    problems: list[str] = []
    for t in tasks:
        ref = graders.grade(t, _as_response(t, t.reference))
        if not ref.passed:
            problems.append(f"{t.id}: reference FAILED [{ref.tag}] {ref.detail[:200]}")
        bad = graders.grade(t, _as_response(t, t.broken))
        if bad.passed:
            problems.append(f"{t.id}: broken solution PASSED (test too lenient)")
        elif bad.tag in ("format_error", "timeout"):
            problems.append(f"{t.id}: broken solution failed for the wrong reason [{bad.tag}] {bad.detail[:200]}")
    return problems

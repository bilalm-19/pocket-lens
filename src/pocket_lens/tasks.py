"""Eval task format, loading, and the dataset hash used by the freeze policy."""
from __future__ import annotations

import hashlib
import pathlib
from dataclasses import dataclass, field

import yaml

DOMAINS = ("data-science", "sql", "shell", "regression")
SPLITS = ("dev", "test")
REQUIRED = ("id", "domain", "split", "prompt", "reference", "broken")


@dataclass
class Task:
    id: str
    domain: str
    split: str
    prompt: str
    reference: str
    broken: str
    persona: str = ""
    difficulty: str = "medium"
    subtopic: str = ""
    files: dict[str, str] = field(default_factory=dict)  # fixture files placed in the working dir
    db_setup: str = ""  # sql: schema + data script (SQLite)
    test: str = ""  # python domains: code run after the solution, asserts on its variables
    expect: dict = field(default_factory=dict)  # sql / shell expectations
    timeout: float = 10.0
    path: str = ""

    @property
    def runner(self) -> str:
        return {"data-science": "python", "regression": "python", "sql": "sql", "shell": "shell"}[self.domain]


def load_task(path: pathlib.Path) -> Task:
    data = yaml.safe_load(pathlib.Path(path).read_text())
    missing = [k for k in REQUIRED if k not in data]
    if missing:
        raise ValueError(f"{path}: missing keys {missing}")
    if data["domain"] not in DOMAINS:
        raise ValueError(f"{path}: domain must be one of {DOMAINS}")
    if data["split"] not in SPLITS:
        raise ValueError(f"{path}: split must be one of {SPLITS}")
    task = Task(**{k: v for k, v in data.items() if k in Task.__dataclass_fields__ and k != "path"})
    task.path = str(path)
    if task.runner == "python" and not task.test:
        raise ValueError(f"{path}: python tasks need a `test`")
    if task.runner in ("sql", "shell") and not task.expect:
        raise ValueError(f"{path}: {task.runner} tasks need `expect`")
    if task.runner == "sql" and not task.db_setup:
        raise ValueError(f"{path}: sql tasks need `db_setup`")
    return task


def load_tasks(root, split: str = "all", domain: str | None = None) -> list[Task]:
    root = pathlib.Path(root)
    tasks = [load_task(p) for p in sorted(root.rglob("*.yaml"))]
    ids = [t.id for t in tasks]
    dupes = {i for i in ids if ids.count(i) > 1}
    if dupes:
        raise ValueError(f"duplicate task ids: {sorted(dupes)}")
    if split != "all":
        tasks = [t for t in tasks if t.split == split]
    if domain:
        tasks = [t for t in tasks if t.domain == domain]
    return tasks


def dataset_hash(root) -> str:
    """Content hash of every task file (path + bytes). Recorded in every result; changes if any task changes."""
    root = pathlib.Path(root)
    h = hashlib.sha256()
    for p in sorted(root.rglob("*.yaml")):
        h.update(str(p.relative_to(root)).encode())
        h.update(p.read_bytes())
    return h.hexdigest()[:16]

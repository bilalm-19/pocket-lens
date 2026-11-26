"""pocket-lens command line: eval, validate, hash."""
from __future__ import annotations

import argparse
import pathlib
import sys

import yaml

from . import runner
from .tasks import dataset_hash, load_tasks
from .validate import validate_tasks


def cmd_eval(a) -> int:
    cfg = yaml.safe_load(pathlib.Path(a.config).read_text())
    if a.split in ("test", "all"):
        print("NOTE: running the frozen test split. Use it only for numbers you will report.", file=sys.stderr)
    run_dir = runner.run_eval(cfg, a.tasks, a.out, split=a.split, domain=a.domain, limit=a.limit)
    print((run_dir / "summary.md").read_text())
    print(f"results: {run_dir}")
    return 0


def cmd_validate(a) -> int:
    tasks = load_tasks(a.tasks, split="all", domain=a.domain)
    problems = validate_tasks(tasks)
    for p in problems:
        print("PROBLEM:", p)
    print(f"validated {len(tasks)} tasks, {len(problems)} problems")
    return 1 if problems else 0


def cmd_scoreboard(a) -> int:
    from . import scoreboard

    print(scoreboard.update(a.out, a.runs, a.split))
    return 0


def cmd_dedupe(a) -> int:
    from . import dedupe

    s = dedupe.dedupe_file(a.src, a.dst, a.report, a.tasks)
    print(f"input {s['input']}, kept {s['kept']}, dropped {s['dropped']} (report: {a.report})")
    return 0


def cmd_ingest(a) -> int:
    from . import ingest

    s = ingest.verify_file(a.src, a.dst, a.report)
    print(f"parsed {s['parsed']} (undecodable {s['undecodable']}), kept {s['kept']}, dropped {s['dropped']} (report: {a.report})")
    return 0


def cmd_hash(a) -> int:
    print(dataset_hash(a.tasks))
    return 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="pocket-lens")
    sub = p.add_subparsers(dest="cmd", required=True)

    e = sub.add_parser("eval", help="score an OpenAI-compatible endpoint on the eval tasks")
    e.add_argument("--config", required=True)
    e.add_argument("--tasks", default="evals/tasks")
    e.add_argument("--split", default="dev", choices=["dev", "test", "all"])
    e.add_argument("--domain")
    e.add_argument("--limit", type=int)
    e.add_argument("--out", default="results/runs")
    e.set_defaults(fn=cmd_eval)

    v = sub.add_parser("validate", help="reference solutions must pass, broken ones must fail")
    v.add_argument("--tasks", default="evals/tasks")
    v.add_argument("--domain")
    v.set_defaults(fn=cmd_validate)

    h = sub.add_parser("hash", help="content hash of the eval tasks (for the freeze policy)")
    h.add_argument("--tasks", default="evals/tasks")
    h.set_defaults(fn=cmd_hash)

    s = sub.add_parser("scoreboard", help="regenerate the tables in results/SCOREBOARD.md from run summaries")
    s.add_argument("--runs", default="results/runs")
    s.add_argument("--out", default="results/SCOREBOARD.md")
    s.add_argument("--split", default="test", choices=["dev", "test", "all"])
    s.set_defaults(fn=cmd_scoreboard)

    d = sub.add_parser("dedupe", help="drop training examples that duplicate any eval task")
    d.add_argument("src")
    d.add_argument("dst")
    d.add_argument("--report", required=True)
    d.add_argument("--tasks", default="evals/tasks")
    d.set_defaults(fn=cmd_dedupe)

    g = sub.add_parser("ingest", help="repair, parse and execution-verify a pasted training batch")
    g.add_argument("src")
    g.add_argument("dst")
    g.add_argument("--report", required=True)
    g.set_defaults(fn=cmd_ingest)

    a = p.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    raise SystemExit(main())

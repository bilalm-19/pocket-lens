"""pocket-lens command line: eval, validate, hash, serve, route, router-eval."""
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


def cmd_serve(a) -> int:
    from .serving import gateway
    from .serving.config import load_serve
    from .serving.llama import LlamaServer

    cfg = load_serve(a.config)
    if a.parallel:
        cfg.parallel = a.parallel
    llama = None
    if not a.attach:
        missing = cfg.missing_files()
        if missing:
            print("missing files:\n  " + "\n  ".join(missing), file=sys.stderr)
            return 1
        llama = LlamaServer(cfg)
        print("starting llama-server:", " ".join(cfg.launch_command()))
        llama.start()
        llama.wait_ready()
    gw = gateway.Gateway(a.config, a.router, llama=llama)
    if a.parallel:
        gw.cfg.parallel = a.parallel
    srv = gateway.serve(gw)
    import signal

    def _stop(*_):
        raise KeyboardInterrupt  # lets the finally block stop llama-server; also works for background processes

    signal.signal(signal.SIGTERM, _stop)
    signal.signal(signal.SIGINT, _stop)
    print(f"adapters loaded: {sorted(gw.ids) or 'none'}")
    print(f"open http://{gw.cfg.gateway_host}:{gw.cfg.gateway_port}/  (OpenAI-compatible: /v1/chat/completions)")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
        if llama:
            llama.stop()
    return 0


def cmd_route(a) -> int:
    from .serving import routing

    router = routing.Router.from_config(routing.load_router(a.router), ".")
    d = router.route(a.text)
    print(d.to_dict())
    return 0


def cmd_router_eval(a) -> int:
    import json

    from .serving import routing

    router = routing.Router.from_config(routing.load_router(a.router), ".")
    known = set(router.adapter_of)
    sets: dict[str, list[tuple[str, str]]] = {}
    items = []
    for f in a.val or []:
        for line in pathlib.Path(f).read_text().splitlines():
            if line.strip():
                o = json.loads(line)
                if o.get("domain") in known:
                    items.append((routing.routing_text(o["messages"]), o["domain"]))
    if items:
        sets["held-out training-split prompts (val)"] = items
    if a.tasks:
        t = [(x.prompt, x.domain) for x in load_tasks(a.tasks, split="all") if x.domain in known]
        sets[f"eval prompts ({a.tasks}, read-only)"] = t
    lines = [f"# Router evaluation ({router.cfg.backend})\n"]
    for name, items in sets.items():
        r = routing.evaluate(router, items)
        lines.append(f"## {name}: n={r['n']}, accuracy {r['accuracy']:.1%}, router {r['ms_median']:.2f} ms median / {r['ms_p95']:.2f} ms p95\n")
        lines.append("true \\ predicted | " + " | ".join(r["labels"]))
        lines.append("--- | " + " | ".join("---" for _ in r["labels"]))
        for t_ in r["labels"]:
            lines.append(f"{t_} | " + " | ".join(str(r["confusion"][t_][p]) for p in r["labels"]))
        lines.append("\nmin confidence | coverage | accuracy on covered\n--- | --- | ---")
        for th, v in r["by_threshold"].items():
            acc = "n/a" if v["accuracy"] is None else f"{v['accuracy']:.1%}"
            lines.append(f"{th} | {v['coverage']:.1%} | {acc}")
        lines.append("")
    text = "\n".join(lines)
    print(text)
    if a.out:
        pathlib.Path(a.out).write_text(text)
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

    sv = sub.add_parser("serve", help="start llama-server + the gateway (router, adapter switching, web UI)")
    sv.add_argument("--config", default="configs/serve/adapters.yaml")
    sv.add_argument("--router", default="configs/serve/router.yaml")
    sv.add_argument("--attach", action="store_true", help="use an llama-server that is already running (not started here)")
    sv.add_argument("--parallel", type=int, help="override llama.parallel (slots)")
    sv.set_defaults(fn=cmd_serve)

    rt = sub.add_parser("route", help="show which adapter the router would pick for a prompt")
    rt.add_argument("text")
    rt.add_argument("--router", default="configs/serve/router.yaml")
    rt.set_defaults(fn=cmd_route)

    re_ = sub.add_parser("router-eval", help="router accuracy, confusion, confidence trade-off and latency")
    re_.add_argument("--router", default="configs/serve/router.yaml")
    re_.add_argument("--val", nargs="*", help="held-out jsonl files with a `domain` field")
    re_.add_argument("--tasks", help="eval tasks dir; prompts are used read-only as a router test")
    re_.add_argument("--out")
    re_.set_defaults(fn=cmd_router_eval)

    a = p.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    raise SystemExit(main())

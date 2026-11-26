"""Render results/SCOREBOARD.md tables from run summaries (results/runs/*/summary.json).

Only the block between the BEGIN/END markers is generated; notes written outside it are preserved.
"""
from __future__ import annotations

import json
import pathlib

BEGIN = "<!-- BEGIN GENERATED -->"
END = "<!-- END GENERATED -->"
DOMAINS = ["data-science", "sql", "shell", "regression"]


def load_runs(root, split: str = "test") -> list[dict]:
    runs = []
    for p in sorted(pathlib.Path(root).glob("*/summary.json")):
        d = json.loads(p.read_text())
        if split == "all" or d["meta"]["split"] == split:
            runs.append(d)
    return runs


def _cell(q: dict | None) -> str:
    if not q or q["pass_at_1"] is None:
        return "-"
    lo, hi = q["ci95"]
    return f"{100 * q['pass_at_1']:.0f}% ({100 * lo:.0f}-{100 * hi:.0f}) n={q['n']}"


def _f(x, nd=2) -> str:
    return "-" if x is None else f"{x:.{nd}f}"


def render(runs: list[dict]) -> str:
    if not runs:
        return "_No runs yet._"
    q = [
        "### Quality: pass@1 (Wilson 95% CI)",
        "",
        "| run | system | split | eval hash | " + " | ".join(DOMAINS) + " | overall |",
        "|---|---|---|---|" + "---|" * (len(DOMAINS) + 1),
    ]
    lat = [
        "### Latency: request in -> last token out",
        "",
        "| run | system | total median (s) | total p95 (s) | TTFT median (s) | router median (ms) | gen tok/s | first request (s) |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for d in runs:
        m, s = d["meta"], d["summary"]
        system = m.get("system") or m["name"]
        cells = " | ".join(_cell(s["quality"].get(dom)) for dom in DOMAINS)
        q.append(f"| {m['run_id']} | {system} | {m['split']} | `{m['dataset_hash']}` | {cells} | {_cell(s['quality']['overall'])} |")
        L = s["latency"]
        lat.append(
            f"| {m['run_id']} | {system} | {_f(L['total_s']['median'])} | {_f(L['total_s']['p95'])} | "
            f"{_f(L['ttft_s']['median'], 3)} | {_f(L['router_ms']['median'], 1)} | {_f(L['gen_tok_s']['median'], 1)} | "
            f"{_f(L['first_request_total_s'])} |"
        )
    return "\n".join(q + ["", *lat])


def update(scoreboard_path, runs_root, split: str = "test") -> str:
    path = pathlib.Path(scoreboard_path)
    block = f"{BEGIN}\n{render(load_runs(runs_root, split))}\n{END}"
    text = path.read_text() if path.exists() else "# Scoreboard\n\n"
    if BEGIN in text and END in text:
        head, rest = text.split(BEGIN, 1)
        _, tail = rest.split(END, 1)
        text = head + block + tail
    else:
        text = text.rstrip() + "\n\n" + block + "\n"
    path.write_text(text)
    return text

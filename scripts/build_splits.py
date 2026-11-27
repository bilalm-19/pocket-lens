"""Build the training sets: equal-size per-domain sets drawn from one pool, plus the mixed set (their union).

Same examples for the mixed adapter and the per-domain lenses, so total data is identical by construction.
Format = the eval's chat format exactly (same neutral system prompt per domain, user = the request, assistant = the
code block). Seeded; re-run gives identical files. Final guard: every example is re-checked against the frozen eval.
Usage: python scripts/build_splits.py
"""
from __future__ import annotations

import collections
import hashlib
import json
import pathlib
import random
import sys

sys.path.insert(0, "src")
from pocket_lens import dedupe  # noqa: E402
from pocket_lens.runner import SYSTEM_PROMPTS  # noqa: E402

SEED = 0
N_PER_DOMAIN = 120  # = size of the smallest checked pool (data-science after the independent check)
VAL_FRAC = 0.10
V = pathlib.Path("data/verified")
OUT = pathlib.Path("data/splits")
RUNNER = {"data-science": "python", "sql": "sql", "shell": "shell"}


def load(p):
    return [json.loads(l) for l in open(p) if l.strip()]


def pick_sql(rows, n, rng):
    """All ChatGPT SQLite-gap examples, then Gretel stratified by complexity to fill up to n."""
    chat = [r for r in rows if not r["id"].startswith("sql-gretel")]
    gre = [r for r in rows if r["id"].startswith("sql-gretel")]
    need = n - len(chat)
    groups = collections.defaultdict(list)
    for r in gre:
        groups[r["sql_complexity"]].append(r)
    chosen = []
    for k, g in sorted(groups.items()):
        rng.shuffle(g)
        chosen += g[: round(need * len(g) / len(gre))]
    rng.shuffle(gre)
    extra = [r for r in gre if r not in chosen]
    chosen = (chosen + extra)[:need]
    return chat + chosen


def to_chat(ex):
    return {
        "id": ex["id"],
        "domain": ex["domain"],
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPTS[RUNNER[ex["domain"]]]},
            {"role": "user", "content": ex["prompt"]},
            {"role": "assistant", "content": ex["response"].strip()},
        ],
    }


def main():
    rng = random.Random(SEED)
    pools = {"data-science": load(V / "ds-clean.jsonl"), "shell": load(V / "sh-clean.jsonl"), "sql": load(V / "sql-pool.jsonl")}
    check = pathlib.Path("data/check/clean_ids.json")
    if check.exists():  # independent-solver check: see scripts/apply_check.py
        ck = json.loads(check.read_text())
        drop, keep = set(ck["drop_ds"]), set(ck["keep_gretel"])
        pools["data-science"] = [r for r in pools["data-science"] if r["id"] not in drop]
        pools["sql"] = [r for r in pools["sql"] if not r["id"].startswith("sql-gretel") or r["id"] in keep]
        print("after check:", {d: len(r) for d, r in pools.items()})
    chosen = {}
    for d, rows in pools.items():
        rows = sorted(rows, key=lambda r: r["id"])
        if d == "sql":
            chosen[d] = pick_sql(rows, N_PER_DOMAIN, rng)
        else:
            rng.shuffle(rows)
            chosen[d] = rows[:N_PER_DOMAIN]
    OUT.mkdir(parents=True, exist_ok=True)

    index = dedupe.build_eval_index("evals/tasks")
    train_all, val_all, manifest = [], [], {"seed": SEED, "n_per_domain": N_PER_DOMAIN, "domains": {}}
    for d, rows in chosen.items():
        leaks = [r["id"] for r in rows if dedupe.check_example(r, index)]
        assert not leaks, f"eval leakage in final set: {leaks}"
        rng.shuffle(rows)
        n_val = round(len(rows) * VAL_FRAC)
        val, train = rows[:n_val], rows[n_val:]
        slug = d
        for name, part in (("train", train), ("val", val)):
            with open(OUT / f"{slug}.{name}.jsonl", "w") as f:
                for ex in part:
                    f.write(json.dumps(to_chat(ex)) + "\n")
        train_all += train
        val_all += val
        src = collections.Counter(r["id"].split("-")[1] if not r["id"].startswith("sql-gretel") else "gretel" for r in rows)
        manifest["domains"][d] = {"train": len(train), "val": len(val), "sources": dict(src)}
    for name, part in (("train", train_all), ("val", val_all)):
        part = sorted(part, key=lambda r: hashlib.sha1(r["id"].encode()).hexdigest())  # deterministic shuffle
        with open(OUT / f"mixed.{name}.jsonl", "w") as f:
            for ex in part:
                f.write(json.dumps(to_chat(ex)) + "\n")
    manifest["mixed"] = {"train": len(train_all), "val": len(val_all)}
    (OUT / "MANIFEST.json").write_text(json.dumps(manifest, indent=2))
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()

import json

from pocket_lens import dedupe
from pocket_lens.tasks import load_tasks

FIX = "tests/fixtures/tasks"


def _write(path, rows):
    path.write_text("".join(json.dumps(r) + "\n" for r in rows))


def test_dedupe_drops_leaks_and_keeps_fresh(tmp_path):
    t = load_tasks(FIX)[0]
    rows = [
        {"id": "a", "domain": t.domain, "prompt": t.prompt, "response": "x = 1"},  # exact prompt
        {"id": "b", "domain": t.domain, "prompt": t.prompt.upper() + " please", "response": "x = 1"},  # near prompt
        {"id": "c", "domain": t.domain, "prompt": "something unrelated about mapping zip codes", "response": t.reference},  # reference leak
        {"id": "d", "domain": t.domain, "prompt": "compute the rolling median of a column of sensor readings", "response": "print(1)"},  # fresh
        {"id": "e", "domain": t.domain, "prompt": "compute the rolling median of a column of sensor readings", "response": "print(1)"},  # dup within
    ]
    src, dst, rep = tmp_path / "in.jsonl", tmp_path / "out.jsonl", tmp_path / "r.json"
    _write(src, rows)
    s = dedupe.dedupe_file(src, dst, rep, FIX)
    kept = [json.loads(l)["id"] for l in dst.read_text().splitlines()]
    assert kept == ["d"]
    assert s["dropped"] == 4

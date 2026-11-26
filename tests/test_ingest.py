from pocket_lens import ingest

# Two objects run together on one line, with the markdown escaping seen in pasted chat output.
PASTED = (
    '{"id":"x1","prompt":"add avg","response":"\\`\\`\\`python\\nimport pandas as pd\\n\\n'
    'df = pd.DataFrame({\\\\"a\\\\": [1, 2]})\\nresult = df\\.sum()\\n\\`\\`\\`"}'
    '{"id":"x2","prompt":"crash","response":"\\`\\`\\`python\\nraise ValueError(\\\\"boom\\\\")\\n\\`\\`\\`"}'
)


def test_repair_and_parse():
    objs, bad = ingest.parse_batch(PASTED)
    assert [o["id"] for o in objs] == ["x1", "x2"] and bad == 0
    assert "df.sum()" in objs[0]["response"] and '{"a"' in objs[0]["response"]


def test_verify_keeps_only_running_code(tmp_path):
    src = tmp_path / "raw.txt"
    src.write_text(PASTED)
    s = ingest.verify_file(src, tmp_path / "ok.jsonl", tmp_path / "rep.json")
    assert s["parsed"] == 2 and s["kept"] == 1 and s["dropped_items"][0]["id"] == "x2"

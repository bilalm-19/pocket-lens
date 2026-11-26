import pathlib
import sys

import pytest

from pocket_lens import graders, sandbox
from pocket_lens.extract import extract_code
from pocket_lens.scoring import percentile, summarize, wilson
from pocket_lens.tasks import Task, dataset_hash, load_tasks
from pocket_lens.validate import validate_tasks

FIX = pathlib.Path(__file__).parent / "fixtures" / "tasks"


def py_task(test="assert x == 1", **kw):
    return Task(id="t", domain="regression", split="dev", prompt="p", reference="x = 1", broken="x = 2", test=test, **kw)


def fenced(code, lang="python"):
    return f"```{lang}\n{code}\n```"


# ---- extraction
def test_extract_prefers_language_block():
    text = "Here:\n```python\nx = 1\n```\nand\n```bash\nls\n```"
    assert extract_code(text, "python").strip() == "x = 1"
    assert extract_code(text, "shell").strip() == "ls"


def test_extract_strips_think_and_handles_unterminated():
    assert extract_code("<think>```python\nbad\n```</think>```python\nx = 2", "python").strip() == "x = 2"


def test_extract_raw_and_wrong_language():
    assert extract_code("x = 1\ny = 2", "python") is not None
    assert extract_code("Sure! Here you go", "python") is None
    assert extract_code("SELECT 1", "sql") == "SELECT 1"
    assert extract_code("```sql\nSELECT 1\n```", "python") is None


# ---- scoring
def test_wilson_and_percentile():
    lo, hi = wilson(5, 10)
    assert 0.23 < lo < 0.25 and 0.75 < hi < 0.77
    assert wilson(0, 0) == (0.0, 0.0)
    assert percentile([1, 2, 3, 4], 0.5) == 2.5


def test_summarize_counts_failures():
    recs = [
        {"domain": "sql", "passed": True, "tag": None, "total_s": 1.0, "ttft_s": 0.1, "router_ms": None, "gen_tok_s": 50},
        {"domain": "sql", "passed": False, "tag": "logic_error", "total_s": 2.0, "ttft_s": 0.2, "router_ms": None, "gen_tok_s": 40},
    ]
    s = summarize(recs)
    assert s["quality"]["sql"]["passed"] == 1
    assert s["quality"]["sql"]["failures"] == {"logic_error": 1}
    assert s["latency"]["total_s"]["median"] == 1.5


def test_scoreboard_update_preserves_notes(tmp_path):
    import json

    from pocket_lens import scoreboard

    recs = [{"domain": "sql", "passed": True, "tag": None, "total_s": 1.0, "ttft_s": 0.1, "router_ms": None, "gen_tok_s": 50}]
    run = tmp_path / "runs" / "r1"
    run.mkdir(parents=True)
    meta = {"run_id": "r1", "name": "n", "system": "base", "split": "test", "dataset_hash": "abc", "n_tasks": 1}
    (run / "summary.json").write_text(json.dumps({"meta": meta, "summary": summarize(recs)}))
    sb = tmp_path / "SCOREBOARD.md"
    sb.write_text("# S\n\n<!-- BEGIN GENERATED -->\nold\n<!-- END GENERATED -->\n\nMY NOTES\n")
    text = scoreboard.update(sb, tmp_path / "runs", "test")
    assert "r1" in text and "100%" in text and "MY NOTES" in text and "old" not in text


# ---- python grading
def test_python_pass_and_logic_fail():
    assert graders.grade(py_task(), fenced("x = 1")).passed
    out = graders.grade(py_task(), fenced("x = 2"))
    assert not out.passed and out.tag == "logic_error"


def test_python_cannot_fake_pass_by_exiting():
    out = graders.grade(py_task(), fenced("import sys\nsys.exit(0)"))
    assert not out.passed


def test_python_tags():
    assert graders.grade(py_task(), fenced("import nonexistent_mod_xyz")).tag == "wrong_api"
    assert graders.grade(py_task(), fenced("x = (")).tag == "format_error"
    assert graders.grade(py_task(), "no code here").tag == "format_error"
    assert graders.grade(py_task(), fenced("1/0")).tag == "crash"
    assert graders.grade(py_task(), fenced("x = undefined_name")).tag == "crash"
    assert graders.grade(py_task(), fenced("x = [].nope()")).tag == "wrong_api"


def test_python_timeout():
    out = graders.grade(py_task(timeout=1.0), fenced("while True: pass"))
    assert not out.passed and out.tag == "timeout"


# ---- sql grading
def sql_task(**exp):
    return Task(
        id="s", domain="sql", split="dev", prompt="p", reference="", broken="",
        db_setup="CREATE TABLE t(a INT, b TEXT); INSERT INTO t VALUES (1,'x'),(2,'y');",
        expect=exp,
    )


def test_sql_unordered_and_ordered():
    t = sql_task(rows=[[2, "y"], [1, "x"]], ordered=False)
    assert graders.grade(t, fenced("SELECT a, b FROM t", "sql")).passed
    t2 = sql_task(rows=[[2, "y"], [1, "x"]], ordered=True)
    assert not graders.grade(t2, fenced("SELECT a, b FROM t ORDER BY a", "sql")).passed


def test_sql_errors_and_dml_state():
    t = sql_task(rows=[[1]])
    assert graders.grade(t, fenced("SELECT nope FROM t", "sql")).tag == "wrong_api"
    assert graders.grade(t, fenced("SELEC 1", "sql")).tag == "format_error"
    dml = sql_task(rows=[[3]], post_query="SELECT COUNT(*) FROM t")
    assert graders.grade(dml, fenced("INSERT INTO t VALUES (9,'z');", "sql")).passed


# ---- shell grading
def test_shell_stdout_and_files():
    t = Task(id="h", domain="shell", split="dev", prompt="p", reference="", broken="",
             files={"in.txt": "b\na\n"}, expect={"stdout": "a\nb", "files": {"out.txt": "a\nb"}})
    ok = fenced("sort in.txt > out.txt\nsort in.txt", "bash")
    assert graders.grade(t, ok).passed
    assert not graders.grade(t, fenced("cat in.txt", "bash")).passed


def test_shell_absent_and_gz():
    t = Task(id="h", domain="shell", split="dev", prompt="p", reference="", broken="",
             files={"a.txt": "hello\n", "b.txt": "x\n"},
             expect={"gz_files": {"a.txt.gz": "hello"}, "absent": ["a.txt"], "stdout": ""})
    ok = fenced("gzip a.txt", "bash")  # replaces a.txt with a.txt.gz
    assert graders.grade(t, ok).passed
    assert not graders.grade(t, fenced("mv a.txt a.txt.gz", "bash")).passed  # renamed, not compressed
    assert not graders.grade(t, fenced("gzip -k a.txt", "bash")).passed  # original still present


def test_shell_timeout():
    t = Task(id="h", domain="shell", split="dev", prompt="p", reference="", broken="", timeout=1.0,
             expect={"stdout": ""})
    assert graders.grade(t, fenced("sleep 30", "bash")).tag == "timeout"


# ---- sandbox
def test_sandbox_uses_temp_dir_and_cleans_up():
    res = sandbox.run_python("import os; print(os.getcwd())")
    cwd = res.stdout.strip()
    assert "pl_sandbox_" in cwd and not pathlib.Path(cwd).exists()


@pytest.mark.skipif(not sandbox.network_isolation_available(), reason="unshare -rn unavailable")
def test_sandbox_blocks_network():
    code = "import socket\ns = socket.socket()\ns.settimeout(2)\ns.connect(('1.1.1.1', 80))\nprint('CONNECTED')"
    res = sandbox.run_python(code, timeout=5)
    assert "CONNECTED" not in res.stdout


def test_sandbox_rejects_path_escape():
    with pytest.raises(ValueError):
        sandbox.run([sys.executable, "-c", "pass"], files={"../evil.txt": "x"})


# ---- task files
def test_fixture_tasks_load_and_validate():
    tasks = load_tasks(FIX)
    assert {t.domain for t in tasks} == {"data-science", "sql", "shell", "regression"}
    assert validate_tasks(tasks) == []


def test_dataset_hash_is_stable_and_sensitive(tmp_path):
    (tmp_path / "a.yaml").write_text("x: 1\n")
    h1 = dataset_hash(tmp_path)
    assert h1 == dataset_hash(tmp_path)
    (tmp_path / "a.yaml").write_text("x: 2\n")
    assert dataset_hash(tmp_path) != h1

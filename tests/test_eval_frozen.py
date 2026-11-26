"""Fails if anything under evals/tasks changed since the freeze recorded in evals/VERSION."""
import pathlib
import re

from pocket_lens.tasks import dataset_hash

ROOT = pathlib.Path(__file__).parent.parent


def test_eval_set_matches_frozen_hash():
    text = (ROOT / "evals" / "VERSION").read_text()
    frozen = re.search(r"^hash:\s*(\w+)", text, re.M).group(1)
    assert dataset_hash(ROOT / "evals" / "tasks") == frozen, (
        "evals/tasks differs from the frozen set. If this is intentional, bump eval_version in evals/VERSION "
        "(and note that scores across versions are not comparable); otherwise revert the change."
    )

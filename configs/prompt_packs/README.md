# Prompt packs: every ChatGPT prompt used for training data

All prompts are kept here as the record of exactly what was asked. Raw replies live in `data/raw/` (git-ignored),
verified examples in `data/verified/` (git-ignored). Replies are processed by `pocket-lens ingest` (repairs the chat
UI's backslash escaping, then runs each example) and `pocket-lens dedupe` (drops anything matching the eval).

| Batch | Domain | Persona | Subtopic | Prompt text lives in | Raw reply |
|---|---|---|---|---|---|
| A | data-science | terse-dev | pandas groupby/rank/rolling | `data-science-batches.md` | `data/raw/ds-A.txt` |
| B | data-science | detailed-analyst | pandas time series cleaning | `data-science-batches.md` | `data/raw/ds-B.txt` |
| C | data-science | beginner | numpy + sklearn basics | `data-science-batches.md` | `data/raw/ds-C.txt` |
| S1 | shell | terse-dev | text and file tools | `shell-and-sql-gaps.md` | `data/raw/sh-S1.txt` |
| S2 | shell | detailed-analyst | bash language features | `shell-and-sql-gaps.md` | `data/raw/sh-S2.txt` |
| Q1 | sql | messy-typist | SQLite CTEs, dates, strings, NULLs | `shell-and-sql-gaps.md` | `data/raw/sql-Q1.txt` |
| D1-D6 | data-science | various | see `generated/INDEX.md` | `generated/D1.md` ... `D6.md` | `data/raw/ds-D1.txt` ... |
| S3-S8 | shell | various | see `generated/INDEX.md` | `generated/S3.md` ... `S8.md` | `data/raw/sh-S3.txt` ... |

Round 1 (A, B, C, S1, S2, Q1) was written by hand; round 2 (D1-D6, S3-S8) is expanded from templates by
`scripts/make_prompts.py`. The generic template and the lessons learned (files must be read, not built inline; expected
output must be included so answers can be checked) are in `data-science.md`.

Besides ChatGPT batches, the SQL pool also includes 340 examples from `gretelai/synthetic_text_to_sql`
(built by `scripts/build_sql_set.py`); see `docs/DATA_SOURCES.md`.

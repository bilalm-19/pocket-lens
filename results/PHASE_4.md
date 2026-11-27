# Phase 4: training data

Date: 2026-11-27. Built by `scripts/build_splits.py` (seed 0) from verified pools. The data itself is not in git
(`data/` is ignored); the scripts, prompts (`configs/prompt_packs/`) and sources (`docs/DATA_SOURCES.md`) are.

## What was built
| set | data-science | sql | shell | total |
|---|---|---|---|---|
| train | 121 | 121 | 121 | 363 (= mixed train) |
| val | 13 | 13 | 13 | 39 (= mixed val) |

- Equal size per domain (134 each = the smallest pool, shell), so the mixed adapter and the three lenses see exactly the
  same 363 training examples and the same total compute. The mixed set is the union of the per-domain sets.
- Format is the eval's chat format exactly: the same neutral system prompt per domain, the request as the user turn,
  the code block as the assistant turn. The model is never shown the input files; the request names them, as in the eval.
- Final guard: every selected example was re-checked against all 130 eval tasks (prompt and reference solution): 0 leaks.
  `val` is for watching training loss only; it is not the eval and not the post-training leakage check.

## Where the examples came from
| domain | pool before trim | sources |
|---|---|---|
| data-science | 168 | ChatGPT batches A, B, C, D1-D6 (pandas, numpy, sklearn, matplotlib) |
| shell | 134 | ChatGPT batches S1-S8 |
| sql | 356 | 340 from `gretelai/synthetic_text_to_sql` (Apache 2.0) + 16 ChatGPT SQLite-specific; trimmed to 134 keeping all 16 ChatGPT |

Data-science (34 dropped at random) and SQL (222 dropped, stratified by complexity) were trimmed to the shell size.
The full verified pools remain on disk if more data is wanted later.

## How examples were checked
- data-science: runs without error on the pinned library versions in the sandbox. NOT checked for answer correctness.
- shell: stdout must equal the expected output ChatGPT supplied (inputs created in the sandbox). 
- sql (ChatGPT): result rows must equal the expected rows. sql (Gretel): runs on SQLite from its own schema and returns
  at least one row; correctness of the query logic is NOT checked.
- Yield from ChatGPT batches: roughly 85% of examples survived. Most drops were an expected output that disagreed with
  the batch's own script (awk batch S4 was worst: 8 of 20).

## Caveats
- 121 examples per domain is small. Expect modest adapter gains and wide confidence intervals; this is a first,
  honest test, not a tuned result.
- Data-science and Gretel-SQL examples can run cleanly and still be wrong.
- One generator (ChatGPT) plus Gretel; the eval was written by Claude, so author and style differ (intended).
- ChatGPT's chat UI corrupted backslashes when copying; `pocket-lens ingest` reverses it exactly (rule documented in
  `src/pocket_lens/ingest.py`), and every example is executed after repair, so a bad repair shows up as a drop.

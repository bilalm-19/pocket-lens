# 002: Eval harness (quality + latency)

**Status:** done (frozen v1; the cold-vs-warm adapter-switch latency item moves to task 007 once the router exists)
**Phase:** 2

## Goal
~130 executable tasks across three domains plus a sandboxed runner that scores AND times any OpenAI-compatible
endpoint, so the same code evaluates base, mixed, and routed systems.

## Scope (decided 2026-11-26)
| Domain | Stack | Task style | Test |
|--------|-------|-----------|------|
| `data-science` | Python: pandas, numpy, scikit-learn, matplotlib | transform/analyse/model/plot snippets | run code on fixture data; check resulting values/objects (plots: check figure properties, not looks) |
| `sql` | SQLite | queries (joins, aggregates, window functions, CTEs, subqueries) + a few INSERT/UPDATE | run on a fixture DB; compare result rows to expected (order ignored unless the task requires it); DML: check table state |
| `shell` | bash on Linux | one-liners/short scripts over fixture files | run in a throwaway dir; check stdout/exit code/resulting files |
| regression | general Python | ~10 non-domain coding tasks | detect general-coding damage from adapters |

Web (TS/JS) is dropped for now (needs Node/TS tooling, hardest to sandbox). Architecture stays open to add it later.

## Size
3 domains x 40 tasks = 120 (15 `dev`, 25 `test` per domain) + ~10 regression = ~130.

## Task design
- Plan tasks as a grid: domain x subtopic x difficulty x persona/prompt style (terse, detailed, formal, messy, ...),
  defined in `configs/personas.yaml`. Include deliberately messy/terse prompts.
- Task format (YAML/JSON): id, domain, split, prompt, setup files/data, test, reference solution, broken solution.
- Every task needs a reference solution that PASSES its test and a deliberately broken one that FAILS it.
- Tests check results, not just "ran without error".
- Eval is written by Claude (training data comes from other authors; see task 004).

## Freeze policy
Build the eval set once, then freeze it. Tasks, tests and reference solutions live in `evals/` with a version and
content hash; every result records the version it used. Editing a task bumps the version and old/new scores are not
compared. Reference solutions are the answer key: they never enter training data.

## Steps
- [x] Sandboxed runner (`src/pocket_lens/sandbox.py`): temp dir, minimal env, rlimits, process-group kill on timeout, no network via `unshare -rn` (verified). Python tasks: random sentinel stops `sys.exit(0)` faking a pass. SQL (SQLite) and shell graded by the parent.
- [x] Scoring: pass@1 per domain + Wilson 95% CI; heuristic failure tags (format_error, timeout, wrong_api, deprecated_api, logic_error, crash)
- [x] Latency: client wall clock, TTFT, generation tok/s, router ms via `X-Router-Ms` header; median/p95; first request flagged cold
- [x] Output to `results/runs/<run-id>/` (config.yaml, outputs.jsonl, summary.json, summary.md); eval dataset hash + git state recorded
- [x] CLI: `pocket-lens eval | validate | hash`; 18 unit tests; verified live against llama-server on 4 fixture tasks (`tests/fixtures/tasks`, NOT part of the eval)
- [x] `pocket-lens scoreboard` renders the generated tables in `results/SCOREBOARD.md` (notes outside the markers are kept)
- [ ] Cold vs warm latency beyond "first request" (adapter-switch case) once the router exists
- [x] `configs/personas.yaml`: quotas, difficulty mix, 6 personas, subtopics per domain
- [x] `evals/AUTHORING.md`: the brief/quality bar for task authors (also the agent brief)
- [x] Author tasks + fixtures in `evals/tasks/<domain>/` (three Opus agents): 130 tasks (ds 40, sql 40, shell 40, regression 10; 49 dev / 81 test; 39 easy / 65 medium / 26 hard); `pocket-lens validate` = 0 problems (re-run by Claude).
- [x] Independent Opus audit (0 blockers, 8 major, 13 minor); all majors and cheap minors fixed by the authors; Claude replayed the auditor's ~310 saved variants. See `results/PHASE_2.md`.
- [x] FROZEN as eval v1, hash `cdfff237e564caca` (`evals/VERSION`, `evals/tasks` read-only, `tests/test_eval_frozen.py`)
- [ ] Split into `dev` (iterate on it) and `test` (frozen; run only for reported numbers)
- [ ] Freeze: version + content hash recorded in `evals/`
- [ ] Optional: external sets (e.g. DS-1000), test only, never trained on

## Done when
- [ ] `pocket-lens eval --target <endpoint>` prints a per-domain quality table, failure breakdown, and latency table
- [ ] Reference solutions for every task pass; deliberately broken ones fail
- [ ] Eval version/hash recorded and the set is frozen

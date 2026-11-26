# 002: Eval harness (quality + latency)

**Status:** todo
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
- [ ] Write `configs/personas.yaml` and the scenario grid
- [ ] Sandboxed runner per domain: Python subprocess; SQLite in-memory/temp DB; shell in a throwaway dir (timeout, temp dir, no network if feasible)
- [ ] Author tasks + fixtures; validate each against its reference and broken solutions
- [ ] Split into `dev` (iterate on it) and `test` (frozen; run only for reported numbers)
- [ ] Scoring: pass@1 per domain with 95% confidence intervals; failure-type tags (wrong API, deprecated API, logic, format, crash, timeout)
- [ ] Latency: per request record router ms, TTFT, generation tok/s, total wall-clock (request in -> last token out), cold vs warm; median and p95
- [ ] Output to `results/runs/<run-id>/` (config, raw outputs, scores, timings) and render `results/SCOREBOARD.md`
- [ ] Freeze: version + content hash recorded in `evals/`
- [ ] Optional: external sets (e.g. DS-1000), test only, never trained on

## Done when
- [ ] `pocket-lens eval --target <endpoint>` prints a per-domain quality table, failure breakdown, and latency table
- [ ] Reference solutions for every task pass; deliberately broken ones fail
- [ ] Eval version/hash recorded and the set is frozen

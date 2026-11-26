# Eval task authoring brief

Read this fully before writing tasks. It is also the brief for any agent that authors tasks.

## Goal
Write executable, unambiguous eval tasks for ONE domain, following `configs/personas.yaml` (quotas, subtopics,
difficulty mix, persona styles). Tasks go in `evals/tasks/<domain>/<id>.yaml`. The harness and its schema are in
`src/pocket_lens/` (see `tasks.py`, `graders.py`); working examples are in `tests/fixtures/tasks/`.

## Task file (YAML)
Common: `id`, `domain`, `split` (dev|test), `persona`, `difficulty`, `subtopic`, `prompt`, `reference`, `broken`,
optional `timeout` (default 10 s), optional `files` (fixture files placed in the working dir).
- `data-science` and `regression`: `test` = Python code that runs AFTER the solution in the same script and asserts on
  the solution's variables. The prompt must state the input file name(s) and the exact result variable name/type.
- `sql` (SQLite): `db_setup` = schema + data script; `expect: {rows: [[...]], ordered: true|false}`; DML tasks add
  `expect.post_query` (a SELECT whose rows are compared after the model's statements ran).
- `shell` (bash): `files` fixtures; `expect: {stdout, stdout_sorted?, exit_code?, files: {name: content},
  gz_files: {name.gz: gunzipped content}, absent: [paths that must not exist afterwards]}`.
  Grade results only (output and final file state), never how the script is written: do not put rules in prompts that
  the expectations cannot check (e.g. "no loops", "only parameter expansion").
IDs: `ds-001`, `sql-001`, `sh-001`, `reg-001`, ... unique across the whole eval.

## Rules (the quality bar)
1. **One correct interpretation.** If two reasonable readings give different results, fix the prompt. Personas change
   wording, not precision about WHAT is wanted (file names, result variable, ordering, ties, column names).
2. **Test results, not code shape.** Assert on values/state. Use tolerances for floats. Never depend on unseeded
   randomness, dict/set ordering, or the current date/time.
3. **Hard to game.** Fixture data should be non-trivial so a hard-coded answer is unlikely to pass; the test should
   fail for plausible wrong approaches (that is what `broken` demonstrates: a realistic mistake, not nonsense).
4. **Reference passes, broken fails.** `pocket-lens validate --tasks evals/tasks --domain <d>` must report 0 problems.
   `broken` must fail because of the test, not because of a syntax error or timeout.
5. **No network, no files outside the fixtures.** Runs in a throwaway dir, 10 s limit, 4 GB memory.
6. **Original tasks.** Do not copy problems from public benchmarks (DS-1000, HumanEval, MBPP, Spider, NL2Bash,
   MultiPL-E) or tutorials verbatim; write your own scenarios and data. This protects the eval from leakage.
7. **Do not mention or leak the answer** in the prompt (no function names that give it away beyond what is asked).
8. **Follow the quotas and mix** in `configs/personas.yaml`: count per split, spread across subtopics, difficulty mix,
   persona shares. Cover every subtopic. Hard tasks should need real multi-step reasoning for a 4B model.
9. Stack: Python 3.12 with pandas 3, numpy 2, scikit-learn 1.9, matplotlib (Agg backend), SQLite (python `sqlite3`),
   bash on Linux with standard coreutils. Use APIs that exist in these versions.

## Isolation
Authors must not read or use training data, and training-data work never sees `evals/`. After the freeze, `evals/` is
read-only for everyone (version + hash recorded).

## Done when (per domain)
- Quotas met exactly; every subtopic covered; `validate` reports 0 problems; no duplicate ids.
- Report back: counts per split/difficulty/persona/subtopic, anything ambiguous you resolved, any task you were unsure about.

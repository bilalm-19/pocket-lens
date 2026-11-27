# Phase 2: eval harness and frozen eval set (v1)

Date: 2026-11-26. Eval version 1, hash `cdfff237e564caca` (see `evals/VERSION`).

## What was built
- Harness (`src/pocket_lens/`): sandboxed runner (temp dir, minimal env, rlimits, process-group kill on timeout, no
  network via `unshare -rn`), graders for python / sql (SQLite) / shell, pass@1 with Wilson 95% CI, heuristic failure
  tags, latency (client wall clock, TTFT, generation tok/s, router ms), per-run records in `results/runs/<id>/`,
  `pocket-lens eval | validate | hash | scoreboard`. 21 tests.
- Eval set: 130 tasks. data-science 40, sql 40, shell 40, regression 10. 49 dev / 81 test. 39 easy / 65 medium / 26 hard.
  Six personas (terse, detailed, formal, messy, beginner, senior). Written by three Opus agents following
  `evals/AUTHORING.md` and `configs/personas.yaml`; every task has a reference solution that passes and a realistic
  broken one that fails.

## Audit before freezing (independent Opus agent)
Verdict: 0 blockers, 8 major, 13 minor. The auditor wrote its own solutions BEFORE reading references for 129 of 130 tasks:
all passed, none disagreed with a reference. 34 alternative correct approaches all passed (graders are fair). About 110
plausible wrong variants were tried; 14 passed, 8 of them major leniency gaps:
ds-032 (refit step unchecked), ds-028 (tie band), sql-017 (drafts exclusion), sql-031 (approximate age formula),
sh-027 (literal vs regex), sh-034 / 035 / 036 (file absence / gzip content / extra extraction).

## Fixes (result-only grading principle)
- Harness: new `expect.absent` and `expect.gz_files` for shell tasks; run metadata now records pandas / numpy /
  scikit-learn / matplotlib versions.
- Task data changed so wrong methods give different results (ds-032, ds-028 with an exact expected k, sql-017, sql-031,
  sh-027, sh-034/035/036 and minor ds/sh cases); literal anchors added to the sklearn tests; stated types now asserted;
  code-shape rules the grader cannot enforce (e.g. "no loops", "only parameter expansion") were removed from prompts;
  SQL prompts now say rounded values must be numeric.
- Re-check by Claude: replayed all ~310 of the auditor's saved solutions and wrong variants against the fixed tasks. Every
  difference from the auditor's expectation was an intended effect of a fix, or a variant that follows the old prompt
  (e.g. ds-028 used seed 7, now 2). Independent ds-028 solutions pass; in-place shuffle fails.

## Known limits (accepted, documented)
- Hard-coded outputs still pass for a few tasks (sh-031, sh-036). Not a realistic threat: the model never sees fixtures.
- sklearn anchors are pinned to scikit-learn 1.9.1; an upgrade that moves them means the environment changed, not the task.
- Three near-duplicate anti-join SQL tasks (sql-014 / 025 / 037), sh-010 / sh-028, ds-019 / sh-021; regression dev has no
  json subtopic (4 tasks only). Some tasks follow well-known patterns (original wording and data, low leakage risk).
- Output normalisation strips leading/trailing whitespace; SQL compares number vs text strictly; shell tasks require
  exit status 0 by default.
- The authors' `broken` and the auditor's expected rows originate from the same reference queries for SQL; the auditor
  re-derived independently for all 40 SQL tasks and found no disagreement.
- Cold vs warm latency beyond "first request" (adapter-switch case) is not measured until the router exists.

## Decisions
- Eval v1 is frozen: `evals/tasks` is read-only and a test fails if its hash changes. Any change bumps the version;
  scores across versions are not compared.

## Next
Task 003: run the baseline (base Qwen3.5-4B, Q4_K_M and Q8_0) on the frozen `test` split (use `dev` for any harness
shakedown), record the per-domain table, failure breakdown and latency in `results/SCOREBOARD.md`.

## Addendum 2026-11-27: prompt-sufficiency review of the frozen eval (read-only)
After the same question exposed many underspecified prompts in the training data, all 130 frozen tasks were reviewed by three
independent Sonnet reviewers: could a solver who reads ONLY the prompt (plus file names) reach the expected result, with
nothing in the grader depending on an unstated fact? Result: 130 of 130 sufficient (python 50, sql 40, shell 40), 0 gaps,
0 contradictions, 0 too-strict. The reviewers read the tasks, they did not re-run the references (the freeze process already
did). Spot-checked by hand: sh-033 and sh-004 state the exact output format, ordering and tie-break; the sandbox sets
LANG=C.UTF-8, consistent with the prompts' 'C byte order'. Eval v1 stays frozen and unchanged; baselines stand.
Limits unchanged: small n (25 per domain, 81 test tasks), so only large differences are detectable.

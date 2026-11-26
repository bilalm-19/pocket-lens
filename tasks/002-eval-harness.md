# 002: Eval harness

**Status:** todo
**Phase:** 2

## Goal
~100 executable data-science tasks plus a sandboxed runner that scores any OpenAI-compatible endpoint.

## Steps
- [ ] Task format (YAML/JSON): prompt, category, setup data, executable test checking results
- [ ] Categories: pandas, plotting, sklearn, sql, general, + a few non-DS regression tasks
- [ ] Split into `dev` (used while iterating) and `test` (frozen, run only for reported numbers)
- [ ] Sandboxed runner (subprocess, timeout, temp dir, no network if feasible)
- [ ] Scoring: pass@1 per category with confidence intervals; failure-type tags
- [ ] Results written to `results/runs/<run-id>/` (config, raw outputs, scores) and rendered to `results/SCOREBOARD.md`
- [ ] Optional: DS-1000 as test-only

## Done when
- [ ] `pocket-lens eval --target <endpoint>` produces a per-category table and failure breakdown
- [ ] Reference solutions for every task pass; deliberately broken ones fail

## Open questions for user
Which categories matter most? Preferred libraries (pandas vs polars, matplotlib vs plotly)?

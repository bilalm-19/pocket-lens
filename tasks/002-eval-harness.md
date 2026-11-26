# 002: Eval harness (quality + latency)

**Status:** todo
**Phase:** 2

## Goal
Executable tasks across four domains plus a sandboxed runner that scores AND times any OpenAI-compatible endpoint,
so the same code evaluates base, mixed, and routed systems.

## Steps
- [ ] Task format (YAML/JSON): prompt, domain, setup files/data, executable test that checks results (not just "runs")
- [ ] Domains: `data-science` (pandas/sklearn/plotting), `sql`, `shell`, `web` (TS/JS); ~40-50 tasks each, plus a few regression tasks
- [ ] Split `dev` (iterate on it) and `test` (frozen; run only for reported numbers)
- [ ] Sandboxed runner per domain: Python subprocess; SQL against SQLite/DuckDB; shell in a throwaway dir; TS/JS via node (needs node in WSL)
- [ ] Scoring: pass@1 per domain with confidence intervals; failure-type tags (wrong API, deprecated API, logic, format, crash, timeout)
- [ ] Latency: per request record router ms, TTFT, generation tok/s, total wall-clock (request in -> last token out), cold vs warm; median and p95
- [ ] Output to `results/runs/<run-id>/` (config, raw outputs, scores, timings) and render `results/SCOREBOARD.md`
- [ ] Optional: DS-1000 / MultiPL-E style external sets, test only

## Done when
- [ ] `pocket-lens eval --target <endpoint>` prints a per-domain quality table, failure breakdown, and latency table
- [ ] Reference solutions for every task pass; deliberately broken ones fail

## Open questions for user
Preferred libraries (pandas vs polars, matplotlib vs plotly, React vs plain TS)? Which SQL dialect? bash or zsh?

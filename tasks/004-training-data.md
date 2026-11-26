# 004: Training data

**Status:** todo
**Phase:** 4

## Goal
A few hundred to a few thousand clean, deduped, executable-verified examples.

## Design
Per-domain sets (`data-science`, `sql`, `shell`, `web`) drawn from one pool; the `mixed` set is the union of the same
examples, so the mixed adapter and the lenses see the same total data.

## Steps
- [ ] Inventory sources: user's own past code, open DS code datasets, generated examples (kept only if they pass execution)
- [ ] Record each source's license in `docs/DATA_SOURCES.md`
- [ ] Dedupe against ALL eval tasks (exact + near-duplicate); save a dedupe report
- [ ] Log failure categories from the baseline that the data should target

## Needs user decision
If using Claude-generated data, user checks Anthropic's usage terms first (they restrict using outputs to train competing models). Flag only; do not decide.
Personal code stays out of git.

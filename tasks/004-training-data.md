# 004: Training data

**Status:** done (363 train + 39 val examples, equal per domain; see `results/PHASE_4.md`)
**Phase:** 4

## Goal
A few hundred to a few thousand clean, deduped, executable-verified examples.

## Design
Per-domain sets (`data-science`, `sql`, `shell`) drawn from one pool; the `mixed` set is the union of the same
examples, so the mixed adapter and the lenses see the same total data.

## Decisions so far
User has no personal code to train on. Plan: (1) openly licensed public datasets first (SQL, shell), filtered by
execution; (2) frontier-model-generated examples (Claude or ChatGPT) for gaps, execution-verified. Approved by the
user (2026-11-26). Generation happens after the harness and baseline exist ("not yet"). Open-model generation
(e.g. Qwen3.5-9B) remains an optional free alternative.
Generator for training data: ChatGPT (user pastes prompts, saves output to files) plus public datasets. Eval is written
by Claude, so the two have different authors. When this stage starts, Claude supplies the exact ChatGPT prompts,
built from `configs/personas.yaml` + the scenario grid (domain, subtopic, difficulty, persona/prompt style).
Leakage guard: eval tasks are authored first and separately; training prompts come from a different topic taxonomy;
dedupe against the frozen eval is mandatory.

## Steps
- [ ] Inventory sources: user's own past code, open DS code datasets, generated examples (kept only if they pass execution)
- [~] Record each source (docs/DATA_SOURCES.md started; licences still to verify on live cards) in `docs/DATA_SOURCES.md`: URL, version, licence, what we used, and the attribution the licence requires; keep required notices (CC-BY credit, MIT/Apache notices) in the repo; for per-file-licence sources (e.g. The Stack) keep the licence per example and use permissive files only
- [x] (README created) Add a "Credits and licences" section to the README (Qwen3.5 Apache 2.0, llama.cpp MIT, datasets used)
- [x] Dedupe tool built (pocket-lens dedupe; src/pocket_lens/dedupe.py, tests/test_dedupe.py); run it on every batch
- [ ] Log failure categories from the baseline that the data should target

## Notes
Personal code (if any is added later) stays out of git.

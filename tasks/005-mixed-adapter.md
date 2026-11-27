# 005: Mixed adapter (the control)

**Status:** in progress. First result was negative (adapter worse than base); the training method was reworked. See
`results/PHASE_5.md` and `docs/TRAINING_FIX_PLAN.md`. Done when the method is frozen and the mixed adapter has a row on the
frozen test split.
**Phase:** 5

## Goal
Train ONE LoRA on all three domains' data together, and measure it against base. This is the system the routed
multi-adapter setup must beat to justify itself. Also proves the training and serving pipeline end to end.

## Fixed recipe
Define the training recipe once in `configs/` (LoRA rank, lr, epochs, seed, budget) and reuse it unchanged for every
lens in task 006. Each run saves its config and a hash of its training data.

## Steps
- [ ] QLoRA via Unsloth; config in `configs/`; fixed seed; run in the background with a log file
- [ ] Training budget = the SAME total examples and steps the per-domain lenses will use in aggregate (record it)
- [ ] Serve base + mixed adapter; run the `test` split with settings identical to the baseline
- [ ] Compare per domain and on regression tasks; compare latency and VRAM
- [ ] Add the row to `results/SCOREBOARD.md`; write `results/PHASE_5.md`

## Done when
- [ ] Base vs mixed table with confidence intervals exists, including any regressions

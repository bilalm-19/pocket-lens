# 005: General DS lens + before/after eval

**Status:** todo
**Phase:** 5

## Goal
Train one general data-science LoRA lens and show baseline vs improved on the frozen test set.

## Steps
- [ ] QLoRA via Unsloth, config in `configs/`, fixed seed, run in background with log file
- [ ] Serve base + lens, run the `test` split with identical settings as the baseline
- [ ] Compare per category and on regression tasks; also compare speed (tok/s, TTFT) and VRAM
- [ ] Add the row to `results/SCOREBOARD.md`; write `results/PHASE_5.md`
- [ ] Decide: stop here, or proceed to specialist lenses (task 006) only for lagging categories

## Done when
- [ ] Baseline vs lens table with confidence intervals exists and is honest, including any regressions

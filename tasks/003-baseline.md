# 003: Small candidate bases + baseline

**Status:** todo
**Phase:** 1, 3

## Goal
Pick the small base model using our own eval, and record the baseline all other systems are compared to.

## Steps
- [ ] Verify what is current in the ~1.5-4B range; shortlist 2-3, including at least one coder model
- [ ] Prefer permissive licenses (Apache 2.0 / MIT); check the base has a LoRA-friendly path in Unsloth and llama.cpp
- [ ] Run each through the harness (same prompts, sampling, seed, quantization)
- [ ] Record per-domain table, failure breakdown, latency, tok/s, VRAM
- [ ] Choose base; log reasoning in `docs/DECISIONS.md`

## Done when
- [ ] Baseline row per candidate in `results/SCOREBOARD.md`; the chosen base's row marked as THE baseline
- [ ] `results/PHASE_3.md` written

## Needs user approval
Each model download > 2 GB.

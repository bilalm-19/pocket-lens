# 003: Candidate base models + baseline

**Status:** todo
**Phase:** 1, 3

## Goal
Pick the base model using our own eval, and record the baseline everything else is compared to.

## Steps
- [ ] Verify current candidates (check what is current; do not trust the planning list blindly): one ~3-4B, one ~7-9B, one small coder
- [ ] Prefer permissive licenses (Apache 2.0 / MIT)
- [ ] Run each through the harness (same prompts, same sampling settings, fixed seed)
- [ ] Record per-category table + failure breakdown + tok/s + VRAM for each
- [ ] Choose base; log the reasoning in `docs/DECISIONS.md`

## Done when
- [ ] Baseline row for each candidate in `results/SCOREBOARD.md`
- [ ] `results/PHASE_3.md` written; chosen base's baseline is marked as THE baseline

## Needs user approval
Each model download > 2 GB.

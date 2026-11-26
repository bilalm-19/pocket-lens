# 003: Small candidate bases + baseline

**Status:** todo
**Phase:** 1, 3

## Goal
Pick the small base model using our own eval, and record the baseline all other systems are compared to.

## Starting choice
ONE model for now: Qwen3.5-4B, non-thinking (see `[DECISION]` entries in `.local/LOG.md`), subject to the tooling gate (Unsloth QLoRA +
llama.cpp `--lora` load). No multi-model bake-off yet. Only if the gate fails, or our baseline is clearly poor, do we
try a fallback (Phi-4-mini MIT, Qwen2.5-Coder-3B research-licence, Qwen3.5-2B); thinking mode is a later experiment.

## Steps
- [ ] Pass the tooling gate with Qwen3.5-4B (train a tiny LoRA in Unsloth; load it via llama.cpp `--lora`)
- [ ] Run it through the harness (fixed prompts, sampling, seed, quantization, non-thinking)
- [ ] Record per-domain table, failure breakdown, latency, tok/s, VRAM
- [ ] Confirm the base with a new `[DECISION]` line in `.local/LOG.md` (or switch to a fallback and say why)

## Done when
- [ ] Baseline row per candidate in `results/SCOREBOARD.md`; the chosen base's row marked as THE baseline
- [ ] `results/PHASE_3.md` written

## Needs user approval
Each model download > 2 GB.

# 003: Small candidate base + baseline

**Status:** done (baseline and the "base + explicit system prompt" control recorded)
**Phase:** 1, 3

## Goal
Pick the small base model using our own eval, and record the baseline all other systems are compared to.

## Outcome
Qwen3.5-4B (non-thinking) passed the tooling gate (task 001) and was baselined on the frozen test split in two
quantizations. Baseline = Q4_K_M: 52% (41-62) overall, median total latency 2.27 s, 76 tok/s. Q8_0: 48% (38-59), 2.68 s,
58 tok/s: equal within noise, slower. Details, failure breakdown and caveats in `results/PHASE_3.md`; tables in `results/SCOREBOARD.md`.
No multi-model bake-off (user decision); fallbacks (Phi-4-mini, Qwen2.5-Coder-3B, Qwen3.5-2B) were not needed.

## Steps
- [x] Tooling gate with Qwen3.5-4B (train a LoRA in Unsloth, load it via llama.cpp `--lora`): passed
- [x] Run it through the harness (fixed prompts, sampling, seed, quantization, non-thinking), `dev` shakedown then `test`
- [x] Record per-domain table, failure breakdown, latency, tok/s
- [x] Confirm the base (`[DECISION]` in `.local/LOG.md`)
- [x] Control: base + explicit system prompt: 41/81 vs 42/81 baseline (no overall gain; ds 9 -> 12). See `results/PHASE_3.md`

## Done when
- [x] Baseline rows in `results/SCOREBOARD.md`; `results/PHASE_3.md` written

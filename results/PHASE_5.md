# Phase 5: the mixed adapter (one adapter, all domains) and what it took to make tuning help

Date: 2026-11-27. Status: in progress. Names follow `docs/NAMING.md`. Full narrative and options: `docs/TRAINING_FIX_PLAN.md`.
All adapters use the same recipe (`configs/train/recipe.yaml`: QLoRA r=16, lr 2e-4, 3 epochs, effective batch 8, seed 0)
and are served as GGUF LoRA on the Q4_K_M base, non-thinking, temperature 0.

## Headline
- On the FROZEN TEST split the first adapter (Mixed, ChatGPT answers, raw) was WORSE than the untuned base:
  26/81 (32%, CI 23-43%) vs 42/81 (52%, CI 41-62%). Shell fell furthest (14 to 4 of 25).
- Training on ChatGPT's answers made the model imitate terse, dense one-liners with invented flag combinations. Training on
  the model's OWN answers that passed tests, to prompts that state what output is wanted, removed the damage and gave a small
  gain on dev. The gain is not yet established (see caveats). The test split has not been run for the later adapters.

## Test split (frozen eval v1, n = 81, reported)
| | data-science (25) | sql (25) | shell (25) | regression (6) | overall (81) |
|---|---|---|---|---|---|
| Base (untuned) | 9 | 15 | 14 | 4 | 42 (52%) |
| Mixed, ChatGPT answers (raw) | 7 | 12 | 4 | 3 | 26 (32%) |
Latency (mixed raw): median 1.66 s, p95 4.6 s, TTFT 0.28 s, about 63 tok/s (the base: 2.27 s median; shorter answers).
Run: `results/runs/20261127-145156-mixed-v1-q4km`.

## Dev split (n = 49, used to choose methods; not for reporting a claim)
| System | overall | data-science (15) | regression (4) | shell (15) | sql (15) |
|---|---|---|---|---|---|
| Base (untuned) | 25 | 4 | 1 | 9 | 11 |
| Mixed, ChatGPT answers (raw, 363) | 18 | 5 | 1 | 4 | 8 |
| Mixed, ChatGPT answers (cleaned, 324) | 20 | 5 | 1 | 6 | 8 |
| Mixed, own passing answers (mini, 67 ex.) | 24 | 6 | 1 | 8 | 9 |
| Mixed, own passing answers (123 ex.) | 23 | 6 | 1 | 7 | 9 |
| Mixed, own passing answers, repaired prompts (166 ex.) | **27** | **8** | 2 | 7 | 10 |
Dev outputs are in `.local/dev_runs/` (not committed).

## Held-out training-style prompts (never trained on, greedy, tests built from verified solutions)
| System | data-science (18) | sql (29) | shell (29) |
|---|---|---|---|
| Base | 1 | 24 | 16 |
| Mixed, own passing answers, repaired prompts | 6 | 24 | 15 |

## Hinted round (64 prompts the base never solved on the repaired set)
Plain-language approach hints (written from verified solutions, no code) were added to the prompt for sampling only. With a
hint, 39 of 64 prompts got a passing attempt (ds 18/33, shell 16/24, sql 5/7). Data-science passes were not near-copies
(0 of 87); shell 10 of 49 and SQL 24 of 35 passing attempts were near-copies (similarity >= 0.8) and dropped. 36 answers
kept (18 ds, 15 shell, 3 sql), hint removed from the training prompt, added to the 166 own-answer examples (202 total,
78 steps). Result: dev 25/49 (ds 7, general 2, shell 5, sql 11), held-out ds 7/18, sql 24/29, shell 13/29.
Not better than the 166-example adapter (dev 27; held-out 6/24/15) and shell is below untuned (dev 5 vs 9). Hints are not
adopted. Frozen method candidate: the base's own passing answers on repaired prompts, no hints (166 examples).

## What was checked along the way
- Not the GGUF conversion: the raw adapter scored 16/49 on dev run directly in PyTorch vs 18/49 through llama.cpp.
- Not mainly wrong answers: shell answers were verified against expected output yet shell fell most; an independent solver
  agreed with 120 of 134 data-science answers; 97 of 207 checked Gretel SQL answers were wrong and removed.
- Prompt sufficiency (new): 99 of 306 testable training prompts did not determine their expected output (stored values like
  'TX', unstated headers/separators, ordering) and were repaired; 6 were contradictory/unreasonable and dropped. Repairing them
  raised the base's own greedy pass rate on training prompts (SQL 62% to 81%, shell 38% to 50%, data-science 12% to 17%).
- The same sufficiency review of all 130 frozen eval tasks found 130 of 130 sufficient (`results/PHASE_2.md` addendum).
- Reinforcement learning (GRPO) was piloted and is too slow on this GPU (3.6 and about 12.5 minutes for the first two steps,
  GPU at 7.8 of 8 GB); not used.
- Hinted sampling pilot (30 never-solved prompts): plain-language hints solved many without copying (ds 5/10, shell 8/10),
  code hints mostly produced near-copies; SQL hints supplied missing facts, so those solves were not skill.

## Caveats (read before quoting any number)
- Dev (49) and the held-out sets (18 to 29 per domain) are small; differences of a few tasks are noise. Only the first
  drop (25 to 18) is a clear signal.
- Dev has been used repeatedly to choose the next experiment, so it is no longer a clean unseen check.
- The later adapters have NOT been run on the frozen test split. That run is reserved for the final frozen method, done once
  for base, mixed and routed together.
- Data-science and the earlier Gretel-SQL data were verified by running and by an independent solver, not by hand.

## Next
Hinted sampling on the remaining never-solved prompts (ds 32, shell 21, sql 7), retrain, compare on the same held-out sets;
then freeze the method and train the three lenses (task 006) with the identical recipe and budget.

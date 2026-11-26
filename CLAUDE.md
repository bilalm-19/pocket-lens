# pocket-lens

A small, fast, local data-science coding assistant on a laptop (RTX 5060, **8 GB VRAM hard ceiling**).
One base model stays on the GPU; small task-specific LoRA adapters ("lenses") sit on top; a lightweight
router (embedding + logistic regression, not an LLM) picks the lens. Served via llama.cpp behind an
OpenAI-compatible API.

**Goal:** measurably beat the untuned base model on the user's data-science work, while staying fast locally.
Every claim needs a number from `results/`. Full background: `docs/PLAN.md`.

## Start of every session
1. Read `tasks/INDEX.md`, then open the task marked `in-progress` and work from that file.
2. Read the last ~50 lines of `.local/LOG.md` (private, gitignored).
3. Append to `.local/LOG.md` when you finish a chunk of work or make a decision.

## Rules
- **Eval first.** Nothing is trained until the harness and a baseline exist. Add lenses only where the eval shows a gap.
- **Never train on eval data.** Dedupe training data against all eval tasks (exact + near-duplicate).
- **Generated code is untrusted.** Run only in the sandbox (subprocess, timeout, temp dir).
- **Reproducible.** YAML configs, fixed seeds, every run writes config + results to `results/`.
- **Be honest.** If something didn't help, record it. Update `results/SCOREBOARD.md` after every scored run.
- **Ask before:** system-wide installs, driver/CUDA changes, downloads > ~2 GB, anything that costs money.
- Weights, GGUFs, adapters, personal code data, and `.local/` never go in git.
- Work happens in WSL2 (`~/pocket-lens`), not on `/mnt/c`.
- After each phase write `results/PHASE_N.md` (what, numbers, decisions, next step).

## Where things live
`tasks/` task specs and index · `docs/DECISIONS.md` decisions and why · `docs/PLAN.md` phases ·
`evals/` harness · `lenses/` adapters · `router/` · `serve/` · `configs/` · `results/` committed run logs and scoreboard ·
`src/pocket_lens/` importable package (underscore only for imports; everything else is `pocket-lens`).

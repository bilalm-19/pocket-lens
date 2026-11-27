# pocket-lens

A small, fast, local multi-purpose coding assistant on a laptop (RTX 5060, **8 GB VRAM hard ceiling**).
One **small** base model (provisionally Qwen3.5-4B, non-thinking) stays on the GPU; task-specific LoRA adapters ("lenses") sit on top; a
lightweight router (embedding + logistic regression, not an LLM) picks the lens per request. Served via llama.cpp
behind an OpenAI-compatible API.

**Lenses (domains that genuinely differ):** `data-science` (Python: pandas, numpy, sklearn, matplotlib) · `sql` (SQLite) ·
`shell` (bash). Web (TS/JS) is deferred; the design can add it later.

**Goal:** prove the multiple adapters are worth it. Compare three systems on the same frozen eval:
1. **base**: untuned model
2. **mixed**: ONE adapter trained on all domains' data together (same total data and compute); the control to beat
3. **routed**: per-domain adapters chosen by the router

Report quality (pass@1 per domain) AND end-to-end latency. If routed doesn't beat mixed by more than the noise,
say so and keep the simpler system. Every claim needs a number from `results/`. Background: `docs/PLAN.md`.

**Latency = what the user feels:** wall-clock from request in to final token out, INCLUDING the router
(embedding + classify + adapter selection). Also record router ms, TTFT, tok/s, VRAM. Median and p95.

## Start of every session
0. If `docs/HANDOFF.md` exists, read it first (current state, open decision, practical notes).
1. Read `tasks/INDEX.md`, then open the task marked `in-progress` and work from that file.
2. Read the settled decisions: `grep '\[DECISION\]' .local/LOG.md` (private, gitignored log).
3. Append to `.local/LOG.md` when you finish a chunk of work; tag any decision `[DECISION]`.

## Rules
- **Eval first.** Nothing is trained until the harness and a baseline exist.
- **Fair comparisons:** same tasks, prompts, sampling, seed, quantization, and data budget across the three systems.
- **Frozen eval:** built once, versioned + hashed; results record the version. Reference solutions never go in training data.
- **Fixed training recipe:** one config (hyperparams, seed, LoRA rank, budget) for mixed and every lens; only the data differs.
- **Never train on eval data.** Dedupe training data against all eval tasks (exact + near-duplicate).
- **Generated code is untrusted.** Run only in the sandbox (subprocess, timeout, temp dir).
- **Reproducible.** YAML configs, fixed seeds, every run writes config + results to `results/`.
- **Be honest.** If something didn't help, record it. Update `results/SCOREBOARD.md` after every scored run.
- **Ask before:** system-wide installs, driver/CUDA changes, downloads > ~2 GB, anything that costs money.
- Weights, GGUFs, adapters, personal code data, and `.local/` never go in git.
- Work happens in WSL2 (`~/pocket-lens`), not on `/mnt/c`.
- After each phase write `results/PHASE_N.md` (what, numbers, decisions, next step).
- **Keep `docs/PROJECT_STORY.html` current** (the owner's plain-language page). After every scored run, change in method, or new finding, update it: add the step, update the evolution diagram, results tables and concerns, and the next step. Plain words, short, numbers from `results/`, concerns stated honestly. Then copy it to `C:\Users\bilal\Documents\Academia\pocket-lens\PROJECT_STORY.html` and commit.
- Names: `docs/NAMING.md` ("Mixed" = one adapter for all domains; the suffix says where its training answers came from). Use those names in docs.

## Where things live
`tasks/` task specs and index · `docs/PROJECT_STORY.html` plain-language story, results, concerns · `.local/LOG.md` private log + `[DECISION]` entries · `docs/PLAN.md` phases · `docs/AGENTS.md` when/how to use agents (default: don't; ask first) ·
`evals/` harness · `lenses/<name>/` adapters (`mixed/` is the control) · `router/` · `serve/` · `configs/` ·
`results/` committed run logs and scoreboard · `src/pocket_lens/` importable package (underscore only for imports).

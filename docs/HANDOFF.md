# Handoff (written 2026-11-27, end of a long session)

Read this first in a new session, then `CLAUDE.md`, `tasks/INDEX.md`, and `grep '\[DECISION\]' .local/LOG.md`.
The owner's plain-language page is `docs/PROJECT_STORY.html` (keep it updated; copy to `C:\Users\bilal\Documents\Academia\pocket-lens\PROJECT_STORY.html`).

## Where we are
One small local model (Qwen3.5-4B, Q4_K_M, non-thinking) plus LoRA adapters. The question: do separate adapters beat one adapter
trained on everything? Quality AND speed matter. So far: **no evidence separate adapters help** (data-science/SQL/shell), and tuning
itself barely beats the untuned model. The owner now wants a setting where separate adapters genuinely help.

## Done (numbers in `results/PHASE_*.md`)
- Env, frozen eval v1 (130 tasks: dev 49 / test 81, hash in `evals/VERSION`), all 130 prompts reviewed fair, baseline: untuned test 42/81 (52%), dev 25/49.
- Adapter on ChatGPT's answers (raw): test 26/81 (worse). Cause: style copying + unfair training prompts, not the GGUF conversion.
- Fixes: independent answer checks; prompt-sufficiency review (99 of 306 training prompts repaired, 6 dropped); own-passing-answers training.
- Best adapter ("Mixed, own passing answers, repaired prompts", 166 examples): dev 27/49 vs untuned 25; held-out 45/76 vs 41. Not significant.
- Hinted sampling: no gain (dev 25/49), not adopted. RL (GRPO): too slow on this GPU.
- Three per-domain lenses (same 166 examples split): oracle-routed dev 23/49, held-out 44/76. No benefit over combined.
- **The sealed test split has NOT been run on any adapter except the first.** Reserve it for the final frozen method (one run each).

## Decisions in force
- Frozen training recipe `configs/train/recipe.yaml` (QLoRA r=16, lr 2e-4, 3 epochs, eff. batch 8, seed 0); same for mixed and lenses.
- Frozen method for the current code/SQL/shell setup: the base's own passing answers on repaired prompts, no hints (`data/splits_rft/v2.train.jsonl`).
- Training prompts must state what output is wanted (eval prompts do). Eval v1 and baselines are unchanged.
- Names: `docs/NAMING.md`. Model policy: Sonnet default, Opus for interpretation; ask before installs / downloads > 2 GB / spend; agents allowed for checks and research (the owner has approved them).
- Prompt-only arm is mandatory when testing a skill (an adapter must beat a good prompt). Retrieval (RAG) is a fair competitor.

## Open decision (the next thing to do)
The owner wants "something that actually benefits from separate adapters". Dropped: per-database adapters; dialects/versions/conventions
(too weak); code-only splits. Researched: `docs/RESEARCH_ADAPTERS.md` (when multiple adapters help) and `docs/RESEARCH_DATASETS.md`
(open datasets: coding is rich, e.g. OpenCodeInstruct CC BY 4.0 with unit tests; note-taking data is thin; avoid NC datasets).
Ideas on the table:
1. **Notes/writing vs coding** with more public data (500/2,000/5,000 per area). My guess: quality ties (~60%).
2. **Contexts study (my latest proposal, awaiting the owner's choice):** several invented contexts ("work", "personal", "client A") with
   conflicting facts/conventions, each with notes + coding. Compare one combined adapter vs separate adapters, plus prompt-only and
   retrieval baselines. Measure accuracy, **cross-context leakage**, cost of adding/removing a context (no regression), speed per request.
   Benefits that hold by construction: isolation, instant forgetting, add/update without touching others, tiny storage. Caveat: retrieval
   also isolates, so include a retrieval arm. Accuracy edge only expected with scale (thousands of examples per adapter, many adapters; hours of training).
3. The owner also asked what a good note looks like for them (template/system) to target strict formats where prompting struggles. Unanswered.
Nothing has been built for any of these yet. Task 007 (router, switching cost, session memory, single final test run) is specified in
`tasks/007-router-and-routed-eval.md` and is still needed for any path.

## Update (later same day): plumbing built, studies not started
Owner chose to build the router, gateway and UI first, pluggable, then run studies later. Done (see `docs/SERVING.md`, `results/PHASE_7_plumbing.md`):
`src/pocket_lens/serving/` (config, routing, llama, gateway, `ui/index.html`), `configs/serve/{adapters,router}.yaml`, CLI `serve` / `route` / `router-eval`,
`tests/test_serving.py` (11 pass). Router (TF-IDF + logreg) 114/120 on eval prompts read-only, ~2 ms; per-request lora switching verified live;
switch cost ~+0.13 s at 2.6K tokens (rough). Adapters/routes change via the two yaml files. The gateway may still be running in WSL (ports 8080/8099;
started with `.local/start_serve.sh`, which kills nothing); stop it before training (GPU is shared).
Still open: contexts/scaling study spec (planned as a new task, 2-context pilot first, capacity-matched combined control, programmatic scoring);
task 007 remainder (session-memory modes, routed eval on the sealed test split with the final method only); 008 shortcut + Continue. Not committed to git yet.

## Honest caveats to carry
- Dev (49) and held-out sets are small; dev is worn from reuse. Every tuned adapter is below untuned on dev shell tasks (7, 5, 5 vs 9).
- Reviews were done by AI reviewers; I spot-checked ~a dozen changes.
- Do not present dev gains as proven.

## Practical notes
- Work lives in WSL: `~/pocket-lens` (UNC `\\wsl.localhost\ubuntu\home\bilal\pocket-lens`). Tools: Read/Edit/Write work via the UNC path; Windows git/python do NOT.
  Run WSL commands from PowerShell as `wsl -d Ubuntu -- bash /home/bilal/pocket-lens/.local/<script>.sh` (inline quoting breaks; write script files under `.local/`).
  Git Bash rewrites `/home/...` paths, so use PowerShell for that. If the app reports the working directory can't be resolved (EINVAL), retry once, then ask the owner to restart WSL.
- Servers: `~/llama.cpp/build/bin/llama-server -m ~/models/qwen3.5-4b-Q4_K_M.gguf [--lora X.gguf] -ngl 99 -c 8192 --parallel 4 --port 8099 --jinja` with `PATH=/usr/local/cuda-12.8/bin:$PATH`; run long jobs with `setsid nohup ... &` and a wait script.
- GPU is 8 GB and shared with Windows; do not run training and serving at once.
- Key scripts in `scripts/`: `train_lora.py`, `sample_attempts.py`, `build_train_tests.py`, `apply_repairs.py`, `build_rft_set.py`, `build_lens_sets.py`, `prep_*sufficiency.py`. `data/` is untracked (regenerate from scripts); results and decisions are in git.
- The owner wants concise, plain language, honest results, and short answers. Update `docs/PROJECT_STORY.html` after every finding.

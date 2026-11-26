# Decisions

Short entries, newest last. Format: date, decision, why, what would change our mind.

## 2026-11-26: Name
`pocket-lens` (CLI, repo, distribution); `pocket_lens` only as the Python import name. "-ai" suffix adds nothing.

## 2026-11-26: Develop in WSL2 Ubuntu
Unsloth/bitsandbytes and the process sandbox work better on Linux; GPU passthrough costs nothing.
Repo lives at `~/pocket-lens` in WSL, not on `/mnt/c`. Revisit only if serving natively on Windows proves clearly better.

## 2026-11-26: Architecture
One base model + unmerged LoRA lenses in llama.cpp + non-LLM router.

## 2026-11-26: Scope: multi-purpose, small models
Lenses: data-science (Python), sql, shell, web (TS/JS): chosen because they differ in language and output style,
so separate adapters have a real chance to beat one. Focus on small bases (~1.5-4B); 7-9B out of scope.
Supersedes the earlier "start with one general lens, add specialists only if gaps" framing.

## 2026-11-26: Success test
Compare base vs mixed (one adapter, same total data) vs routed (per-domain). Routed must beat mixed by more than the
noise to justify the complexity. Latency is measured end to end including the router.

## 2026-11-26: Base model (provisional): Qwen3.5-4B
Apache 2.0, released 2026-03-02, official LiveCodeBench v6 = 55.8 (2B and 9B siblings exist). Fits easily at Q4 on 8 GB,
QLoRA-trainable locally. Run in non-thinking mode (thinking inflates latency and breaks fair timing); record the setting.
**Tooling gate before committing:** it must (a) QLoRA-train in Unsloth on this GPU and (b) load the resulting adapter in
llama.cpp (`--lora`) and produce sane output. Qwen3.5 is new, so this is not assumed. If it fails, fall back to a
mature small model (e.g. Qwen3-4B-Instruct-2507 or Qwen2.5-Coder-1.5B; check each license before use).
Our own baseline (task 003) can still overturn this. Start with this ONE model only; no multi-model bake-off or
thinking-mode grid for now (user decision).

## 2026-11-26: Drop web lens for now
Three lenses: data-science (Python: pandas, numpy, sklearn, matplotlib), sql (SQLite), shell (bash). Web (TS/JS) needs
Node/TS tooling and is the hardest to sandbox; can be added later. Eval ~130 tasks (3 x 40 + ~10 regression).

## 2026-11-26: Who writes what
Eval written by Claude (validated in the sandbox); training data from public datasets + ChatGPT, so authors differ.
Personas + scenario grid (`configs/personas.yaml`) used for variety in both. Eval is built once and frozen.

## Open
Router fallback on low confidence: base (no adapter) vs mixed adapter. Currently base.

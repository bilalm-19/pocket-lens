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

## Open
Router fallback on low confidence: base (no adapter) vs mixed adapter. Currently base.

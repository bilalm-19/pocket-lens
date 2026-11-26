# Decisions

Short entries, newest last. Format: date, decision, why, what would change our mind.

## 2026-11-26: Name
`pocket-lens` (CLI, repo, distribution); `pocket_lens` only as the Python import name. "-ai" suffix adds nothing.

## 2026-11-26: Develop in WSL2 Ubuntu
Unsloth/bitsandbytes and the process sandbox work better on Linux; GPU passthrough costs nothing.
Repo lives at `~/pocket-lens` in WSL, not on `/mnt/c`. Revisit only if serving natively on Windows proves clearly better.

## 2026-11-26: Architecture
One base model + unmerged LoRA lenses in llama.cpp + non-LLM router. Start with one general lens; add specialists only where the eval shows gaps.

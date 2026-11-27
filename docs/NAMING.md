# Names for the adapters and runs

Every adapter here is named by two things: its **structure** (how many adapters) and **where its training answers
came from**. All use the same recipe (`configs/train/recipe.yaml`) unless stated.

| Clear name | Old id (still used in files, configs and run folders) | Structure | Training answers | Examples |
|---|---|---|---|---|
| **Base (untuned)** | `base-q4km` | none | none | none |
| **Mixed, ChatGPT answers (raw)** | `mixed-v1` | one adapter, all domains | ChatGPT's answers, before the correctness check | 363 |
| **Mixed, ChatGPT answers (cleaned)** | `mixed-v2` | one adapter, all domains | ChatGPT's answers, after the independent solver removed wrong ones | 324 |
| **Mixed, own passing answers (mini)** | `mini-rft` | one adapter, all domains | the base model's own attempts that passed tests | 67 |
| **Mixed, own passing answers (full)** | `mixed-ownpass` | one adapter, all domains | same, from more prompts | see `results/PHASE_5.md` |
| **Lenses (per domain)** | `lens-*` (task 006) | three adapters, one per domain | decided by the winning method | task 006 |

"Mixed" always means ONE adapter trained on all three domains together. "Lenses" means separate per-domain adapters.
Old ids are kept in file and folder names so existing results and scripts keep working.

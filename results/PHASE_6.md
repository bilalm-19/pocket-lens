# Phase 6: per-domain lenses (first look, oracle routing, practice sets only)

Date: 2026-11-27. The final test split was NOT used. No router exists yet (task 007), so this is a preview: each domain's
tasks are sent to that domain's own lens ("perfect routing"). Real routing can only do worse (router mistakes, switching delay).

## Setup (frozen method, `tasks/006-lenses.md`)
- Data: the base model's own passing answers to the repaired training prompts, no hints (166 examples: 21 data-science, 81 sql,
  64 shell). Mixed adapter ("Mixed, own passing answers, repaired prompts") trained on all 166 together; the three lenses on the
  same examples split by domain. Recipe unchanged (`configs/train/recipe.yaml`). Same total examples x epochs.
- Training: data-science lens 9 steps (77 s, train loss 0.26), sql 33 steps (124 s, 0.04), shell 24 steps (143 s, 0.12).
  Adapter files are 42 MB each (GGUF f16).

## Results
Dev (49 tasks), each domain scored with its own lens; general-python (regression) tasks scored under the data-science lens.
| System | overall | data-science (15) | general (4) | shell (15) | sql (15) |
|---|---|---|---|---|---|
| Untuned | 25 | 4 | 1 | 9 | 11 |
| Mixed (own passing answers, repaired prompts) | 27 | 8 | 2 | 7 | 10 |
| Three lenses (oracle routing) | 23 | 8 | 1 | 5 | 9 |

Held-out practice prompts (76; never trained on), each domain with its own lens:
| System | data-science (18) | sql (29) | shell (29) | total (76) |
|---|---|---|---|---|
| Untuned | 1 | 24 | 16 | 41 |
| Mixed | 6 | 24 | 15 | 45 |
| Three lenses | 3 | 23 | 18 | 44 |

## Reading
- Separate adapters did not beat the single mixed adapter, even with perfect routing: dev 23 vs 27, held-out 44 vs 45.
  Every difference is within noise on these sets, so this is "no evidence they help", not "they are worse".
- Data-science lens: only 21 examples, about 9 steps; it matches the mixed adapter on dev (8) but is below it on held-out (3 vs 6).
- Shell is mixed: the lens is the best on held-out (18, vs 16 untuned and 15 mixed) but low on dev (5 vs 9 untuned).
  Every tuned adapter so far scores below untuned on dev shell (mixed 7, hinted 5, lens 5, untuned 9) while held-out shell is
  about level. The dev shell tasks are written in a different style from the training prompts; this is a possible
  distribution-shift problem worth watching, and with 15 tasks it may also be noise.
- General-python (regression) tasks under the data-science lens: 1 of 4, same as untuned. No evidence either way for routing
  them to that lens; the open question (fallback for "unsure" requests) stays open.

## Caveats
- Oracle routing is an upper bound for the routed system; a real router adds mistakes and a switching delay.
- Dev (15 per domain) and held-out (18 to 29) are tiny. Dev has been used many times for choices.
- Not yet run: the router, the latency cost of switching adapters, and the single final run on the frozen test split.

## Next
Task 007: router (embedding + classifier), measure its accuracy and speed, measure the cost of switching adapters, then run
base, mixed and routed once each on the frozen test split with identical settings.

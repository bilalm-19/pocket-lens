# 006: Per-domain lenses (data-science, sql, shell)

**Status:** done (first look recorded in `results/PHASE_6.md`; oracle-routed dev 23/49 vs mixed 27/49, no evidence lenses help)
**Phase:** 6

## Goal
Train one adapter per domain with EXACTLY the frozen method and recipe the mixed adapter used, on exactly the same examples
(split by domain), so the routed system can be compared with the mixed adapter on equal data and compute.

## Frozen method (decided 2026-11-27, see `.local/LOG.md` and `results/PHASE_5.md`)
- Data: the base model's own passing answers to the repaired training prompts, no hints: `data/splits_rft/v2.train.jsonl`
  (166 examples: 21 data-science, 81 sql, 64 shell). Hints were tried and not adopted.
- Recipe: `configs/train/recipe.yaml` unchanged (QLoRA r=16, lr 2e-4, 3 epochs, effective batch 8, seed 0).
- Mixed adapter = "Mixed, own passing answers (repaired prompts)" (`mixed-ownpass-v2`): trained on all 166 together.
- Lenses = the same 166 examples split by domain; three runs. Total examples x epochs is identical.

## Steps
- [x] Split the frozen set by domain (`scripts/build_lens_sets.py`), configs `configs/train/lens-<domain>.yaml`
- [ ] Train the three lenses, convert to GGUF, save run records under `lenses/<domain>/run.json`
- [ ] First look with oracle routing (each domain's tasks go to its own lens): dev and held-out per domain, vs the mixed
      adapter and the untuned base. This is a preview, not the routed result (no router yet, task 007)
- [ ] Decide how the general-python (regression) tasks are handled (data-science lens or base)

## Caveats to carry
- The data-science lens trains on only 21 examples (about 8 steps). Expect little effect.
- Small sets: dev 15 tasks per domain, held-out 18 to 29 prompts. Only large differences are meaningful.
- The final test split is NOT used here; it is reserved for the final run of base, mixed and routed (task 007).

## Done when
- [ ] Three lenses trained and scored in the preview; results written to `results/PHASE_6.md`

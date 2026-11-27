# 007: Router, routed-system eval, and shared session memory

**Status:** todo
**Phase:** 7

## Goal
A non-LLM router that picks the lens per request; the routed system evaluated against base and mixed on the frozen test
split (quality + end-to-end latency); and a measured answer to "what should happen to the context when the adapter
changes mid-conversation?".

## Context
- Routed system = router + per-domain lenses from task 006. It must beat the mixed adapter (task 005) by more than the
  noise to justify itself; if not, say so (see `results/PHASE_5.md`, `PHASE_6.md`).
- Switching adapters invalidates the KV cache: the model's stored state for the history was computed with the old
  adapter's weights and cannot be reused. The history itself is always passed again as text.
- Open decision in `.local/LOG.md`: router fallback on low confidence (base vs mixed adapter).
- Likely finding to watch for: with three code-only domains that barely conflict, routed may tie mixed on quality;
  latency and switching cost then decide. Report whichever is true.

## Steps
### A. Router
- [ ] Embedding + small classifier (domain: data-science / sql / shell / unsure); trained on the training-data prompts
      only (never the eval); report accuracy and confusion on held-out prompts and on the eval prompts (read-only)
- [ ] Measure router latency (ms); it is part of end-to-end latency
- [ ] Decide the low-confidence fallback from data (base vs mixed adapter); log as `[DECISION]`

### B. Routed eval
- [ ] Serve base + the three lenses (`--lora ... --lora-init-without-apply`, per-request `lora` scales)
- [ ] Run the frozen `test` split with the identical settings as base and mixed; add the `routed` row to
      `results/SCOREBOARD.md`; per-domain table with Wilson CIs; routed vs mixed vs base, incl. router-error cost
- [ ] Latency: request in -> last token out including the router; median and p95; TTFT; tok/s; VRAM

### C. Switching cost and session memory (new)
Keep the session state in the router service, outside the model: one append-only MAIN LOG of every turn from every
adapter, plus a per-adapter working context. Add a toggle, `share_memory`, with three modes so they can be compared
and later exposed in the UI:
1. `full`: on a switch, the new adapter gets the whole main log re-read (baseline behaviour; correct, costs re-read time)
2. `summary`: it gets the system prompt + a condensed summary of the main log + the last N turns verbatim. Summary keeps
   code, schemas, column and variable names verbatim and condenses only prose. Compare a rule-based summariser against
   one made by the base model.
3. `isolated`: each adapter sees only its own turns (control: shows what sharing buys)
- [ ] Measure the re-read ("cold switch") cost vs history length (e.g. 500 / 1000 / 2000 / 3500 tokens); warm = same adapter
- [ ] Try one KV cache per adapter (llama-server slots) so switching back only processes the new tokens; verify it works
      with per-request adapters in this llama.cpp build before relying on it
- [ ] Small multi-turn eval (new, kept separate from the frozen single-turn eval): 15-20 scripted conversations that switch
      domain mid-way (e.g. a SQL step, then a pandas step that uses its result), graded by executing the final answer.
      Compare `full` vs `summary` vs `isolated`, and routed vs mixed. Note: this is a NEW eval with its own version/hash;
      do not mix its numbers with eval v1
- [ ] Expose context numbers for the UI (task 008): tokens in the main log, per adapter, and the limit (from `usage` in
      responses, llama-server slot state, and the `/tokenize` endpoint)
- [ ] Decide the default (`full` vs `summary`) from the numbers; summaries are only worth building if the re-read cost
      is significant for realistic chat lengths. If it is small, say so and keep `full`.

## Done when (checkable)
- [ ] Routed row in `results/SCOREBOARD.md` with the same settings as base/mixed; routed vs mixed stated honestly
- [ ] Router accuracy + latency recorded; low-confidence fallback decided
- [ ] Switching-cost table (cold vs warm vs history length) and the `full`/`summary`/`isolated` comparison recorded
- [ ] `results/PHASE_7.md` written

## Needs user approval
- Spawning agents (e.g. for writing the multi-turn conversations): ask first, see `docs/AGENTS.md`.

## Output
`src/pocket_lens/router/` (or the `router/` dir), session-memory module, configs, `results/PHASE_7.md`.

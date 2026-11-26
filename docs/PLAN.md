# Plan (from the original handoff)

## Hardware facts that shape decisions
- RTX 5060 Laptop, 8 GB VRAM = hard ceiling. A model must fit fully in VRAM, otherwise speed drops to single-digit tok/s.
- ~7-9B at Q4_K_M fits (~30-40 tok/s). 14B does not fit. KV cache also uses VRAM: keep context modest.
- Training: QLoRA on ~3-4B is comfortable; 7-9B is tight (Unsloth) or needs a rented cloud GPU (ask first).

## Architecture
```
request -> router (embedding model + small classifier) -> lens name
        -> llama.cpp server: base model + selected LoRA adapter -> answer
```
- One base model loaded once; the adapter must match the base. Lenses are LoRA adapters (tens of MB), all loaded at
  startup (`llama-server --lora ...`), selected per request. Do not merge (merging makes switching slow).
- Router is not an LLM: embedding + logistic regression on labeled requests. Low confidence -> general lens.
- Route once per conversation/task: switching adapters invalidates the KV cache.
- Expose an OpenAI-compatible API (for Continue in VS Code).

## Principles
1. Eval first. 2. Complexity only where eval shows a gap (start with ONE general lens).
3. Never train on eval data (dedupe exact + near-duplicate). 4. Generated code is untrusted: sandbox.
5. Reproducible: YAML configs, fixed seeds, runs log config + results to `results/`.

## Phases
0. Setup: detect env, install tooling, smoke test a GGUF and report tok/s.
1. Candidate bases: shortlist 2-3 across ~3-4B and ~7-9B tiers; verify they are current; prefer Apache 2.0 / MIT.
2. Eval harness (most important): ~100 executable DS tasks; categories pandas, plotting, sklearn, sql, general + non-DS
   regression tasks; pass@1 per category + failure tags (wrong API, deprecated API, logic, format, crash, timeout);
   DS-1000 optional, test only; works against any OpenAI-compatible endpoint.
3. Baseline: run each candidate, per-category table + failure breakdown, choose base.
4. Training data: own past code, open DS datasets, generated examples kept only if executed and passing.
   If Claude-generated: user checks Anthropic usage terms first (flag, don't decide). Dedupe vs eval.
5. One general DS lens via Unsloth QLoRA. Re-run eval + regression tasks. If it captures most of the gain, go to serving.
6. Specialist lenses + router only if phase 5 shows gaps. Measure router accuracy separately; evaluate the routed system end to end.
7. Serving: llama-server with all lenses, router service in front, OpenAI-compatible API, Continue hookup, measure tok/s and TTFT.
8. Optional: weight-space programming (MIT CSAIL, 2026) for one stubborn, well-defined failure. Removes faults; adds no skills.

## Expectations
A small local model clearly better at the user's own DS work, fast on this laptop; not a frontier model on hard
multi-step reasoning. Most effort goes into evals and data, not training code.

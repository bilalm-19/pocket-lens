# Plan

## Hardware facts that shape decisions
- RTX 5060 Laptop, 8 GB VRAM = hard ceiling (~7 GB free with Windows apps open). A model must fit fully in VRAM,
  otherwise speed drops to single-digit tok/s. KV cache also uses VRAM: keep context modest.
- We target the **small end (~1.5-4B)**: very fast, QLoRA training is comfortable locally, and several adapters
  plus the router fit easily. 7-9B is out of scope (optionally one as an untuned reference point, nothing more).

## Architecture
```
request -> router (embedding + classifier) -> lens name
        -> llama.cpp server: base model + selected LoRA adapter -> answer
```
- One base model loaded once; adapters must match the base. Lenses are LoRA adapters (tens of MB), all loaded at
  startup (`llama-server --lora ...`) and selected per request. Do not merge (merging makes switching slow).
- Lenses: `data-science`, `sql`, `shell` (web deferred). Plus `mixed` (one adapter on all data), which is the control, not a lens.
- Router is not an LLM. Low confidence -> fallback (base, no adapter; open decision, see `[DECISION]`/Open in `.local/LOG.md`).
- Route once per conversation/task: switching adapters invalidates the KV cache.
- OpenAI-compatible API in front, so Continue (VS Code) can use it.

## Why multiple adapters need to prove themselves
A single mixed LoRA often matches several specialists unless tasks conflict. Domains here differ in language,
libraries and output style, which is where specialists should win. The eval tests that claim directly:
**base vs mixed vs routed**, same data budget for mixed and for the sum of lenses.

## Principles
1. Eval first. 2. Same settings across systems. 3. Never train on eval data. 4. Sandbox generated code.
5. Reproducible: YAML configs, fixed seeds, runs logged to `results/`. 6. Report negative results.

## Phases
0. Setup: env, tooling, smoke test a small GGUF, report tok/s.
1. Candidate bases: 2-3 small models (~1.5-4B), including a coder model; verify current; prefer Apache 2.0 / MIT.
2. Eval harness: executable tests across `data-science`, `sql`, `shell` + a few regression tasks (~130 total); dev/test split;
   pass@1 with confidence intervals; failure tags; works against any OpenAI-compatible endpoint; measures latency.
3. Baseline: each candidate through the harness; choose the base.
4. Training data: per-domain sets from own code, open datasets, executed-and-passing generated examples; build the
   mixed set from the same pool. Dedupe vs eval.
5. Mixed adapter (control): train, evaluate, compare vs base.
6. Per-domain lenses: train one per domain, evaluate each vs base and vs mixed.
7. Router: train, measure accuracy and latency separately (misroutes are silent failures); evaluate routed system end to end.
8. Serving: llama-server + router API, a single-prompt web UI (type a prompt; routing happens in the backend; shows chosen
   adapter and latency breakdown; can switch base/mixed/routed), Continue hookup, real-world latency.
9. Optional: weight-space editing for one stubborn, well-defined failure.

## Latency measurement
Client-side wall clock, request sent -> last token received, through the full stack. Break out router time
(embedding + classify + adapter select), TTFT, generation tok/s. Median and p95 over a fixed request set; report cold
(first request / adapter switch) and warm separately. Baseline and mixed have no router, so their router time is 0.

## Expectations
A small local model clearly better at the user's coding work, fast on this laptop; not a frontier model.
Most effort goes into evals and data, not training code.

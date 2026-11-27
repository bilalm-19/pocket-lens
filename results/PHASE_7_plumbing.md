# Phase 7 (part 1): router, gateway, UI plumbing

Built the pluggable serving layer (`docs/SERVING.md`). No scored eval run here; the routed eval on the sealed test split is still to do.

## Router (TF-IDF word+char n-grams -> logistic regression; trained only on `data/splits/<domain>.train.jsonl` prompts, 108 each)
- Held-out training-split prompts (val, n=36): see `.local/router_eval.md` (every confusion matrix is clean; small set).
- **Eval prompts, read-only (n=120, 3 domains): 114/120 correct (95.0%).** Errors: sql -> data-science 4, shell -> data-science 1, shell -> sql 1.
- Confidence trade-off on eval prompts: min_confidence 0.5 covers 87.5% of prompts at 99.0% accuracy; 0.6 covers 75.8% at 100%.
  The fallback choice (base vs mixed) is still an open decision; the threshold should be chosen on dev, not on these numbers.
- Router latency: about 1.5-2.5 ms per request (median ~1.6 ms, p95 ~2.2 ms).

## Per-request adapter switching in this llama.cpp build
- Works: `--lora a,b,c --lora-init-without-apply` plus per-request `lora: [{id, scale}]` through the gateway. Greedy outputs differ between base, a lens and
  mixed for the same prompt (SQL and data-science prompts); `auto` produced the same text as the explicitly chosen lens in all 3 checks.
- Switch cost (single slot, 2,645-token prompt, 1 output token, 8 requests each, one run): same adapter 0.27 s (prompt cached), alternating two adapters
  0.41 s median, so about +0.13 s to re-read 2.6K tokens on a switch (first switch 1.06 s). Rough: one prompt, one run; the proper
  cold/warm-vs-length table and per-adapter slots are still task 007 C.

## UI
Chat with an adapter picker (Auto/Base/each adapter), live "router would pick" preview, streamed answers, copyable code blocks, per-message badge
(adapter, confidence, router ms, first-token ms, total, tok/s), adapter and route panels, recent-request medians, reload button. Checked in the browser pane.

## Tests
`tests/test_serving.py`: 11 pass (config validation, routing backends, gateway against a fake llama-server: auto/manual/base, unknown or disabled
adapter -> 400, streaming and logging, hot reload and refusal of a broken config, UI served). Not covered: real GPU behaviour beyond the manual checks above.

## Next
Task 007 remainder (routed eval on the final frozen method only, session-memory modes, multi-turn eval) and 008 (desktop shortcut, Continue integration).

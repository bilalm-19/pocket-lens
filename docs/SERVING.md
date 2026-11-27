# Serving, router and UI (pluggable)

Run: `pocket-lens serve` (from `~/pocket-lens`, venv active), then open http://localhost:8080/.
Start in the background without killing anything: `.local/start_serve.sh`. Attach to a llama-server you already run: `--attach`.

```
browser / eval runner / Continue  ->  gateway :8080  ->  llama-server :8099 (base + all adapters loaded, none applied)
                                      router picks adapter; per-request `lora` scales switch it (chosen 1.0, others 0.0)
```
OpenAI-compatible: `POST /v1/chat/completions`. Choose the adapter with header `X-Adapter` or body `{"pocket_lens": {"adapter": "..."}}`
(`auto` = router, `base` = none, or an adapter name). Response headers: `X-Adapter`, `X-Route`, `X-Router-Confidence`,
`X-Router-Ms`, `X-Fell-Back`. Latency is measured from request arrival, so it includes the router. Every request is logged to
`.local/serve_requests.jsonl` (adapter, router ms, TTFT, total, tokens, tok/s). The history is sent by the client each turn (this is
the `full` memory mode of task 007).

## Change the adapters: `configs/serve/adapters.yaml`
- Add: append `{name, gguf, description}` (GGUF made with `convert_lora_to_gguf.py`). Remove or pause: delete it or set `enabled: false`.
- Swap a version: change the `gguf` path. Names: lowercase letters/digits/`-`/`_`; `auto` and `base` are reserved.
- Also here: model path, context size, parallel slots, request defaults (temperature, non-thinking), default system prompt.
- Apply: restart `pocket-lens serve`, or press "Reload config" in the UI / `POST /api/reload` (restarts llama-server only if this file changed).

## Change what the router looks for: `configs/serve/router.yaml`
- A route = `name` + `adapter` + what defines it. Backends: `tfidf-logreg` (learns from `train:` jsonl files and/or inline `examples:`) and
  `keywords` (regex `patterns:`, no training: good for explicit contexts such as "client A").
- `fallback` (base or an adapter) is used when the top confidence is below `min_confidence`; `window` = how many recent user messages are read.
- A route's adapter must be `base` or an enabled adapter; a bad config is refused at startup and on reload (the old router keeps working).
- Route names should equal the `domain` labels in your data so `router-eval` can score them.
- New method: add a class with `fit(data, routes, options)` and `scores(text) -> {route: prob}` in `serving/routing.py` and decorate it `@register("name")`
  (an embedding-based backend would go here; sentence-transformers is not installed).
- Hot reload works for router changes without restarting the model.

## Commands
- `pocket-lens route "some prompt"`: which adapter would be picked.
- `pocket-lens router-eval --val data/splits/*.val.jsonl --tasks evals/tasks`: accuracy, confusion, confidence/coverage trade-off, latency.
- Eval through the gateway: use an eval config with `endpoint: http://localhost:8080/v1` and `extra_body: {pocket_lens: {adapter: auto}}`
  (or a fixed adapter). Serve with `--parallel 4` if the runner is concurrent.

## Not built yet
Session-memory modes (`summary`, `isolated`), the routed eval run (uses the sealed test split: only for the final frozen method), the
multi-turn eval, the desktop shortcut, Continue integration.

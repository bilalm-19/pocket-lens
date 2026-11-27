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

## The UI
- Empty chat = centred prompt box; it docks to the bottom once you send. Chats are saved on the server in `.local/ui_store.json` (private, gitignored; path
  = `ui_store` in adapters.yaml), listed by day in the sidebar, with rename and delete. Saved items belong to their chat: deleting a chat
  also deletes its saved items (the inline confirm says how many).
- Star any prompt or answer: a small popup asks for a name (defaults to the first ~40 characters), a colour, a category (create new ones
  inline) and an optional note; its enlarge button turns it into a bigger dialog that also shows the full message. The "Saved" button in
  the header (with this chat's count) opens the chat's saved list: click an item to jump to and highlight the message; "This chat / All
  chats" switches scope; search, kind and category filters, edit, copy, remove, "use as new chat" for prompts, and category rename/delete.
  The UI sends the whole saved list with `PUT /api/bookmarks` (fields: chatId, msgId, role, text, name, color, category, note, ...).
- Empty state has starter prompts (SQL / shell / pandas); adapters get a stable colour derived from their name.
- Context window meter (under the box): tokens used by the chat (from the last reply's usage) plus the message being typed (`/tokenize`), against the
  per-chat limit (`/props` n_ctx = total ctx / parallel slots). Turns amber at 70% and red at 90%. More in the Details panel.
- Light/dark theme toggle; Details panel shows adapters, router settings, model status and request medians.
- API behind it: `GET /api/store`, `GET|PUT|DELETE /api/chat/<id>`, `PUT /api/bookmarks`, `POST /api/tokenize`, `/api/route`, `/api/state`, `/api/recent`.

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

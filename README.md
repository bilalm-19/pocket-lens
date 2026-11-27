# pocket-lens

A small, fast, local multi-purpose coding assistant. One small base model (Qwen3.5-4B) stays loaded; task-specific
LoRA adapters ("lenses") for data science, SQL and shell sit on top, and a non-LLM router picks the adapter per request.
The project measures honestly whether per-domain adapters beat one mixed adapter and the untuned base, on quality and on
end-to-end latency. See `docs/PLAN.md` and `results/`.

## Status
- Built: eval harness (130 frozen tasks), training pipeline, a router, and a local web UI.
- Finding so far: no evidence yet that separate adapters beat one mixed adapter, and tuning only slightly beats the untuned model (details and numbers in `results/`).
- Plain-language story with results and concerns: [`docs/PROJECT_STORY.html`](docs/PROJECT_STORY.html) (download and open in a browser).

## Try the UI
`pocket-lens serve`, then open http://localhost:8080/. The gateway starts llama-server, routes each message to an adapter (or lets you pick), shows the
context window, and saves chats and starred items per chat. Adapters and router rules are set in `configs/serve/*.yaml` ([`docs/SERVING.md`](docs/SERVING.md)).

| Empty state | Answer with adapter badge |
|---|---|
| ![Empty state](docs/screenshots/01-empty-state.jpg) | ![Chat with adapter badge](docs/screenshots/02-chat-adapter-badge.jpg) |
| **Star and name** | **Enlarged** |
| ![Star popup](docs/screenshots/03-star-popup.jpg) | ![Enlarged star popup](docs/screenshots/04-star-popup-enlarged.jpg) |
| **Saved, per chat** | **Dark theme** |
| ![Saved per chat](docs/screenshots/05-saved-per-chat.jpg) | ![Dark theme](docs/screenshots/06-dark-theme.jpg) |

## Credits and licences
- [Qwen3.5-4B](https://huggingface.co/Qwen/Qwen3.5-4B): Apache 2.0.
- [llama.cpp](https://github.com/ggml-org/llama.cpp): MIT.
- [Unsloth](https://github.com/unslothai/unsloth), Hugging Face transformers / peft / trl: used for QLoRA training.
- Training datasets: see `docs/DATA_SOURCES.md` (licence and attribution per source; updated as sources are adopted).

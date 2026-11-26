# pocket-lens

A small, fast, local multi-purpose coding assistant. One small base model (Qwen3.5-4B) stays loaded; task-specific
LoRA adapters ("lenses") for data science, SQL and shell sit on top, and a non-LLM router picks the adapter per request.
The project measures honestly whether per-domain adapters beat one mixed adapter and the untuned base, on quality and on
end-to-end latency. See `docs/PLAN.md` and `results/`.

## Credits and licences
- [Qwen3.5-4B](https://huggingface.co/Qwen/Qwen3.5-4B): Apache 2.0.
- [llama.cpp](https://github.com/ggml-org/llama.cpp): MIT.
- [Unsloth](https://github.com/unslothai/unsloth), Hugging Face transformers / peft / trl: used for QLoRA training.
- Training datasets: see `docs/DATA_SOURCES.md` (licence and attribution per source; updated as sources are adopted).

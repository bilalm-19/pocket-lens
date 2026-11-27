# pocket-lens

A small, fast, local multi-purpose coding assistant. One small base model (Qwen3.5-4B, 4-bit) stays loaded on an 8 GB laptop GPU; task-specific
LoRA adapters ("lenses") for data science, SQL and shell sit on top, and a lightweight non-LLM router picks the adapter per message.
The project measures honestly whether per-domain adapters beat one combined adapter and the untuned base, on quality and on end-to-end latency.

**Plain-language story, with every step, result and concern:** [`docs/PROJECT_STORY.html`](docs/PROJECT_STORY.html)
(GitHub shows HTML files as source: download it and open it in a browser).

## What we found so far
Numbers are on our frozen eval (130 tasks: 49 dev, 81 sealed test) and a held-out practice set; details in `results/`.

| System | Dev (49 tasks) | Held-out practice prompts (76) |
|---|---|---|
| Untuned base | 25 | 41 |
| One combined adapter (best recipe: the model's own passing answers on repaired prompts) | 27 | 45 |
| Three separate adapters, with perfect routing | 23 | 44 |

- **Tuning barely helps**, and the gain over the untuned model is not statistically significant at these sizes.
- **Separate adapters did not beat the combined one.** With perfect routing they scored the same or slightly lower.
- Training directly on a stronger model's answers was worse than not tuning at all (test 26/81 against 42/81 untuned): the adapter copied style, and some training prompts were unfair. We fixed both.
- The sealed test split has not been used for the final comparison yet; it is reserved for one run of the final frozen method.
- Caveats: small eval sets, dev is worn from reuse, and much of the data checking was done by AI reviewers.

## Why we did not see the benefit of separate adapters
The goal was to show that several specialised adapters beat one adapter trained on everything. In this setup they did not, for reasons we can name:
- **The domains do not conflict.** Python data science, SQL and shell are all code, and the base model already handles them. One adapter can hold all three without them fighting over the same weights, so splitting buys nothing.
- **Too little signal to specialise.** Even one combined adapter barely beats the untuned model, and we trained on only about 166 examples (81 SQL, 64 shell, 21 data science). A specialist cannot beat the generalist by much when tuning itself adds little.
- **Sharing helps at this size.** With little data per domain, one combined adapter learns across all of it. Each specialist sees only its own slice.
- **The eval is small.** With 49 dev tasks, differences of two or three tasks are noise.

## How separate adapters could become worthwhile
Quality gains from separate adapters should appear where behaviours **conflict**: the same request needs a different correct answer depending on the context. Examples are different note templates, test styles, naming and logging conventions per project or client.
- **Proposed study (not run yet):** 2, 4 and 8 invented contexts with strictly conflicting conventions, scored by programmatic checks, comparing separate adapters, one combined adapter (with and without a context tag), a prompt-only baseline and retrieval. It includes a combined adapter with matched capacity, so a win cannot just mean more parameters, and a stop rule: if no gap opens by 8 contexts, we say so.
- **Benefits that hold regardless of accuracy:** isolation (one context's data and habits cannot leak into another), instant forgetting (delete one small adapter), adding or updating one context without retraining or regressing the others, and tiny storage per adapter.
- **Honest limit:** retrieval and prompting also isolate contexts, so adapters must beat them on a stated metric, not by default.

## Easy to add, change and switch adapters
- **Adapters** are a list in [`configs/serve/adapters.yaml`](configs/serve/adapters.yaml): name, GGUF file, description. Add, swap or disable one by editing a line.
- **The router** is a separate file, [`configs/serve/router.yaml`](configs/serve/router.yaml): each route points to an adapter and is defined by example prompts (TF-IDF + logistic regression) or by regex patterns. New methods plug in with a decorator.
- **Hot reload:** router changes apply without restarting the model; a bad config is refused and the old one keeps working.
- **Per-request switching:** all adapters are loaded once and the gateway turns one on per request. Measured: router about 2 ms (114/120 correct on the eval prompts, read-only look); switching adapters costs about +0.13 s to re-read a 2,600-token chat (one rough run).
- **Manual or automatic:** pick an adapter by hand in the UI, or let the router choose. The endpoint is OpenAI-compatible, so editors and eval tools can use it.
- Full guide: [`docs/SERVING.md`](docs/SERVING.md).

## The UI
Run `pocket-lens serve`, then open http://localhost:8080/. Chats are saved on your machine, starred prompts and answers are kept per chat with a name, colour and category, and a meter shows how much of the context window is used.

| Empty state | Answer with the adapter badge |
|---|---|
| ![Empty state](docs/screenshots/01-empty-state.jpg) | ![Chat with adapter badge](docs/screenshots/02-chat-adapter-badge.jpg) |
| **Star and name** | **Enlarged** |
| ![Star popup](docs/screenshots/03-star-popup.jpg) | ![Enlarged star popup](docs/screenshots/04-star-popup-enlarged.jpg) |
| **Saved, per chat** | **Dark theme** |
| ![Saved per chat](docs/screenshots/05-saved-per-chat.jpg) | ![Dark theme](docs/screenshots/06-dark-theme.jpg) |

Each answer shows which adapter was used, the router's confidence, router time, first-token time and speed.

## Where to look
- [`docs/PROJECT_STORY.html`](docs/PROJECT_STORY.html): the project in plain language.
- [`docs/PLAN.md`](docs/PLAN.md) and `results/`: plan, phase write-ups and the scoreboard.
- [`docs/SERVING.md`](docs/SERVING.md): serving, router and UI guide.
- [`docs/RESEARCH_ADAPTERS.md`](docs/RESEARCH_ADAPTERS.md): research on when multiple adapters help.

## Credits and licences
- [Qwen3.5-4B](https://huggingface.co/Qwen/Qwen3.5-4B): Apache 2.0.
- [llama.cpp](https://github.com/ggml-org/llama.cpp): MIT.
- [Unsloth](https://github.com/unslothai/unsloth), Hugging Face transformers / peft / trl: used for QLoRA training.
- Training datasets: see `docs/DATA_SOURCES.md` (licence and attribution per source; updated as sources are adopted).

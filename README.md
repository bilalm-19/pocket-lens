# pocket-lens

A small, fast, local multi-purpose coding assistant. One small base model (Qwen3.5-4B, 4-bit) stays loaded on a laptop with an
**NVIDIA RTX 5060 Laptop GPU (8 GB of video memory, shared with Windows)**; task-specific LoRA adapters ("lenses") for data science, SQL and shell
sit on top, and a lightweight non-LLM router picks the adapter per message.
The project measures honestly whether per-domain adapters beat one combined adapter and the untuned base, on quality and on end-to-end latency.

**Plain-language story, with every step, result and concern:** [`docs/PROJECT_STORY.html`](docs/PROJECT_STORY.html)
(GitHub shows HTML files as source: download it and open it in a browser).

## What we tried, and what worked and didn't
![Map of every stage, coloured by result](docs/screenshots/00-project-map.png)

Each box is one step, in order. The coloured edge is the result against the untuned model: **green** ahead, **amber** level, **red** worse, grey a setup or reference step, blue dashed not started. Scores are tasks passed on the 49-task dev set unless marked "test". This is the map from [`docs/PROJECT_STORY.html`](docs/PROJECT_STORY.html), which has a section with details for every stage. Stage 13 is the router, gateway and web UI described below. The one thing not yet done is the sealed final test, run once for untuned, combined and routed.

### Terms used
- **LoRA adapter ("lens"):** a small add-on file of extra weights that changes how the base model behaves, without retraining or copying the whole model. Several can sit on one base model.
- **GGUF:** the file format that llama.cpp (the fast local server we use) reads. Training produces adapters in PyTorch's format, so we convert each adapter to GGUF so llama.cpp can apply it on top of the base model. The base model is also a GGUF file, compressed to 4-bit ("Q4_K_M") so it fits in 8 GB.
- **Router:** a tiny classifier (word statistics plus logistic regression, not an AI model) that reads your message and picks which adapter to use.
- **QLoRA:** training LoRA adapters while the base model is held in 4-bit, which is how training fits on this GPU.

## The UI
Run `pocket-lens serve`, then open http://localhost:8080/. Chats are saved on your machine, starred prompts and answers are kept per chat with a name, colour and category, and a meter shows how much of the context window is used. Each answer shows which adapter was used, the router's confidence, router time, first-token time and speed.

| Empty state | Answer with the adapter badge |
|---|---|
| ![Empty state](docs/screenshots/01-empty-state.jpg) | ![Chat with adapter badge](docs/screenshots/02-chat-adapter-badge.jpg) |
| **Star and name** | **Enlarged** |
| ![Star popup](docs/screenshots/03-star-popup.jpg) | ![Enlarged star popup](docs/screenshots/04-star-popup-enlarged.jpg) |
| **Saved, per chat** | **Dark theme** |
| ![Saved per chat](docs/screenshots/05-saved-per-chat.jpg) | ![Dark theme](docs/screenshots/06-dark-theme.jpg) |

## Easy to add, change and switch adapters
- **Adapters** are a list in [`configs/serve/adapters.yaml`](configs/serve/adapters.yaml): name, GGUF file, description. Add, swap or disable one by editing a line.
- **The router** is a separate file, [`configs/serve/router.yaml`](configs/serve/router.yaml): each route points to an adapter and is defined by example prompts (TF-IDF + logistic regression) or by regex patterns. New methods plug in with a decorator.
- **Reload without restarting:** after editing the router file, press "Reload config" in the UI (or `POST /api/reload`). The new rules apply at once without restarting the model, and a bad config is refused while the old one keeps working. It is a manual button, not automatic file watching. Changing the adapter list restarts the model server, which the same button does for you.
- **Per-request switching:** all adapters are loaded once and the gateway turns one on per request. Measured: router about 2 ms (114/120 correct on the eval prompts, read-only look); switching adapters costs about +0.13 s to re-read a 2,600-token chat (one rough run).
- **Manual or automatic:** pick an adapter by hand in the UI, or let the router choose. The endpoint is OpenAI-compatible, so editors and eval tools can use it.
- Full guide: [`docs/SERVING.md`](docs/SERVING.md).

## What we found so far

### How to read the numbers
We use three groups of prompts, and the difference matters:
- **Dev (49 tasks):** part of our frozen eval of 130 reviewed tasks (data science, SQL, shell, plus a few regression checks). We look at it while developing, to choose between methods. Because we have looked at it many times, it is "worn": a method can look good on dev partly by luck.
- **Test (81 tasks):** the rest of the frozen eval, sealed. It is meant to be used once, for the final numbers. So far only the first, worst adapter was run on it.
- **Held-out practice prompts (76):** training-style prompts (18 data science, 29 SQL, 29 shell) that we set aside and never trained on. Each has an automatic check (run the code, compare the output), the same as the eval. They are *not* part of the 130-task eval, so they give a second opinion, but we wrote and repaired them ourselves, so they are easier to over-trust than the sealed test. "76" is simply how many there are, so one prompt is worth about 1.3 percentage points.

Everything is scored by running the generated code and checking its result, not by comparing wording.

### Results

| System | Dev (49 tasks) | Held-out practice (76 prompts) |
|---|---|---|
| Untuned base model | 25 | 41 |
| One combined adapter (best recipe, below) | 27 | 45 |
| Three separate adapters, with perfect routing | 23 | 44 |

**Tuning barely helps.** The best adapter gains 2 tasks on dev and 4 prompts on held-out. At these sizes a swing of a few tasks is noise, so we do not claim a gain. And it is the *result of fixing a lot*: our first adapter made the model clearly worse.

### What we tried

| # | Approach | What the model learns from | Result |
|---|---|---|---|
| 1 | Train on a stronger model's (ChatGPT) answers, as written | Imitating the reference text | **Worse than untuned:** test 26/81 against 42/81 (dev 18 against 25) |
| 2 | Same, after removing answers an independent solver flagged as wrong | Imitating cleaned text | Still worse (dev 20 against 25) |
| 3 | Train on the base model's **own passing answers** (checked by running them), small run then larger run | Its own attempts that passed the test | Damage gone: dev 24 and 23, level with untuned |
| 4 | Same as 3, but first **repair the training prompts** that did not say enough to determine the answer (99 of 306 needed fixing) | Own passing answers, fair prompts | **Best so far: dev 27, held-out 45/76** (untuned 25 and 41) |
| 5 | "Hinted" sampling: give the model a hint so it can pass prompts it never solves, then train on its own answer | Own answers on hard prompts | No gain (dev 25), not adopted |
| 6 | Reinforcement learning on pass/fail (GRPO) | A reward when the code passes | Too slow on this GPU (about 12 minutes for one step), stopped |
| 7 | Three separate per-domain adapters from the same data as 4 | As 4, split by domain | No better than the combined one |

Not run: preference training (learning from passing against failing attempts) and a gentler imitation recipe.

### Why training on ChatGPT's answers made it worse
The eval and the training reward different things:
- **The eval rewards results.** The code runs, and any correct answer counts equally.
- **Standard fine-tuning rewards matching words.** It pushes the model to make the reference answer's exact text more likely, so it picks up *how the answer looks* as well as *why it is right*.

A 4B model trained on about 120 examples per domain copied the look without the skill. ChatGPT writes dense, expert-looking one-liners, and the adapter imitated them with invented flag combinations. For example, to replace a value in a config file and write a new file, it produced `sed -n -E -i ... > config.new.ini`, which stacks `-i` (edit in place) with a redirect that expects output on screen. The untuned model writes a longer, plainer script that works. The adapter's answers were about 40% shorter and often wrong. Shell fell the most, from 14/25 to 4/25 on test.

We ruled out the easy explanations first:
- **Not the file conversion** to llama.cpp's format: the adapter scored about the same run directly in PyTorch (16/49) and through llama.cpp (18/49), both below the untuned 25/49.
- **Not mainly wrong training answers:** every shell training answer had been run and matched, yet shell fell the most. An independent solver agreed with 120 of 134 data-science answers. Removing flagged answers gained only 2 dev tasks.
- **Some training prompts were unfair:** they did not say which columns to return, how to break ties, or what format to print, so even a correct answer could fail the check. After we repaired the 99 prompts that needed it (added the missing facts, dropped 6 contradictory ones), the untuned model itself solved far more of them (SQL 62% to 81%, shell 38% to 50%).

The fix was to train on the model's **own passing answers**: sample several attempts, run them, and keep one that passes. That rewards correctness through the choice of examples, in the model's own style. It stopped the damage, and with repaired prompts it gave the first result above the untuned model.

### Why that is still a small gain
This method can only sharpen what the model already solves some of the time. For data science it is weak: on the data-science training prompts (before repair) the model passes about 10% with one attempt and about 30% with the best of 8, and even after repair 32 of 54 are never solved in 8 attempts. So the headroom is limited.

Caveats: small eval sets, dev is worn from reuse, much of the checking was done by AI reviewers (we spot-checked about a dozen changes), and the sealed test has not yet been used for the final comparison.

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

## Where to look
- [`docs/PROJECT_STORY.html`](docs/PROJECT_STORY.html): the project in plain language.
- [`docs/PLAN.md`](docs/PLAN.md), [`docs/TRAINING_FIX_PLAN.md`](docs/TRAINING_FIX_PLAN.md) and `results/`: plan, the training-fix write-up with all numbers, phase results and the scoreboard.
- [`docs/SERVING.md`](docs/SERVING.md): serving, router and UI guide.
- [`docs/RESEARCH_ADAPTERS.md`](docs/RESEARCH_ADAPTERS.md): research on when multiple adapters help.

## Credits and licences
- [Qwen3.5-4B](https://huggingface.co/Qwen/Qwen3.5-4B): Apache 2.0.
- [llama.cpp](https://github.com/ggml-org/llama.cpp): MIT.
- [Unsloth](https://github.com/unslothai/unsloth), Hugging Face transformers / peft / trl: used for QLoRA training.
- Training datasets: see `docs/DATA_SOURCES.md` (licence and attribution per source; updated as sources are adopted).

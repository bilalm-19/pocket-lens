# When are multiple LoRA adapters better than one mixed adapter?

Research notes, compiled 2026-11-27. Evidence strength: **strong** = controlled comparison with numbers; **moderate** = real comparison but abstract-level numbers, different setting, or caveats; **weak** = anecdotal, a vendor page, or a claim without numbers. Only pages I opened are cited. Most pages were read as arXiv abstract pages, so several papers' full tables were not read. That is flagged where it matters.

## Summary

1. No source I found directly tests "one mixed adapter vs N per-task adapters with perfect routing" on small data, so our null result is not contradicted by the literature. The literature mostly says the gap is small when tasks are similar and data is small.
2. The one clean number is on a small encoder (RoBERTa, 3 GLUE tasks): per-task LoRA averaged 89.9 vs joint LoRA 88.4, i.e. about 1.5 points of negative transfer. That is the best-case size of the effect for a few tasks.
3. Separate adapters win when tasks conflict (different formats, styles, policies), when there are many tasks (a shared adapter degrades with task count), or when data per task is large enough to use the capacity.
4. Many deployments use separate adapters for operational reasons, not accuracy: independent update, per-tenant isolation or privacy, per-feature ownership, per-base-model-version retraining, shared GPU cost.
5. Versus RAG: fine-tuning wins on style, conventions and specialized API usage in several studies, but RAG tends to win on factual knowledge and scales better with large changing codebases. Combining them is often best.
6. A per-schema or per-library adapter is the most promising use for us: a 4096-token context makes it costly to put a big schema or API reference in every prompt.
7. Routing and switching costs are real: switching adapters discards KV cache, so benefits should be measured end to end, not only by accuracy.
8. For a 4B model with about 120 examples per domain, expect "knowledge" adapters to teach style and format well and new facts poorly.
9. The fair test is therefore a private-schema or niche-library task where the knowledge is NOT in the prompt for the baseline, or where it does not fit, with a RAG arm and a mixed-adapter arm.
10. Our own setting (related code tasks, tiny data, strong base model) is close to the worst case for separate adapters.

## 1. Multi-task single adapter vs per-task adapters

- **Joint LoRA loses a little to single-task LoRA on a few tasks.** Ortho-LoRA paper, "Disentangling Task Conflicts in Multi-Task LoRA via Orthogonal Gradient Projection", Jan 2026, https://arxiv.org/html/2601.09684v1. RoBERTa-base, rank 8, MNLI/QQP/SST-2: single-task LoRA 87.4 / 88.1 / 94.2 (avg 89.9); joint LoRA 85.9 / 86.5 / 92.8 (avg 88.4). Strong for that setting, but it is a tiny encoder with 3 GLUE tasks, nothing like code. Note: its abstract claims it recovers "95% of the gap", while its own table gives about 80%, so treat the paper's claims with care (https://arxiv.org/abs/2601.09684).
- **Shared adapters degrade as task count grows.** "Scalable Multi-Task Low-Rank Model Adaptation" (mtLoRA), ICLR 2026, https://arxiv.org/abs/2603.01526. Abstract: scaling multi-task LoRA to many tasks "severely degrades performance"; on DOTA, accuracy falls from 88.2% to 2.0% when going from 5 to 15 tasks. Benchmarks have 15-25 tasks (vision and NLP). Moderate: one vision-heavy extreme example, and the paper proposes a fix, so the baseline may be weakly tuned.
- **Task interference is an acknowledged problem.** MTL-LoRA, Oct 2024, https://arxiv.org/abs/2410.09437: says plain LoRA "tends to obscure the distinction between tasks". The abstract gives no numbers. Weak-to-moderate.
- **Capacity vs data size.** Thinking Machines, "LoRA Without Regret", https://thinkingmachines.ai/blog/lora/. LoRA matches full fine-tuning on small-to-medium SFT datasets if applied to all layers (especially MLPs); it only falls behind when the dataset exceeds its capacity (about 2 bits per parameter cited). Implication: with about 120 examples per domain a rank-16 adapter is nowhere near capacity, so a mixed adapter has room for all domains. This is the most direct explanation of our null result. Moderate (engineering blog with experiments).
- **LoRA vs full fine-tuning.** "LoRA Learns Less and Forgets Less", 2024, https://arxiv.org/abs/2405.09673. On code and math with about 100K pairs, LoRA underperforms full fine-tuning but forgets less. Relevant for capacity at large data; not a multi-adapter test.
- **Predibase LoRA Land (2024).** https://arxiv.org/abs/2405.00732. 310 models, 10 base models, 31 tasks; 4-bit LoRA models beat base by 34 points on average and GPT-4 by 10; 25 Mistral-7B fine-tunes hosted on one A100 via LoRAX. It argues for many specialized models, but the abstract has no mixed-adapter baseline. It shows specialization beats a general base model, not that it beats one multi-task adapter. Weak for our question.
- **Combining adapters.** LoraHub (https://arxiv.org/abs/2307.13269, 2023/COLM 2024): composition does not beat in-context learning on BBH but uses far fewer tokens per example. Lotfi et al., Mar 2026, https://arxiv.org/abs/2603.03535: "non-uniform ensembling and merging improve performance, but routing offers even greater gains" over a library of experts. Library of LoRAs/Arrow, 2024, https://arxiv.org/abs/2405.11157: aims to "match or outperform joint training"; abstract has no numbers. All moderate-to-weak without the full tables.
- **Gap:** I found no controlled study with a gap-versus-number-of-tasks curve comparing joint and per-task adapters on code, or with about 100 examples per task.

## 2. Real deployments and why they use separate adapters

- **Apple Intelligence (2024).** https://machinelearning.apple.com/research/introducing-apple-foundation-models: a rank-16 adapter for the roughly 3B on-device model needs "10s of megabytes"; adapters are loaded on the fly, cached in memory and swapped, each tuned for a feature (e.g. summarization); retrained and redeployed quickly when the base model or data changes. Reasons: memory, per-feature quality, fast updates. Apple gives no adapter-vs-mixed comparison. Weak/moderate (first-party description).
- **Apple developer adapter docs.** https://developer.apple.com/apple-intelligence/foundation-models-adapter: try prompt engineering or tool calling first; adapters are for subject-matter expertise or following style, format or policy, and lower latency through less prompting. Each adapter is tied to one base-model version (retrain per version) and is about 160 MB. This is the official "when not to bother" guidance, and it matches our concern about prompt lines.
- **LoRAX / Punica / S-LoRA (multi-tenant).** LoRAX repo https://github.com/predibase/lorax: thousands of fine-tunes on one GPU, per-request adapter loading, private adapters with tenant isolation. Punica (https://arxiv.org/abs/2310.18547, 2023): about 12x throughput at about 2 ms extra latency per token. S-LoRA (https://arxiv.org/abs/2311.03285, 2023): up to 4x throughput over naive baselines, thousands of adapters. The driver is cost, isolation and ownership of per-customer data. These are strong on serving efficiency, not on quality.
- **Private enterprise code.** Feb 2026, https://arxiv.org/abs/2602.05780: customization on two private repositories; "moderately sized customized models can be significantly better" than uncustomized ones (abstract only, no numbers). Weak/moderate.
- **Not found:** reliable public evidence of per-user personalization adapters in production with measured benefit. Do not assume it.

## 3. Fine-tuning vs retrieval for knowledge

- **RAG beats fine-tuning for facts.** Ovadia et al., Dec 2023, https://arxiv.org/abs/2312.05934: unsupervised fine-tuning gives some gain but RAG "consistently outperforms it", for old and new knowledge; many paraphrases of a fact help. Abstract has no numbers. Moderate.
- **New facts are hard to learn and can raise hallucination.** Gekhman et al., EMNLP 2024, https://arxiv.org/abs/2405.05904: new-knowledge examples are learned slowly, and once learned they increase hallucination roughly linearly; fine-tuning mostly teaches the model to use knowledge it already has. Moderate; implies that a schema adapter learns names slowly from about 120 examples.
- **For code, fine-tuning often wins on conventions and specialized APIs.** Freire et al., Mar 2026, https://arxiv.org/abs/2603.16526: small code models, few-shot vs RAG vs LoRA on Python, scikit-learn and OpenCV tasks; prompting and RAG improve domain relevance cheaply "but have limited effect on benchmark accuracy", while LoRA "consistently achieves higher accuracy" (abstract only, no figures). Moderate.
- **But RAG scales with large codebases.** Tencent study, FSE 2025, https://arxiv.org/abs/2505.15179: 160,000+ internal C++ files, six code models; with a suitable retriever (BM25 best) RAG can beat fine-tuning alone, scales better, and the two combined are better. Moderate/strong for large corpora.
- **Private schema into weights.** "Schema on the Inside", Mar 2026 (AAAI-26), https://arxiv.org/abs/2603.24023: 8B model fine-tuned on one cricket-stats schema vs a Gemini Flash 2.0 prompt with the schema in context. Input tokens 17k down to under 100; execution success 98.4% vs 95.6%; semantic accuracy 92.5% vs 89.4%. The training used about 150k query examples (from the search summary, not the abstract page), far more than our 120. Moderate: a real result for a single large schema, with a weak baseline in an industry setting.
- **Short-context angle.** The schema paper's 17k-token prompt shows the point: when knowledge cannot fit in a 4096-token window, weights or retrieval are the only options. I found no study that specifically tests small models with a 4k window. Weak.
- **New library versions.** VersiCode, 2024, https://arxiv.org/abs/2406.07411: version-specific generation is hard even for frontier models (abstract, no numbers). Nobody I found compares LoRA vs RAG on a truly new library release.

## 4. Scaling with the number of domains

- The only curve I found is mtLoRA's 5 to 15 tasks collapse (DOTA, 88.2% to 2.0%), a vision benchmark (https://arxiv.org/abs/2603.01526). Combined with the 3-task GLUE gap (about 1.5 points), the picture is: small penalty at 2-3 tasks, possibly large at 15+, depending on task conflict.
- Capacity argument (Thinking Machines blog): the penalty appears when total data nears adapter capacity, which for rank 16 and about 120 examples per domain is far away. Raising the domain count to roughly 10-20 and the data per domain would be needed before saturation. The sources do not give a number for code tasks.
- LoRAuter (Jan 2026, https://arxiv.org/abs/2601.21795) routes over 1,500+ adapters and reaches 101.2% of oracle routing when task-aligned adapters exist; this shows large libraries are manageable, not that they beat a mixed adapter.

## 5. Routing and switching costs

- **Switching invalidates KV cache.** "Efficient Multi-Adapter LLM Serving via Cross-Model KV-Cache Reuse with Activated LoRA", Nov 2025, https://arxiv.org/abs/2512.17910: standard serving incurs "substantial recomputation overhead when switching between adapters"; their fix gives up to 58x end-to-end latency and over 100x time-to-first-token improvement over standard LoRA baselines. Moderate. For a 4k-context, one-request-one-adapter use the cost is a prefill, but it matters in multi-turn or agent loops.
- **Router accuracy.** LoRAuter reports matching oracle routing (101.2%) with task-aligned adapters (https://arxiv.org/abs/2601.21795); Lotfi et al. find routing beats merging and ensembling (https://arxiv.org/abs/2603.03535). I found no study that measures how quality degrades as router accuracy falls. Not found.
- **Mechanics.** LoRAX loads adapters per request and offloads between GPU and CPU, with no load-time figures given. For a 40 MB adapter on a laptop, load time is probably small, but I have no measured source for that.

## 6. Code and data work gradable by execution

- Per-schema text-to-SQL: the "Schema on the Inside" result above (execution success 98.4% vs 95.6%) is the best match, single schema and large training set.
- Per-library or per-codebase: Freire et al. (LoRA beats RAG and few-shot on scikit-learn and OpenCV), the Tencent study (RAG strong at scale), and the semantic-scopes paper (customization helps) all suggest an effect, with only the first listed as having a clear LoRA win.
- Post-cutoff libraries: VersiCode shows the problem exists; no solution benchmark found.
- Not found: a benchmark that trains many per-schema or per-library adapters and compares them with a mixed adapter. This is a gap, and a place where our project could produce new evidence.

## Ranked candidate use cases for this project

1. **Per-schema text-to-SQL (private or synthetic schemas, e.g. 4-8 distinct databases with invented table and column names).** Why: names cannot be in the base model; a long schema eats a 4096 window; schema knowledge is exactly what an adapter would internalize. Alternatives: schema in prompt (the real baseline), retrieval of relevant tables, one mixed adapter trained on all schemas. Grading: execute generated SQL on SQLite and compare result sets. Data: synthetic schemas with 200-500 question/SQL pairs each, generated and verified by execution. Risk: if schemas are small, prompting wins outright; a mixed adapter may learn all schemas fine (test with N varying).
2. **Niche or invented API/library (a small made-up Python library or a post-cutoff package), one adapter per library.** Why: facts the model cannot know; prompts need docs. Alternatives: docs in prompt/RAG, mixed adapter. Grading: run unit tests on generated code. Data: 100-300 tasks per library with reference solutions. Risk: Gekhman-type slow learning of new facts; RAG likely strong with good docs.
3. **Per-company convention adapters (naming, logging, error handling, house style) for the same task types.** Why: conventions CONFLICT between companies, which is the one condition where a mixed adapter should suffer negative transfer (the same prompt wants different outputs). Alternatives: style guide line in prompt, few-shot, mixed adapter with a company tag. Grading: AST/linters and tests for convention checks plus functional tests. Data: 100-200 examples per convention set. Risk: a prompt line or tag may fully solve it, which is the very concern we have.
4. **Conflicting output-format or policy adapters (e.g. pandas vs polars vs SQL for the same data question; or terse vs verbose).** Why: direct conflict makes a mixed adapter ambiguous unless the router signal is given. Alternatives: instruction in the prompt, mixed adapter with a task token. Grading: execute and compare outputs. Data: modest. Risk: same as 3; the prompt likely wins.
5. **Per-codebase adapter with a code base larger than the context window.** Why: retrieval limited by 4k context; internal helper functions and call patterns. Alternatives: RAG (strong in the Tencent study), mixed. Grading: tests on repo tasks. Data: needs a real repository and tasks; heavier. Risk: RAG tends to win at scale.
6. **Large domain count (10-20 small domains) with a router.** Why: tests the scaling claim from the mtLoRA paper in our regime. Alternatives: a mixed adapter. Grading: any of the above. Risk: cost of generating data, and the router becomes the thing being tested.

## Experiments for the most promising case (per-schema SQL)

1. Generate K synthetic schemas (K = 2, 4, 8, 16) with unique, unguessable names; 300 verified question/SQL pairs each; 50 held out per schema.
2. Arms, all on the same base and data: (a) base + full schema in prompt; (b) base + RAG over schema/column descriptions (top-k tables, within 4096 tokens); (c) one mixed adapter on all K schemas, minimal prompt with a schema ID; (d) per-schema adapters with oracle routing, minimal prompt; (e) per-schema adapters with a real router (classifier) to measure routing loss; (f) adapter plus RAG.
3. Vary K and data per schema (50, 120, 300) and rank (8, 16, 64). Plot execution accuracy against K for (c) and (d). The advantage of (d) over (c) should appear only if mixing hurts.
4. Add a conflict condition: two schemas with the same table names but different columns, to test negative transfer.
5. Measure cost too: prompt tokens, latency, and adapter switch time, including KV-cache re-prefill when switching.
6. Repeat with three seeds and report confidence intervals; with 50 held-out items the noise is about 5-7 points, so use more items.

## What the evidence does NOT support

- "Multiple adapters beat one mixed adapter" in general. No source I read shows this for small data and related tasks; the cleanest numbers show about 1.5 points for 3 tasks on an encoder model.
- "LoRA Land proves many specialists beat one generalist adapter." It compares specialists with base models and GPT-4, not with a multi-task adapter.
- "Fine-tuning injects new facts better than RAG." Ovadia et al. and Gekhman et al. point the other way for facts; fine-tuning wins mainly on style, format, and specialized API use.
- "Adapters beat RAG on code." Mixed: Freire et al. favor LoRA; the Tencent study finds RAG at least competitive and better at scale.
- "Adapters are cheap to switch." No study I found measures switch cost on small laptop setups, and KV-cache loss on switching is documented.
- Router accuracy thresholds: no source quantifies how much accuracy is needed.
- The mtLoRA collapse figure comes from vision with 15 tasks; do not assume it applies to 3 code domains.
- Several numbers above come from abstracts only; full tables were not verified.

# Research: open datasets for the two LoRA lenses

Researched 2026-11-27. Every licence below is the line I read on the page I opened (Hugging Face dataset card unless stated). Anything I could not read is marked "not confirmed". Sizes are row counts shown on the page. This is not legal advice.

## Summary

1. Coding data is plentiful and mostly permissive. 5,000 examples per area is easy for code from public data.
2. Note-taking and writing data is thin. Public sets cover summarising and rewriting well, but almost nothing covers action items, decisions, flashcards or "clean up my messy notes". Expect to generate those ourselves.
3. Best single source for writing tasks: SmolTalk (Apache-2.0), with 101k summarisation rows, 56k rewrite rows and 36k "follow constraints" rows. It is synthetic, and the page does not name the model that made those three subsets.
4. Best for code with checks: MBPP (CC-BY-4.0, human, has tests, but only 1,401 rows) for a test-verified core. OpenCodeInstruct (CC BY 4.0) has unit tests per row for scale.
5. Several popular sets are non-commercial and should be avoided: DialogSum (CC BY-NC-SA), No Robots (CC BY-NC), DS Coder Instruct v2 (CC-BY-NC-SA), MeetingBank mirrors (CC BY-NC-SA per search result, not opened).
6. Synthetic OpenAI-made data (Magicoder OSS-Instruct, OpenOrca, WildChat, UltraChat, CodeFeedback) carries "follow OpenAI's usage policy" notes. Fine for a hobby, but flagged for redistributing weights.
7. Dolly-15k is human-written and clean but CC BY-SA 3.0 (share-alike). Treat as "check" if you publish weights.
8. Grading by code is realistic: IFEval and IFBench ship verifier code for word counts, bullets, keywords and formats. We can reuse the idea freely and the IFBench code under Apache-2.0.
9. Fact recall and extractive overlap have no ready benchmark we should copy; write our own from planted facts and ROUGE-style overlap.
10. Plan: per area, mix 3 to 5 sources, filter to under 1,000 tokens, dedupe, strip refusals. For notes at 5,000 we need roughly 1,500 to 2,500 self-generated examples.

## Recommended datasets (Area A: note-taking and writing)

| Dataset (page opened) | Licence (as stated) | Size | Synthetic / human | Fits task | Caveats |
|---|---|---|---|---|---|
| HuggingFaceTB/smoltalk, subsets smol-summarize, smol-rewrite, smol-constraints | "Apache 2.0" for these new subsets (public subsets keep original licences) | summarize ~101k, rewrite ~56k, constraints ~36k | Synthetic (distilabel; model not named for these subsets) | Summarise, rewrite tone/length, constrained writing | Use only the new subsets. Smol-constraints is decontaminated against IFEval, good for our verifiable-constraint idea. Quality is model-generated, so sample and read before use. |
| HuggingFaceTB/smoltalk, smol-magpie-ultra | Apache 2.0 per card | 431k | Synthetic, Llama-3.1-405B-Instruct | Explain a concept, how/why answers, editing | Llama-generated, so Llama 3.1 terms may also apply (check). Multi-turn, filter to single turn. |
| databricks/databricks-dolly-15k | cc-by-sa-3.0 | 15,011 | Human (Databricks staff) | Summarisation, info extraction, open QA, brainstorming | Share-alike. Wikipedia citation markers like [42] need stripping. Some answers have factual errors. Loose quality. |
| OpenAssistant/oasst2 | apache-2.0 | 135k rows (all languages) | Human conversations | Explanations, how/why, writing help | Multilingual (filter English). Tree format, needs flattening. Has toxicity fields; filter. Card text was truncated when I read it, so confirm the licence line on the page yourself. |
| grammarly/coedit | apache-2.0 | 70,783 | Not stated ("curated from publicly available datasets") | Grammar fix, fluency, simplify, tone/neutralise, paraphrase | Upstream source licences not shown on the card, so provenance is somewhat unclear (check). Best match for "clean up messy writing". |
| abisee/cnn_dailymail | Apache-2.0 | 287k train | Human (journalists, highlights) | Summarising articles | Cards licence the dataset, not the original article copyright (card is silent). News-only style. Lead bias. About 25% of v1 samples noted as ambiguous. |
| FiscalNote/billsum | cc0-1.0 | 23,455 | Provenance of summaries not stated | Summarising long formal text | Long inputs, mostly over 1,000 tokens. Legal style, narrow. Low priority. |
| lmqg/qg_squad | cc-by-4.0 | 98.2k | Human questions from SQuAD | Generate questions from a paragraph (flashcard-like) | Questions only; no answers formatted as cards. Wikipedia-style passages. |
| allenai/tulu-3-sft-personas-instruction-following | odc-by | 29,980 | Synthetic, model not named | Constraint-following writing with verifiable constraints | Each row lists IFEval-style constraints we can check by code. Good for the style tasks. |
| allenai/dolma-reddit-to-flashcards-0625 | odc-by | ~158M docs | Synthetic, GPT-4o mini | Q/A card style | Intended for pretraining; Q/A text from Reddit threads, not "make flashcards from this text". Only a faint match; also OpenAI terms apply. Low priority. |

Gaps with no good public data found: meeting summaries with action items and decisions, bullets-to-paragraph and paragraph-to-bullets, messy-note restructuring, flashcards from supplied text. AMI meeting corpus (knkarthick/AMI) is gated and I could not read its licence line; a search result quoted CC BY 4.0 for the underlying corpus, but it has only 279 dialogues anyway.

## Recommended datasets (Area B: coding)

| Dataset | Licence (as stated) | Size | Synthetic / human | Fits task | Caveats |
|---|---|---|---|---|---|
| ise-uiuc/Magicoder-Evol-Instruct-110K | apache-2.0 | 111,183 | Synthetic (evol-codealpaca; model not stated on page) | General coding, Python | Decontaminated against benchmarks. Not executable-checked. |
| nvidia/OpenCodeInstruct | CC BY 4.0 | ~4.97M | Synthetic, generation model not named on page ("self-instruct" / "evol-instruct") | General coding with unit tests, bug-fix style | Has `unit_tests` and `tests_execution_status`. Includes partly failing rows, so filter to average_test_score = 1.0. 6.4 GB, stream it. |
| bigcode/self-oss-instruct-sc2-exec-filter-50k | odc-by | 50.7k | Synthetic (StarCoder2 self-alignment), responses execution-validated | Python instruction to code | Mostly Python. Model not named on the card. |
| google-research-datasets/mbpp | cc-by-4.0 | 1,401 | Human, written from scratch | Python functions | 3 assert tests per row, ideal for auto-check. Small. Likely overlaps with our own held-out tests, so check no overlap with what we write. |
| gretelai/synthetic_text_to_sql | apache-2.0 | 100k train, 5.85k test | Synthetic, model not stated | SQL generation and explanation | Fields include context, SQL, explanation (useful for "explain SQL"). Checkable by running in SQLite/DuckDB if context parses. |
| b-mc2/sql-create-context | cc-by-4.0 | 78,577 | Derived from WikiSQL and Spider | SQL | Types inferred imperfectly; simple queries. Spider itself is CC BY-SA, so derived provenance is mixed (check). |
| westenfelder/NL2SH-ALFA | MIT | 40,939 (train ~40.6k unverified, test ~300 to 600 verified) | Mixed, scraped and combined | Shell/bash one-liners | Train set unverified, so some wrong commands. `find` dominates. Single-line only. |
| m-a-p/CodeFeedback-Filtered-Instruction | apache-2.0 | 156,526 | Synthetic, partly OpenAI-generated | General coding | Card says follow OpenAI usage policy. Built from several source sets. Check. |
| sahil2801/CodeAlpaca-20k | cc-by-4.0 | 20,022 | Synthetic (self-instruct style; card empty) | Small coding tasks | Card has no content, so model not documented. Short, easy examples, some noise. |
| ise-uiuc/Magicoder-OSS-Instruct-75K | mit | 75.2k | Synthetic, gpt-3.5-turbo-1106 | General coding | Card tells you to heed OpenAI's usage policy. Flag. |
| xlangai/DS-1000 | cc-by-sa-4.0 | 1,000 | Human-curated StackOverflow problems | pandas, numpy, scikit-learn, matplotlib | Has test-harness in `code_context`. Only 1,000 and share-alike, so best kept as a verification set, not training. |

Coding gap: Python data-science library coverage (pandas, numpy, scikit-learn, matplotlib) is the weakest. The only large dedicated set I found, ed001/ds-coder-instruct-v2, is CC-BY-NC-SA (avoid). Fill this by filtering OpenCodeInstruct and Magicoder by library names, and by generating our own. Code explanation, unit-test writing, bug fixing and type hints have no clean dedicated open set found; filter by keyword from OpenCodeInstruct/CodeFeedback or generate.

## Avoid or check

| Dataset | Licence / issue | Verdict |
|---|---|---|
| knkarthick/dialogsum | cc-by-nc-sa-4.0 (card also has inconsistent counts; upstream licences unstated) | Avoid |
| HuggingFaceH4/no_robots | CC BY-NC 4.0 (also appears inside Tulu 3 mixture) | Avoid |
| ed001/ds-coder-instruct-v2 | CC-BY-NC-SA-4.0 (from search result, page not opened) | Avoid |
| huuuyeah/meetingbank mirrors | cc-by-nc-sa-4.0 (from search result, page not opened) | Avoid |
| SAMSum | Believed non-commercial; not opened | Avoid |
| allenai/tulu-3-sft-mixture | ODC-BY, but card says some portions are non-commercial and some outputs are third-party models with own terms | Check; use individual components instead |
| argilla/magpie-ultra-v1.0 | No licence line on the page I read; generated by Llama 3.1 405B | Check |
| Open-Orca/OpenOrca | mit, but GPT-4 / GPT-3.5 completions, "work in progress" | Check (OpenAI terms) |
| allenai/WildChat-1M | odc-by; assistant turns appear to be OpenAI models; contains real user chats with IP-derived fields | Check; privacy and OpenAI terms |
| HuggingFaceH4/ultrachat_200k | mit, ChatGPT-generated | Check (OpenAI terms) |
| iamtarun/python_code_instructions_18k_alpaca | No licence stated on page | Avoid until clarified |
| nvidia/Nemotron-Post-Training-Dataset-v2 | cc-by-4.0, but gated, includes ODC-BY and CC-BY-SA pieces and DeepSeek/Qwen-generated data | Check; gated login needed |
| open-r1/codeforces-cots | cc-by-4.0, competitive-programming reasoning traces (long) | Low fit (traces too long) |

## Grading methods (checkable by code)

| Method | URL | Licence | What it checks | Reuse |
|---|---|---|---|---|
| IFEval | https://huggingface.co/datasets/google/IFEval | apache-2.0 (data). Code lives at github.com/google-research/google-research/tree/master/instruction_following_eval; I could not see a licence on that folder page, the repo root is expected to carry Apache-2.0 but verify | 541 prompts, ~25 verifiable instruction types: word/sentence counts, keyword frequency, bullet counts, required sections, format | Idea certainly; code after verifying the licence |
| IFBench | https://github.com/allenai/IFBench and https://huggingface.co/datasets/allenai/IFBench_test | Code Apache-2.0; data ODC-BY-1.0 per the GitHub README (the HF page's licence line was not visible to me) | 58 new out-of-distribution constraints with verifiers, 300 test prompts; bundles 83 verifiers in all | Reuse code (`ifbench` package, `check_following`). Good fit. |
| Tulu 3 persona IF data | https://huggingface.co/datasets/allenai/tulu-3-sft-personas-instruction-following | odc-by | Training prompts with a `constraints` list from IFEval taxonomy | Use as training data and as a constraint source |
| Our own planted-fact test | n/a | ours | Insert a unique fact (name, date, number) in a note, ask for a summary or action list, check by string match whether the fact survived | Idea only; write it ourselves |
| Extractive overlap | n/a (ROUGE-L, token recall of key terms) | n/a | Fraction of required key words, decisions or names that appear in the output | Idea only; standard libraries |
| Structured-output validity | n/a | n/a | JSON parses and has required keys; bullet count; heading structure; length bounds | Our own checks |
| Code | MBPP asserts, DS-1000 `code_context`, OpenCodeInstruct `unit_tests` | see tables | Execute generated code in a sandbox against tests | Run directly; sandbox it |

## Proposed training mix

General filters for everything: keep prompt plus answer under about 1,000 tokens (Qwen tokenizer), English only, single-turn, drop rows containing refusals ("I'm sorry", "As an AI", "I cannot"), drop rows with URLs or personal data, exact and near-duplicate removal (normalised text hash, then MinHash at about 0.8), and read 50 random rows per source before committing. Convert all to one chat format. For code, run candidates and keep only those that execute or pass tests.

### Area A: note-taking and writing

| Source | 500 | 2,000 | 5,000 |
|---|---|---|---|
| SmolTalk smol-summarize | 120 | 450 | 900 |
| SmolTalk smol-rewrite | 100 | 400 | 800 |
| SmolTalk smol-constraints | 60 | 250 | 500 |
| CoEdIT (grammar, tone, simplify) | 70 | 300 | 600 |
| Dolly-15k (summarise, extract, open QA; "check" for share-alike) | 50 | 200 | 350 |
| smol-magpie-ultra (explain, editing categories) | 60 | 250 | 450 |
| Tulu persona IF | 40 | 150 | 300 |
| Self-generated: meeting notes to action items/decisions, bullets to paragraph and back, messy-note cleanup, flashcards | 0 to 50 | 0 to 200 | about 1,100+ |

Thin-data warning: action items, decisions, bullets-to-paragraph, messy-note cleanup and flashcards have no usable public set. At 500 we can approximate with filtered rewrite/summarise rows, but to cover our listed tasks at 2,000 generate about 200 and at 5,000 generate about 1,500 to 2,500 ourselves with a frontier model (checking its terms permit training), spot-checked and constraint-verified with code.

### Area B: coding

| Source | 500 | 2,000 | 5,000 |
|---|---|---|---|
| MBPP (tests pass) | 100 | 300 | 400 (use all of it, then it is exhausted) |
| OpenCodeInstruct (score 1.0; library-keyword filtered for pandas/numpy/sklearn/matplotlib; bug-fix, tests, type hints by keyword) | 150 | 700 | 1,800 |
| self-oss-instruct exec-filter | 100 | 350 | 900 |
| Magicoder-Evol-Instruct (Apache) | 50 | 250 | 700 |
| gretelai synthetic_text_to_sql (verify with SQLite) | 50 | 250 | 600 |
| NL2SH-ALFA (balance utilities, cap `find`) | 50 | 150 | 400 |
| Self-generated or filtered extras (data-science libraries, code explanation, unit tests, type hints) | 0 | 0 | about 200+ |

Public data is enough for 5,000 in coding. The only shortfall is balanced coverage of data-science libraries and explanation/unit-test/type-hint tasks, where we should generate a few hundred ourselves and run them.

# ChatGPT prompt pack: data-science training examples

Paste ONE prompt per ChatGPT chat (fresh chat each time keeps batches independent). Save the reply as
`data/raw/ds-<batch>.jsonl` (create the folder; it is git-ignored). Replace the {{...}} slots from
`configs/personas.yaml` (persona style, subtopic, difficulty). Run each batch for several persona x subtopic combos.

## Prompt

```
You are helping build a fine-tuning dataset for a small coding model. Generate 20 examples in the domain
"Python data science" for the subtopic: {{SUBTOPIC}}. Difficulty: {{DIFFICULTY}}.

Each example is a user request and a correct reply. Write the USER REQUESTS in this style:
{{PERSONA_STYLE}}
Vary the wording, the dataset and the business context between examples. Do not reuse the same dataset twice.

Rules for the reply (the "response" field):
- A single ```python code block and nothing else (no prose before or after).
- A top-level script that runs as-is: create any small input data inline with pandas/numpy (seeded random where needed),
  or read the file the request names. Assign the final answer to a variable named exactly as the request says
  (e.g. `result`); if the request names none, use `result`.
- Use current APIs: pandas 3.x, numpy 2.x, scikit-learn 1.x, matplotlib 3.x. Do NOT use removed or deprecated features,
  for example fillna(method=...), 'M' / 'H' frequency aliases (use 'ME' / 'h'), DataFrame.append, np.float / np.int,
  inplace chained assignment, or mixed-type object columns that rely on implicit conversion.
- Deterministic: set random_state / seeds. No network, no files other than ones the request names.
- Each example must have exactly one correct interpretation of what the result should be.

Output format: JSON Lines, one object per line, no markdown fence around the whole output, fields:
{"id": "ds-{{BATCH}}-01", "domain": "data-science", "subtopic": "{{SUBTOPIC}}", "persona": "{{PERSONA_NAME}}",
 "difficulty": "{{DIFFICULTY}}", "prompt": "<the user request>", "response": "<the ```python block as a string>"}
```

## After pasting the output back
Save the file, then run (Claude will do this): execution-verify in the sandbox on the pinned library versions,
`pocket-lens dedupe` against the eval, then add to the pool. Examples that crash or leak are dropped, not fixed.

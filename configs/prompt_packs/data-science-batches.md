# Exact ChatGPT prompts used for data-science training batches

Record of the filled-in prompts behind each file in `data/raw/` (git-ignored), so every batch is reproducible and
auditable. Template and rationale: `data-science.md`. Generator: ChatGPT (user pasted prompts, saved replies).
Date: 2026-11-27. Subtopics are deliberately different from the eval's grid in `configs/personas.yaml`.

| Batch | Prompt version | Persona | Subtopic | Difficulty | Raw file |
|---|---|---|---|---|---|
| A | v2 (reads a named CSV, `files` field) | terse-dev | pandas groupby transform/rank/rolling | medium | `data/raw/ds-A.txt` |
| B | v2 (same) | detailed-analyst | pandas time series cleaning | hard | `data/raw/ds-B.txt` |
| C | v1 (no named files, inline data) | beginner | numpy + sklearn basics | easy | `data/raw/ds-C.txt` |

v1 of A and B was discarded: the requests named files (e.g. "from staff.csv") but the replies built the data inline,
which would teach the model to ignore the file it is given. v2 fixes that.

## Batch A (v2)
```
You are helping build a fine-tuning dataset for a small coding model. Generate 20 examples in the domain "Python data science" for the subtopic: pandas groupby with transform, rank, cumulative ops and rolling windows. Difficulty: medium.

Each example is a user request and a correct reply. Write the USER REQUESTS in this style: very short, lowercase, fragments, no punctuation or context, e.g. "avg salary per dept from employees.csv". Every request must name an input CSV file and its relevant columns by name, and must end with the exact variable name to assign the answer to (e.g. "... into result"). Vary the wording, the dataset and the business context. Do not reuse the same dataset twice.

Rules for the reply (the "response" field):
- A single ```python code block and nothing else (no prose before or after).
- A top-level script that runs as-is. It MUST read the named file with pd.read_csv("<that file>"). Never build the data inline for a file the request names.
- Assign the final answer to the variable named in the request.
- Use current APIs: pandas 3.x, numpy 2.x. Do NOT use removed or deprecated features, for example fillna(method=...), 'M' / 'H' / 'T' frequency aliases (use 'ME' / 'h' / 'min'), DataFrame.append, or inplace chained assignment.
- Deterministic, no network, no files other than the one named.
- Exactly one correct interpretation of the result.

The "files" field must contain the full CSV text for the named file: a header row plus 6 to 12 data rows, with the same columns the script uses.

Output format: JSON Lines, one object per line, plain text only (no markdown fence around the whole output, no commentary), fields:
{"id": "ds-A-01", "domain": "data-science", "subtopic": "pandas groupby transform/rank/rolling", "persona": "terse-dev", "difficulty": "medium", "prompt": "<the user request>", "files": {"<filename.csv>": "<CSV text>"}, "response": "<the ```python block as a string>"}
```

## Batch B (v2)
```
You are helping build a fine-tuning dataset for a small coding model. Generate 20 examples in the domain "Python data science" for the subtopic: time series cleaning with pandas (DatetimeIndex, resample, asfreq, interpolate, timezone handling, period arithmetic). Difficulty: hard.

Each example is a user request and a correct reply. Write the USER REQUESTS in this style: several sentences of business context, naming the input CSV file and its columns, and stating exactly what output is wanted. Every request must end with the exact variable name to assign the answer to. Vary the wording, the dataset and the business context. Do not reuse the same dataset twice.

Rules for the reply (the "response" field):
- A single ```python code block and nothing else (no prose before or after).
- A top-level script that runs as-is. It MUST read the named file with pd.read_csv("<that file>"). Never build the data inline for a file the request names.
- Assign the final answer to the variable named in the request.
- Use current APIs: pandas 3.x, numpy 2.x. Do NOT use removed or deprecated features, for example fillna(method=...), 'M' / 'H' / 'T' frequency aliases (use 'ME' / 'h' / 'min'), DataFrame.append, or inplace chained assignment. Avoid methods that need scipy.
- Deterministic, no network, no files other than the one named.
- Exactly one correct interpretation of the result.

The "files" field must contain the full CSV text for the named file: a header row plus 8 to 15 data rows, with the same columns the script uses, including the messy cases the request describes (gaps, duplicates, offsets).

Output format: JSON Lines, one object per line, plain text only (no markdown fence around the whole output, no commentary), fields:
{"id": "ds-B-01", "domain": "data-science", "subtopic": "pandas time series cleaning", "persona": "detailed-analyst", "difficulty": "hard", "prompt": "<the user request>", "files": {"<filename.csv>": "<CSV text>"}, "response": "<the ```python block as a string>"}
```

## Batch C (v1)
```
You are helping build a fine-tuning dataset for a small coding model. Generate 20 examples in the domain "Python data science" for the subtopic: numpy array manipulation (reshape, stacking, where, argsort, cumsum, masked statistics) and scikit-learn basics (StandardScaler, LinearRegression, KMeans, accuracy_score, with fixed random_state). Mix both about evenly. Difficulty: easy.

Each example is a user request and a correct reply. Write the USER REQUESTS in this style: newcomer wording, explains what they are trying to do, may use the wrong term for a concept. Vary the wording, the dataset and the context between examples. Do not reuse the same dataset twice.

Rules for the reply (the "response" field):
- A single ```python code block and nothing else (no prose before or after).
- A top-level script that runs as-is: create any small input data inline with pandas/numpy (seeded random where needed), or read the file the request names. Assign the final answer to a variable named exactly as the request says; if the request names none, use `result`.
- Use current APIs: pandas 3.x, numpy 2.x, scikit-learn 1.x, matplotlib 3.x. Do NOT use removed or deprecated features, for example np.float / np.int / np.bool, np.product, fillna(method=...), DataFrame.append, or sklearn's removed arguments (e.g. normalize=, n_init left to old defaults).
- Deterministic: set random_state / seeds. No network, no files other than ones the request names.
- Each example must have exactly one correct interpretation of what the result should be.

Output format: JSON Lines, one object per line, no markdown fence around the whole output, fields:
{"id": "ds-C-01", "domain": "data-science", "subtopic": "numpy + sklearn basics", "persona": "beginner", "difficulty": "easy", "prompt": "<the user request>", "response": "<the ```python block as a string>"}
```

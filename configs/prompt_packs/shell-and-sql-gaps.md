# ChatGPT prompts: shell batches and SQL gap batch

Same workflow as `data-science-batches.md`: fresh chat per prompt, save the reply as plain text under `data/raw/`,
then `pocket-lens ingest`. These batches carry the expected output in the record, so ingest checks that the answer
actually produces it (stdout for shell, rows for SQL), not just that it runs. Subtopics differ from the eval grid.

| Batch | Persona | Subtopic | Difficulty | Raw file |
|---|---|---|---|---|
| S1 | terse-dev | xargs, tr, paste, join/comm, head/tail, wc | medium | `data/raw/sh-S1.txt` |
| S2 | detailed-analyst | arrays, parameter expansion, case, getopts-free arg parsing, while-read with IFS | hard | `data/raw/sh-S2.txt` |
| Q1 | messy-typist | SQLite CTEs (incl. recursive), date/time, string functions, CASE/NULL | medium | `data/raw/sql-Q1.txt` |

## Batch S1
```
You are helping build a fine-tuning dataset for a small coding model. Generate 20 examples in the domain "bash shell scripting" for the subtopic: text and file tools (xargs, tr, paste, join, comm, head/tail, wc, cut, sort -k, uniq -c). Difficulty: medium.

Each example is a user request and a correct reply. Write the USER REQUESTS in this style: very short, lowercase, fragments, no punctuation or context. Every request must name the input files by path and say exactly what should be printed (and how it is ordered). Vary the files, the data and the context. Do not reuse the same files twice.

Rules for the reply (the "response" field):
- A single ```bash code block and nothing else. A script that runs as-is with `bash solution.sh` from the directory that contains the input files.
- Only POSIX/GNU coreutils-style tools available on a standard Ubuntu install. No network, no sudo, no writing outside the current directory, no dependence on the date, time, user name, process ids or random values.
- Output must be deterministic: sort anything whose order is not otherwise defined.
- Exactly one correct output for the request.

The "files" field is an object mapping each input path to its full text content (3 to 12 lines each, include a few edge cases: duplicates, blank lines, different case, trailing spaces). The "expected_stdout" field is EXACTLY what the script prints to stdout, character for character. Work it out carefully and double-check it.

Output format: JSON Lines, one object per line, plain text only (no markdown fence around the whole output, no commentary), fields:
{"id": "sh-S1-01", "domain": "shell", "subtopic": "text and file tools", "persona": "terse-dev", "difficulty": "medium", "prompt": "<the user request>", "files": {"<path>": "<text>"}, "expected_stdout": "<exact stdout>", "response": "<the ```bash block as a string>"}
```

## Batch S2
```
You are helping build a fine-tuning dataset for a small coding model. Generate 20 examples in the domain "bash shell scripting" for the subtopic: bash language features (indexed and associative arrays, parameter expansion such as ${var##*/} ${var%.*} ${var:-default}, case statements, functions with positional parameters, while-read loops with IFS, arithmetic expansion, [[ ]] tests). Difficulty: hard.

Each example is a user request and a correct reply. Write the USER REQUESTS in this style: several sentences of context, naming the input files and exactly what the script must print, including edge cases (empty lines, missing fields, ties, ordering). Vary the files, the data and the context. Do not reuse the same files twice.

Rules for the reply (the "response" field):
- A single ```bash code block and nothing else. A script that runs as-is with `bash solution.sh` from the directory that contains the input files. Bash features are allowed (this is bash, not POSIX sh).
- Only tools available on a standard Ubuntu install. No network, no sudo, no writing outside the current directory, no dependence on date, time, user name, process ids or random values.
- Output must be deterministic. Where associative array order matters, sort explicitly.
- Exactly one correct output for the request.

The "files" field is an object mapping each input path to its full text content (4 to 15 lines each, include the edge cases the request mentions). The "expected_stdout" field is EXACTLY what the script prints to stdout, character for character. Work it out carefully and double-check it.

Output format: JSON Lines, one object per line, plain text only (no markdown fence around the whole output, no commentary), fields:
{"id": "sh-S2-01", "domain": "shell", "subtopic": "bash language features", "persona": "detailed-analyst", "difficulty": "hard", "prompt": "<the user request>", "files": {"<path>": "<text>"}, "expected_stdout": "<exact stdout>", "response": "<the ```bash block as a string>"}
```

## Batch Q1
```
You are helping build a fine-tuning dataset for a small coding model. Generate 20 examples in the domain "SQL (SQLite)" for the subtopic: SQLite-specific features: non-recursive and recursive CTEs (SELECT only), date and time functions (date(), strftime(), date modifiers like '+1 month', 'start of month', julianday differences), string functions (substr, instr, replace, trim, upper/lower, || concatenation, printf), and CASE / COALESCE / NULLIF / IFNULL NULL handling. Mix the four areas about evenly. Difficulty: medium.

Each example is a user request and a correct reply. Write the USER REQUESTS in this style: informal, run-on sentences, a few typos, but still unambiguous about the goal. Every request starts with a compact schema line like `orders(id, customer, total, placed_on)` and says exactly which columns to return and in what order. Vary the schemas and the context. Do not reuse the same schema twice.

Rules for the reply (the "response" field):
- A single ```sql code block containing ONE SELECT statement (it may start with WITH) that runs on SQLite 3.45. No other prose.
- Use only SQLite syntax. No window-function-free workarounds needed, but no Postgres/MySQL-only functions (no DATE_TRUNC, DATEDIFF, CONCAT, ILIKE, etc.).
- Exactly one correct result for the request. Include an ORDER BY whenever row order matters.

The "db_setup" field is a SQLite script that creates the tables and inserts 5 to 15 rows of data (include NULLs, ties and edge cases the request cares about). The "expected_rows" field is the exact result of the query as a JSON array of row arrays (numbers as numbers, NULL as null). Set "ordered" to true only if the request fixes the order. Work the expected rows out carefully and double-check them.

Output format: JSON Lines, one object per line, plain text only (no markdown fence around the whole output, no commentary), fields:
{"id": "sql-Q1-01", "domain": "sql", "subtopic": "SQLite functions, CTEs, NULLs", "persona": "messy-typist", "difficulty": "medium", "prompt": "<schema line + request>", "db_setup": "<SQLite script>", "expected_rows": [[...]], "ordered": true, "response": "<the ```sql block as a string>"}
```

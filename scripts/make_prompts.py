"""Expand the ChatGPT prompt templates over a batch grid into ready-to-paste files.

Output: configs/prompt_packs/generated/<batch>.md (one prompt each) + INDEX.md. The generated files are the exact
record of what was asked. Subtopics are deliberately finer-grained than, and different from, the eval's grid.
Usage: python scripts/make_prompts.py
"""
from __future__ import annotations

import pathlib

OUT = pathlib.Path("configs/prompt_packs/generated")

PERSONA = {
    "terse-dev": "very short, lowercase, fragments, no punctuation or context, e.g. \"avg salary per dept from employees.csv\"",
    "detailed-analyst": "several sentences of business context, naming the columns/tables/files and stating exactly what output is wanted",
    "formal-researcher": "precise and technical, specifying edge cases (missing values, ties, ordering) and the exact return type",
    "messy-typist": "informal, run-on sentences, a few typos, but still unambiguous about the goal",
    "beginner": "newcomer wording, explains what they are trying to do, may use the wrong term for a concept",
    "senior-engineer": "concise and exact, names the specific function or constraint wanted (e.g. 'no loops', 'single pass')",
}

DS = """You are helping build a fine-tuning dataset for a small coding model. Generate 20 examples in the domain "Python data science" for the subtopic: {subtopic}. Difficulty: {difficulty}.

Each example is a user request and a correct reply. Write the USER REQUESTS in this style: {style}. {request_rules} Vary the wording, the dataset and the business context. Do not reuse the same dataset twice.

Rules for the reply (the "response" field):
- A single ```python code block and nothing else (no prose before or after).
- A top-level script that runs as-is. {data_rule}
- Assign the final answer to the variable named in the request.
- Use current APIs: pandas 3.x, numpy 2.x, scikit-learn 1.x, matplotlib 3.x (use the non-interactive backend: `import matplotlib; matplotlib.use("Agg")` before pyplot). Do NOT use removed or deprecated features, for example fillna(method=...), 'M' / 'H' / 'T' frequency aliases (use 'ME' / 'h' / 'min'), DataFrame.append, np.float / np.int / np.bool, or inplace chained assignment. Avoid methods that need scipy.
- Deterministic (set random_state / seeds), no network, no files other than the ones named.
- Exactly one correct interpretation of the result.

{files_rule}

Output format: JSON Lines, one object per line, plain text only (no markdown fence around the whole output, no commentary), fields:
{{"id": "ds-{batch}-01", "domain": "data-science", "subtopic": "{short}", "persona": "{persona}", "difficulty": "{difficulty}", "prompt": "<the user request>", {files_field}"response": "<the ```python block as a string>"}}"""

DS_FILES = dict(
    request_rules="Every request must name the input CSV file(s) and the relevant columns by name, and must end with the exact variable name to assign the answer to (e.g. \"... into result\").",
    data_rule="It MUST read the named file(s) with pd.read_csv(\"<that file>\"). Never build the data inline for a file the request names.",
    files_rule="The \"files\" field maps each input filename to its full CSV text: a header row plus 8 to 15 data rows, with the same columns the script uses, including the messy cases the request describes.",
    files_field='"files": {"<filename.csv>": "<CSV text>"}, ',
)
DS_INLINE = dict(
    request_rules="Every request must describe the data and must end with the exact variable name to assign the answer to.",
    data_rule="Create the small input data inline with pandas/numpy (seeded) at the top of the script, then compute the answer.",
    files_rule="There is no \"files\" field for this batch.",
    files_field="",
)

SH = """You are helping build a fine-tuning dataset for a small coding model. Generate 20 examples in the domain "bash shell scripting" for the subtopic: {subtopic}. Difficulty: {difficulty}.

Each example is a user request and a correct reply. Write the USER REQUESTS in this style: {style}. Every request must name the input files by path and say exactly what should be printed (and how it is ordered). Vary the files, the data and the context. Do not reuse the same files twice.

Rules for the reply (the "response" field):
- A single ```bash code block and nothing else. A script that runs as-is with `bash solution.sh` from the directory that contains the input files.
- Only tools available on a standard Ubuntu install. No network, no sudo, no writing outside the current directory, no dependence on the date, time, user name, process ids or random values.
- Output must be deterministic: sort anything whose order is not otherwise defined. Anything you create must be printed or listed in a defined order.
- Exactly one correct output for the request.

The "files" field is an object mapping each input path to its full text content (4 to 15 lines each, include edge cases: duplicates, blank lines, different case, trailing spaces, fields with spaces). The "expected_stdout" field is EXACTLY what the script prints to stdout, character for character. Work it out carefully and double-check it by tracing the script on the data.

Output format: JSON Lines, one object per line, plain text only (no markdown fence around the whole output, no commentary), fields:
{{"id": "sh-{batch}-01", "domain": "shell", "subtopic": "{short}", "persona": "{persona}", "difficulty": "{difficulty}", "prompt": "<the user request>", "files": {{"<path>": "<text>"}}, "expected_stdout": "<exact stdout>", "response": "<the ```bash block as a string>"}}"""

BATCHES = [
    # (batch, template, kwargs, persona, difficulty, subtopic, short)
    ("D1", DS, DS_FILES, "terse-dev", "medium", "pandas combining tables: merge with how/on/suffixes/indicator/validate, concat with keys, left joins that must keep unmatched rows, anti-joins", "pandas merge/concat"),
    ("D2", DS, DS_FILES, "detailed-analyst", "medium", "pandas reshaping and summaries: pivot_table with aggfunc and fill_value, melt, crosstab, stack/unstack, value_counts with normalize, named aggregation", "pandas pivot/melt/crosstab"),
    ("D3", DS, DS_FILES, "formal-researcher", "hard", "pandas missing data and dtypes: nullable dtypes, fillna with groupby transform, interpolate, clip, where/mask, to_numeric(errors='coerce'), categorical ordering", "pandas missing data/dtypes"),
    ("D4", DS, DS_FILES, "messy-typist", "medium", "pandas string cleaning and mapping: str.extract with regex groups, str.split(expand=True), str.replace(regex=True), map/replace with dicts, apply vs vectorized", "pandas strings/mapping"),
    ("D5", DS, DS_INLINE, "senior-engineer", "hard", "scikit-learn workflows: Pipeline, ColumnTransformer (scaling + one-hot), train_test_split with stratify, cross_val_score, GridSearchCV with a tiny grid, all with fixed random_state; result is a score or predictions", "sklearn pipelines"),
    ("D6", DS, DS_INLINE, "beginner", "medium", "matplotlib figures whose properties are checkable (assign the figure to `fig` and the axes to `ax`; title, axis labels, bar heights, line data, legend labels, number of subplots) plus numpy broadcasting", "matplotlib + broadcasting"),
    ("S3", SH, {}, "beginner", "easy", "for and while loops over files, file tests ([ -f ] [ -d ] [ -s ]), basename/dirname, simple counters, and printing results", "loops and file tests"),
    ("S4", SH, {}, "formal-researcher", "hard", "awk programs: multi-field aggregation with associative arrays, BEGIN/END blocks, printf formatting, field separators (-F), conditions, handling missing or blank fields", "awk programs"),
    ("S5", SH, {}, "messy-typist", "medium", "sed: substitution with capture groups, address ranges, deleting and printing lines (-n with p), multiple expressions; apply to a copy and then cat it to show the result", "sed transformations"),
    ("S6", SH, {}, "senior-engineer", "hard", "pipelines and redirection: sort/uniq/join pipelines, process substitution <( ), here-docs, tee into files then cat them, stderr redirection to stdout, and testing exit status with && / ||", "pipelines and redirects"),
    ("S7", SH, {}, "detailed-analyst", "medium", "log and CSV summarising: grep -E / -o / -c / -v, cut, sort -t -k with numeric keys, head/tail, and a minimal amount of awk", "log/CSV summaries"),
    ("S8", SH, {}, "terse-dev", "medium", "archives and file manipulation: create files then tar -czf and list the archive contents sorted, gzip -c | zcat, cp/mv/rename loops, listing results with ls -1 or find | sort (never anything with timestamps or sizes that vary)", "archives and file ops"),
]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for batch, tmpl, kw, persona, difficulty, subtopic, short in BATCHES:
        prompt = tmpl.format(batch=batch, persona=persona, difficulty=difficulty, subtopic=subtopic, short=short,
                             style=PERSONA[persona], **kw)
        raw = f"data/raw/{'ds' if batch.startswith('D') else 'sh'}-{batch}.txt"
        (OUT / f"{batch}.md").write_text(
            f"# Batch {batch}: {short} ({persona}, {difficulty})\n\nSave the reply as `{raw}`.\n\n```\n{prompt}\n```\n")
        rows.append(f"| {batch} | {persona} | {short} | {difficulty} | `{raw}` |")
    (OUT / "INDEX.md").write_text(
        "# Generated prompt batches (round 2)\n\nOne file per batch; paste the prompt inside into a fresh ChatGPT chat.\n\n"
        "| Batch | Persona | Subtopic | Difficulty | Save reply as |\n|---|---|---|---|---|\n" + "\n".join(rows) + "\n")
    print(f"wrote {len(BATCHES)} prompts to {OUT}")


if __name__ == "__main__":
    main()

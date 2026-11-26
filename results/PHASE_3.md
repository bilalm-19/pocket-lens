# Phase 3: baseline (untuned Qwen3.5-4B, non-thinking)

Date: 2026-11-26. Eval v1 (hash `cdfff237e564caca`), frozen `test` split, 81 tasks. Same prompts, temperature 0, seed 0,
max 1024 tokens, thinking disabled. llama.cpp `07ba74b`, all layers on the RTX 5060. Runs: `results/runs/20261126-215245-base-q4km`
and `results/runs/20261126-215716-base-q8`. (A `dev` shakedown of Q4_K_M, 25/49, was run first to check the harness; it is not reported.)

## Quality (pass@1 on test, Wilson 95% CI)
| quant | data-science (n=25) | sql (n=25) | shell (n=25) | regression (n=6) | overall (n=81) |
|---|---|---|---|---|---|
| Q4_K_M | 36% (20-55) | 60% (41-77) | 56% (37-73) | 67% (30-90) | **52% (41-62)** |
| Q8_0 | 40% (23-59) | 56% (37-73) | 52% (34-70) | 33% (10-70) | 48% (38-59) |

Q4_K_M vs Q8_0 is within noise: 32 tasks both pass, 32 both fail, 10 only Q4_K_M, 7 only Q8_0. Do not read 52 vs 48 as a real gap.
By difficulty (Q4_K_M): easy 17/23, medium 24/42, hard 1/16: plenty of headroom on medium and hard.

## Latency (client wall clock, request in -> last token out)
| quant | total median | total p95 | TTFT median | generation tok/s (median) | first request |
|---|---|---|---|---|---|
| Q4_K_M | 2.27 s | 7.05 s | 0.219 s | 76.2 | 1.90 s |
| Q8_0 | 2.68 s | 12.13 s | 0.259 s | 58.0 | 2.40 s |
(No router in this system. Median answer is ~150 tokens; 1 of 81 Q4_K_M answers hit the 1024-token limit.)

## Failure breakdown (Q4_K_M, 39 failures)
crash 18, logic_error 14, format_error 3, wrong_api 4. Tags are heuristic.
- data-science: 14 of its 16 failures are crashes. Half are `NameError: name 'result' is not defined`: the model writes a
  function (e.g. `process_weather_data(df)`) and never runs it or assigns the variable the prompt names, or assumes `df`
  already exists. I read two responses to confirm this is the model, not extraction. Other crashes: KeyError, ValueError
  (non-numeric column), IndexError, TypeError.
- sql: 6 logic errors (wrong rows), 4 wrong_api (no such column/function).
- shell: 3 "format errors" are Python code in the bash block (`import: command not found`); 5 logic errors.

## What this says
- A large part of the data-science gap is following the task's convention (assign the named variable, read the file,
  top-level script), not pandas knowledge. That is exactly the kind of thing a lens can learn, but it is also something a
  better system prompt may fix for free. The baseline used the neutral system prompt "reply with Python code in one block".
- So a fair "improved" claim needs one extra control: base + an explicit system prompt (run below).

## Control: base + explicit system prompt (Q4_K_M, same test split, same everything else)
Config `configs/eval/base-q4km-sysprompt.yaml`: tells the model to write a top-level script, read the named files, assign
the exact variable names, use bash (not Python) for shell, return exactly the requested SQL columns. Run `...-base-q4km-sysprompt`.

| | data-science | sql | shell | regression | overall |
|---|---|---|---|---|---|
| base (neutral prompt) | 9/25 (36%) | 15/25 | 14/25 | 4/6 | 42/81 (52%) |
| base + explicit prompt | 12/25 (48%) | 14/25 | 12/25 | 3/6 | 41/81 (51%) |

- Overall: no gain (42 -> 41). 9 tasks fixed by the prompt, 10 broken by it: noise. Median latency 2.27 -> 2.56 s (longer answers).
- data-science: +3 tasks (not significant at n=25), and the `NameError` crashes mostly disappeared (14 -> 6 crashes), but
  the model then hit REAL API errors instead: pandas 3 changes (`'M'` frequency alias removed, `fillna(method=...)`
  removed), a hallucinated method (`Series.idxfirst`), a wrong matplotlib kwarg, plus wrong results.
- Reading: the interface problem is real but not the main one. What remains is API knowledge and correctness on
  medium/hard tasks, which is where a lens trained on current APIs and these task styles can plausibly help.

## Decisions
- Baseline for all later comparison: Q4_K_M with the NEUTRAL system prompt (equal quality within noise, ~31% faster
  generation, much better p95). The explicit prompt does not beat it overall, so it is kept only as a reported control row.
  Mixed and routed systems are evaluated with the same neutral prompt.

## Caveats
n is small: 25 per domain, 6 regression. Per-domain differences under ~15-20 points will not be distinguishable from noise.
Latency is from one run per quant, with the GPU also drawing Windows.

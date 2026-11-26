# Run 20261126-220854-base-q4km-sysprompt

- name: base-q4km-sysprompt  |  split: test  |  tasks: 81  |  eval hash: `cdfff237e564caca`
- git: `bf7a792+dirty`  |  endpoint: http://localhost:8099/v1  |  model: qwen3.5-4b

## Quality (pass@1, Wilson 95% CI)

| domain | n | passed | pass@1 | 95% CI | failures |
|---|---|---|---|---|---|
| data-science | 25 | 12 | 0.480 | 0.30-0.67 | crash:6, logic_error:4, wrong_api:3 |
| regression | 6 | 3 | 0.500 | 0.19-0.81 | crash:2, logic_error:1 |
| shell | 25 | 12 | 0.480 | 0.30-0.67 | crash:1, format_error:2, logic_error:10 |
| sql | 25 | 14 | 0.560 | 0.37-0.73 | crash:1, logic_error:8, wrong_api:2 |
| overall | 81 | 41 | 0.506 | 0.40-0.61 | crash:10, format_error:2, logic_error:23, wrong_api:5 |

## Latency (client wall clock; request in -> last token out)

| metric | median | p95 | n |
|---|---|---|---|
| total (s) | 2.564 | 8.427 | 81 |
| TTFT (s) | 0.299 | 1.624 | 81 |
| router (ms) | n/a | n/a | 0 |
| generation (tok/s) | 74.0 | 79.3 | 81 |

First (cold) request total: 1.830 s. Request errors: 0.

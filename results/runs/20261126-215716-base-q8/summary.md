# Run 20261126-215716-base-q8

- name: base-q8  |  split: test  |  tasks: 81  |  eval hash: `cdfff237e564caca`
- git: `bf7a792+dirty`  |  endpoint: http://localhost:8099/v1  |  model: qwen3.5-4b

## Quality (pass@1, Wilson 95% CI)

| domain | n | passed | pass@1 | 95% CI | failures |
|---|---|---|---|---|---|
| data-science | 25 | 10 | 0.400 | 0.23-0.59 | crash:13, logic_error:1, wrong_api:1 |
| regression | 6 | 2 | 0.333 | 0.10-0.70 | crash:1, logic_error:3 |
| shell | 25 | 13 | 0.520 | 0.34-0.70 | crash:1, format_error:1, logic_error:10 |
| sql | 25 | 14 | 0.560 | 0.37-0.73 | logic_error:9, wrong_api:2 |
| overall | 81 | 39 | 0.481 | 0.38-0.59 | crash:15, format_error:1, logic_error:23, wrong_api:3 |

## Latency (client wall clock; request in -> last token out)

| metric | median | p95 | n |
|---|---|---|---|
| total (s) | 2.682 | 12.132 | 81 |
| TTFT (s) | 0.259 | 0.459 | 81 |
| router (ms) | n/a | n/a | 0 |
| generation (tok/s) | 58.0 | 59.3 | 81 |

First (cold) request total: 2.396 s. Request errors: 0.

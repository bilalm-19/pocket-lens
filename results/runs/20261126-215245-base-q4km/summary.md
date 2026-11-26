# Run 20261126-215245-base-q4km

- name: base-q4km  |  split: test  |  tasks: 81  |  eval hash: `cdfff237e564caca`
- git: `bf7a792+dirty`  |  endpoint: http://localhost:8099/v1  |  model: qwen3.5-4b

## Quality (pass@1, Wilson 95% CI)

| domain | n | passed | pass@1 | 95% CI | failures |
|---|---|---|---|---|---|
| data-science | 25 | 9 | 0.360 | 0.20-0.55 | crash:14, logic_error:2 |
| regression | 6 | 4 | 0.667 | 0.30-0.90 | crash:1, logic_error:1 |
| shell | 25 | 14 | 0.560 | 0.37-0.73 | crash:3, format_error:3, logic_error:5 |
| sql | 25 | 15 | 0.600 | 0.41-0.77 | logic_error:6, wrong_api:4 |
| overall | 81 | 42 | 0.519 | 0.41-0.62 | crash:18, format_error:3, logic_error:14, wrong_api:4 |

## Latency (client wall clock; request in -> last token out)

| metric | median | p95 | n |
|---|---|---|---|
| total (s) | 2.274 | 7.046 | 81 |
| TTFT (s) | 0.219 | 0.288 | 81 |
| router (ms) | n/a | n/a | 0 |
| generation (tok/s) | 76.2 | 78.8 | 81 |

First (cold) request total: 1.899 s. Request errors: 0.

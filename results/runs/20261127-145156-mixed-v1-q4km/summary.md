# Run 20261127-145156-mixed-v1-q4km

- name: mixed-v1-q4km  |  split: test  |  tasks: 81  |  eval hash: `cdfff237e564caca`
- git: `9a4a8a2+dirty`  |  endpoint: http://localhost:8099/v1  |  model: qwen3.5-4b

## Quality (pass@1, Wilson 95% CI)

| domain | n | passed | pass@1 | 95% CI | failures |
|---|---|---|---|---|---|
| data-science | 25 | 7 | 0.280 | 0.14-0.48 | crash:9, logic_error:8, wrong_api:1 |
| regression | 6 | 3 | 0.500 | 0.19-0.81 | crash:2, logic_error:1 |
| shell | 25 | 4 | 0.160 | 0.06-0.35 | crash:3, format_error:1, logic_error:17 |
| sql | 25 | 12 | 0.480 | 0.30-0.67 | crash:2, logic_error:9, wrong_api:2 |
| overall | 81 | 26 | 0.321 | 0.23-0.43 | crash:16, format_error:1, logic_error:35, wrong_api:3 |

## Latency (client wall clock; request in -> last token out)

| metric | median | p95 | n |
|---|---|---|---|
| total (s) | 1.658 | 4.595 | 81 |
| TTFT (s) | 0.282 | 0.365 | 81 |
| router (ms) | n/a | n/a | 0 |
| generation (tok/s) | 62.9 | 66.8 | 81 |

First (cold) request total: 1.191 s. Request errors: 0.

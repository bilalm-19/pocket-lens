# Scoreboard

The one table to cite. Every row links to a run in `results/runs/`. Frozen `test` split unless marked `dev`.
All systems use the same base, prompts, sampling, seed and quantization.

## Quality (pass@1, with 95% CI)

| System | data-science | sql | shell | web | regression | overall |
|--------|--------------|-----|-------|-----|------------|---------|
| base | | | | | | |
| mixed (1 adapter, all data) | | | | | | |
| routed (per-domain adapters) | | | | | | |

## Latency (request in -> last token out, includes router)

| System | total median | total p95 | router ms | TTFT | tok/s | VRAM |
|--------|--------------|-----------|-----------|------|-------|------|
| base | | | n/a | | | |
| mixed | | | n/a | | | |
| routed | | | | | | |

Router accuracy (separate): _not measured yet_

Notes (including things that did not help):

# Scoreboard

The one table to cite. Generated from `results/runs/*/summary.json` by `pocket-lens scoreboard` (default: frozen `test`
split only). Only runs with the same eval hash are comparable. All systems use the same base, prompts, sampling, seed and
quantization. The systems being compared: `base` (untuned), `mixed` (one adapter on all data), `routed` (per-domain adapters).

<!-- BEGIN GENERATED -->
### Quality: pass@1 (Wilson 95% CI)

| run | system | split | eval hash | data-science | sql | shell | regression | overall |
|---|---|---|---|---|---|---|---|---|
| 20261126-215245-base-q4km | base | test | `cdfff237e564caca` | 36% (20-55) n=25 | 60% (41-77) n=25 | 56% (37-73) n=25 | 67% (30-90) n=6 | 52% (41-62) n=81 |
| 20261126-215716-base-q8 | base | test | `cdfff237e564caca` | 40% (23-59) n=25 | 56% (37-73) n=25 | 52% (34-70) n=25 | 33% (10-70) n=6 | 48% (38-59) n=81 |
| 20261126-220854-base-q4km-sysprompt | base+prompt | test | `cdfff237e564caca` | 48% (30-66) n=25 | 56% (37-73) n=25 | 48% (30-66) n=25 | 50% (19-81) n=6 | 51% (40-61) n=81 |
| 20261127-145156-mixed-v1-q4km | mixed | test | `cdfff237e564caca` | 28% (14-48) n=25 | 48% (30-66) n=25 | 16% (6-35) n=25 | 50% (19-81) n=6 | 32% (23-43) n=81 |

### Latency: request in -> last token out

| run | system | total median (s) | total p95 (s) | TTFT median (s) | router median (ms) | gen tok/s | first request (s) |
|---|---|---|---|---|---|---|---|
| 20261126-215245-base-q4km | base | 2.27 | 7.05 | 0.219 | - | 76.2 | 1.90 |
| 20261126-215716-base-q8 | base | 2.68 | 12.13 | 0.259 | - | 58.0 | 2.40 |
| 20261126-220854-base-q4km-sysprompt | base+prompt | 2.56 | 8.43 | 0.299 | - | 74.0 | 1.83 |
| 20261127-145156-mixed-v1-q4km | mixed | 1.66 | 4.60 | 0.282 | - | 62.9 | 1.19 |
<!-- END GENERATED -->

Router accuracy (separate): _not measured yet_

## Notes (including things that did not help)

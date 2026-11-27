# Tasks

Status: `todo` · `in-progress` · `blocked` · `done`. Only one task is `in-progress` at a time.
New tasks: copy `TEMPLATE.md` to `NNN-short-name.md` and add a row here.

| # | Task | Phase | Status | Model |
|---|------|-------|--------|-------|
| 001 | [Environment setup](001-env-setup.md) | 0 | done | Sonnet |
| 002 | [Eval harness (quality + latency)](002-eval-harness.md) | 2 | done | Sonnet for runner/scoring code; **Opus** for authoring + validating tasks, and for the pre-freeze audit |
| 003 | [Small candidate base + baseline](003-baseline.md) | 1, 3 | done | Sonnet |
| 004 | [Training data (per-domain + mixed)](004-training-data.md) | 4 | done | Sonnet (pipeline, dedupe, ChatGPT prompt packs) |
| 005 | [Mixed adapter (control)](005-mixed-adapter.md) | 5 | in-progress | Sonnet; Opus if training fails or behaves oddly |
| 006 | [Per-domain lenses: data-science, sql, shell](006-lenses.md) | 6 | in-progress | Sonnet; Opus for debugging |
| 007 | [Router + routed-system eval + shared session memory](007-router-and-routed-eval.md) | 7 | todo | Sonnet to build; **Opus** to interpret routed vs mixed (stats, honesty about noise) |
| 008 | Serving + single-prompt web UI (served locally, launched via desktop shortcut) + Continue integration | 8 | todo | Sonnet; Opus for llama.cpp per-request adapter issues |

## Model policy
- Default **Sonnet**: most work is scripted, checkable by running it, and cheap to redo.
- **Opus** where a subtle mistake silently corrupts results: writing and validating eval tasks, interpreting
  whether a gain is real, and stubborn debugging (training instability, Blackwell/Unsloth/llama.cpp problems).
- Escalate when stuck, not by default: if a Sonnet attempt fails twice on the same problem, switch up.

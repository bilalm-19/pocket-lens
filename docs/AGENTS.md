# Agent plan

Default: work in the main session, sequentially. Agents (subagents / extra sessions) start with no context and cost
usage, so use them only where listed below, and ask the user before spawning. Every brief must be self-contained:
the files/area, what "done" looks like, and the relevant rules from CLAUDE.md.

## Use agents here (worth the cost)
| Where | Setup |
|-------|-------|
| Task 002: eval authoring | One agent per domain (data-science, sql, shell), ~40 tasks each + fixtures + reference and broken solutions. One more agent builds the runner/scoring code against the agreed task format. Opus for authoring. |
| Task 002: pre-freeze audit | One fresh Opus agent that did NOT write the tasks checks tests, reference/broken solutions, and leniency. |
| Task 008 | One agent for the backend API, one for the UI, both working to a shared API spec file. |
| Task 004 research (optional) | One read-only agent per domain for dataset and licence lookup. |

## Do NOT parallelise
- Training (005/006): one 8 GB GPU, runs go one at a time. Agents may prepare configs/analysis meanwhile.
- Environment setup (001) and baseline (003): each step depends on the last.
- Router (007) may run on CPU while a lens trains on GPU; that is the only GPU/CPU overlap.

## Communication
- Agents coordinate through files (task schema, API spec, task files), not chat.
- Reports go back to the main session, which merges and decides. Reviewer feedback to authors goes via the main session so it is recorded.
- Only direct link allowed: UI and backend agents reading the same API spec.

## Separation (isolation)
- Eval authors and training-data work never see each other's files. Data-pipeline agents do not get `evals/` in scope; after the freeze `evals/` is read-only for everyone.
- Auditor is independent of the authors.
- Only a designated scoring step runs the `test` split; tuning work sees `dev` only.
- Generated code runs only in the sandbox runner, never in an agent's working folder.
- Parallel writers each get their own git worktree.

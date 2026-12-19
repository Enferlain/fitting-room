# Docs

Planning and task status live in `openspec/changes/` and beads (`bd`). Landed
progress is in `CHANGELOG.md`.

## Running the benchmark

| Doc | What it covers |
|---|---|
| [running.md](running.md) | Run configs, campaigns, seeds and environment variants, task checks |
| [trial-writes.md](trial-writes.md) | Disk-write checks before scaling a task or environment, with measurements |
| [harnesses.md](harnesses.md) | Per-harness notes: versions, protocols, toolkits, quirks |
| [spikes.md](spikes.md) | Findings from the early de-risking spikes (Harbor, GPU pinning, adapters) |

## Scores

| Doc | What it covers |
|---|---|
| [scoring.md](scoring.md) | `fr score` and `fr report`: measured dimensions and how to read the report |
| [judging.md](judging.md) | `fr judge`: swappable judge setups, guards, calibration, and the decisions still open |

## Tasks

| Doc | What it covers |
|---|---|
| [external-tasks/](external-tasks/README.md) | Tasks built on public upstream repositories: layout, commands, environments, coverage tags |
| [public-benchmarks.md](public-benchmarks.md) | Plan for running existing public benchmarks (Harbor registry) as a separate track |
| [fitting-room-external-task-research.md](fitting-room-external-task-research.md) | The external-task research report (corrected baseline, 20 November 2026) |
| [fitting-room-external-task-audit/](fitting-room-external-task-audit/work/external-task-research/README.md) | The full external-task audit: candidates, scores, contamination controls, probes |

Session-derived (personal) tasks are private and are not documented here. Their
authoring workflow is the `evals-from-sessions` skill in `.agents/skills/`.

## Research notes

Background notes from November 2026, kept for reference. Version-specific claims age
quickly.

| Note | Topic |
|---|---|
| [research/benchmarking-frameworks.md](research/benchmarking-frameworks.md) | Frameworks for benchmarking coding-agent CLIs in containers |
| [research/benchmarking-questions.md](research/benchmarking-questions.md) | Compiled answers on Harbor, sandboxes, adapters and local serving |
| [research/benchmarking-questions-raw.md](research/benchmarking-questions-raw.md) | The raw answers behind the compiled notes |
| [research/agent-personality-memory.md](research/agent-personality-memory.md) | Persona, personality and memory in agents, with experiment designs (fitting-room-kap.66) |

Private material (oracles, expected answers, hidden verifiers, session transcripts)
never goes in `docs/`. It lives in the gitignored `work/`.

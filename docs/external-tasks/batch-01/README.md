# Fitting Room first authoring batch

Each trial is one directory from the separate `trials` bundle. The research bank is frozen at C01–C48. This batch authorizes only the seven listed tasks. C06 pytest-xdist and C08 Ninja remain the next pair.

| Order | Task | Oracle | Alternative | No-op | Semantic near miss | Oracle grader median |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | C35 PyTorch custom op | 5/5 | Pass | Fail | Fail | 8.805 s |
| 2 | C02 tinygrad | 5/5 | Pass | Fail | Fail | 0.022 s |
| 3 | C45 LangGraph | 5/5 | Pass | Fail | Fail | 0.023 s |
| 4 | C37 pybind11 | 5/5 | Pass | Fail | Fail | 0.023 s |
| 5 | C04 Tokenizers | 5/5 | Pass | Fail | Fail | 3.069 s after 22.683 s cold build |
| 6 | C13 Meson | 5/5 | Pass | Fail | Fail | 0.830 s behavior |
| 7 | C48 Agents SDK | 5/5 | Pass | Fail | Fail | 0.024 s |

All use CPU. The tinygrad parallel and serial traces, LangGraph branches and approval ledger reproduced in five fresh fixture runs. pybind11 uses both a GIL-enabled and a free-threaded build of real CPython with a safe native probe. Its task is a review of a proposed cache. Tokenizers builds four native control variants and runs five fresh Python processes on the oracle build.

The C13 pristine control passes behavior and earns zero review credit. The historical patch replay leaves the two staged behaviors broken. A cache-wide disable fixes both symptoms but fails reuse. Other tasks use new contracts or new deterministic fixture investigations on pristine snapshots. Public implementation familiarity may aid diagnosis; the new contracts and observed ledgers are the benchmark-specific material.

## Run a trial or grade a submission

Extract the three deliverables under one working directory. The source archive creates `trials/`, the private archive creates `author/`, and runtime staging creates `runtime/`. Follow the runtime README to stage exact third-party dependencies. Launch only the selected candidate directory through the runtime launcher. Reports and captured expected results are never part of the trial mount.

On the private supervisor, `python author/grade.py CANDIDATE /path/to/submitted-trial` runs the appropriate behavior or claim grader. Claims are scored deterministically and separately, with no model judge. C13 emits code behavior and review scores separately. Standalone trial readmes contain the final task text. Each `author/Cxx/REPORT.md` links back to it and carries the environment, controls, timing and contamination details. Raw verification records have per-control results.

`runtime/environment.lock` records staged versions and content hashes. The archives carry the staged trial sources and grader/runner code. The system base, dependency wheels and toolchain binaries are independently staged inputs.

## Per-task reports

- [C02](C02.md) · ported as [`tasks/external/C02-tinygrad-cache-trace`](../../../tasks/external/C02-tinygrad-cache-trace/)
- [C04](C04.md) · ported as [`tasks/external/C04-tokenizers-matrix-dlpack`](../../../tasks/external/C04-tokenizers-matrix-dlpack/)
- [C13](C13.md) · ported as [`tasks/external/C13-meson-cmake-cache-review`](../../../tasks/external/C13-meson-cmake-cache-review/)
- [C35](C35.md) · ported as [`tasks/external/C35-pytorch-rowselect-op`](../../../tasks/external/C35-pytorch-rowselect-op/)
- [C37](C37.md) · ported as [`tasks/external/C37-pybind11-ownership-review`](../../../tasks/external/C37-pybind11-ownership-review/)
- [C45](C45.md) · ported as [`tasks/external/C45-langgraph-replay`](../../../tasks/external/C45-langgraph-replay/)
- [C48](C48.md) · ported as [`tasks/external/C48-agents-approval-ledger`](../../../tasks/external/C48-agents-approval-ledger/)

# C45 · LangGraph recovery and replay

External task from the 2026-11-20 audit, authored in batch 01 on 2026-11-21 and
validated there under Bubblewrap with CPython 3.12.14 (no-op rejected, oracle
5/5, alternative accepted, near miss rejected, upstream smoke passed). Ported to
Podman under external-task-track: the snapshot is the LangGraph package roots at
`01d7b9e1` plus the batch's visible files, with digests identical to the
batch-01 staging record. Grading is the batch's strict per-claim JSON check
against the expected answer; no candidate code is loaded. Earlier results count
as provenance only; the Podman validation is in this task's report.

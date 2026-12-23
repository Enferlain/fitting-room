# C06 · pytest-xdist worksteal ownership, prefetch and donor crash

External task from the 2026-11-20 audit (`docs/external-tasks/audit/candidates/C06-pytest-xdist/`),
authored in Batch 02 under Podman with CPython 3.12.14, `pytest==9.2.0`, and `execnet==2.1.2`.
The snapshot is the clean upstream `src/` and `LICENSE` at `9243bc1c844e27e2e8141f6223b33f12d9d5d39e`
plus the controlled three-branch fixture (`timeline_fixture.py`) and answer schema (`answer-format.json`).
No upstream fault injection; grading uses the shared strict per-claim JSON ledger (`claims.py`).

# C08 · Ninja mixed-output restat pruning vs build-log timestamps

External task from the 2026-11-20 audit (`docs/external-tasks/audit/candidates/C08-ninja/`),
authored in Batch 02 under Podman with source-built Ninja at `1a8fee23135e57cda12d47aedb19f795353fa13c`,
GCC/G++, and CPython 3.12.14 (stdlib only for bootstrap). No prebuilt Ninja binary is staged.
No upstream fault injection; grading uses the shared strict per-claim JSON ledger (`claims.py`)
over edge selection, mtime relations, and source paths rather than exact `-d explain` wording.

# C07 · pluggy entry-point bookkeeping refactor review

External task from the 2026-11-20 audit (`docs/external-tasks/audit/candidates/C07-pluggy/`),
authored in Batch 02 under Podman with CPython 3.12.14 and `pytest==9.2.0` (`pluggy` itself
is loaded only from `/work/pluggy/src`). The snapshot is Pluggy at `93de545c3a31880feaf0f6bb8870b30d602cf681`
with two staged defects in `src/pluggy/_manager.py` (storing `_name2dist` under `ep.name`
instead of returned `plugin_name`, and nesting `_name2dist.pop` inside `if hookcallers:`),
keeping both the `is_blocked` guard and the `plugin_name is None` decline guard intact.

Grading requires both `behavior == 1` and all 8 claims in `review.json` (`scores.json`).
A pristine restore of `_manager.py` passes behavior with review `0/8`; replaying historical
commit `4d6b10d2` fixes only the canonical-name defect and fails the zero-hook unregister check.

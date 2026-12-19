# C14 · Maturin · Document migration to a dedicated PGO training group

## Baseline research

**Source and date.** Maturin [#3310](https://github.com/PyO3/maturin/commit/3eb4addfb0f9c03c06969faf04459b8449f07bbc) · Oct 22.

**Area.** Docs and migration. **Size.** Medium. **Grading.** `checkable_answer`.

**C14 · PyO3/maturin** · Snapshot [`c909db16c9f0838d42d79e0058b82379d47f2986`](https://github.com/PyO3/maturin/commit/c909db16c9f0838d42d79e0058b82379d47f2986) (2026-11-16). Source event [feat: add configurable PGO dependency group (#3278) (#3310)](https://github.com/PyO3/maturin/commit/3eb4addfb0f9c03c06969faf04459b8449f07bbc) (2026-10-22). [`pgo.rs`](https://github.com/PyO3/maturin/blob/c909db16c9f0838d42d79e0058b82379d47f2986/src/pgo.rs#L213) · [`config.md`](https://github.com/PyO3/maturin/blob/c909db16c9f0838d42d79e0058b82379d47f2986/guide/src/config.md) · [`pyproject_toml.rs`](https://github.com/PyO3/maturin/blob/c909db16c9f0838d42d79e0058b82379d47f2986/src/pyproject_toml.rs) · [`pgo_check.py`](https://github.com/PyO3/maturin/blob/c909db16c9f0838d42d79e0058b82379d47f2986/test-crates/pyo3-mixed/pgo_check.py).

**Baseline setup.** Rust source, Python/uv/pip for probes.

**Audit disposition.** Drop from first authoring batch.

The existing configuration reference documents the default and a custom group. In `pgo.rs`, Maturin installs an instrumented wheel first, checks that the exact selected group exists, exports requirements via uv if detected, and otherwise uses pip's group option. Nonzero group export/install exit statuses shown in this path warn and continue; subprocess launch failures may propagate. [PGO change](https://github.com/PyO3/maturin/commit/3eb4addfb0f9c03c06969faf04459b8449f07bbc) · [implementation](https://github.com/PyO3/maturin/blob/c909db16c9f0838d42d79e0058b82379d47f2986/src/pgo.rs#L213) · [configuration guide](https://github.com/PyO3/maturin/blob/c909db16c9f0838d42d79e0058b82379d47f2986/guide/src/config.md) · [model/parser](https://github.com/PyO3/maturin/blob/c909db16c9f0838d42d79e0058b82379d47f2986/src/pyproject_toml.rs) · [existing fixture](https://github.com/PyO3/maturin/blob/c909db16c9f0838d42d79e0058b82379d47f2986/test-crates/pyo3-mixed/pgo_check.py)

| Realism | Verifiability | Transfer | Contamination resistance | Setup cost | Diversity |
| :---: | :---: | :---: | :---: | :---: | :---: |
| 3 | 4 | 3 | 3 | 2 | 2 |

Public event risk **high**. Proposed variant risk **medium**. Setup cost runs from 1 (light) to 5 (heavy).

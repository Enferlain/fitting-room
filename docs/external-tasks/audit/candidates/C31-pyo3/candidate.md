# C31 · pyo3

## Baseline research

**Source and date.** PyO3 [#5223](https://github.com/PyO3/pyo3/pull/5223), [once-lock code](https://github.com/PyO3/pyo3/blob/be9e428ab7573552c65aa9e7a7a0c6d14b06fd5d/src/sync/once_lock.rs#L74) · Nov 19 snapshot.

**Area.** Free-threading migration. **Size.** Large. **Grading.** `checkable_answer`.

**C31 · PyO3/pyo3** · Snapshot [`be9e428ab7573552c65aa9e7a7a0c6d14b06fd5d`](https://github.com/PyO3/pyo3/commit/be9e428ab7573552c65aa9e7a7a0c6d14b06fd5d) (2026-11-19). Public API history [add PyOnceLock](https://github.com/PyO3/pyo3/pull/5223). [`once_lock.rs`](https://github.com/PyO3/pyo3/blob/be9e428ab7573552c65aa9e7a7a0c6d14b06fd5d/src/sync/once_lock.rs#L74) · [`free-threading.md`](https://github.com/PyO3/pyo3/blob/be9e428ab7573552c65aa9e7a7a0c6d14b06fd5d/guide/src/free-threading.md) · [`migration.md`](https://github.com/PyO3/pyo3/blob/be9e428ab7573552c65aa9e7a7a0c6d14b06fd5d/guide/src/migration.md).

**Baseline setup.** Rust, regular and free-threaded CPython.

Blocking while attached and fallible initialization create different obligations. An extension migration review could check retries, single publication and lock composition.

Research lead retained from the baseline bank. A concrete task and variant have yet to be specified.

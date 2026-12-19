# C43 · Distinguish safe order propagation from a real sort requirement

**Repository.** apache/datafusion.

**Snapshot.** 2026-11-20 default-branch snapshot · [`dcaac3c02be561d15608cdc24833a7f388efad51`](https://github.com/apache/datafusion/commit/dcaac3c02be561d15608cdc24833a7f388efad51).

**Source.** Public #27547 propagates ordering for timezone-aware minute/finer truncation selected by the epoch-rounding path. Existing SQL logic test has a transition counterexample. [Public event](https://github.com/apache/datafusion/pull/27547).

**Category.** Rust data compiler and plan properties. **Design.** investigation. **Size.** Medium–large. **Grading.** `checkable_answer`.

**Source anchors.** [`date_trunc.rs`](https://github.com/apache/datafusion/blob/dcaac3c02be561d15608cdc24833a7f388efad51/datafusion/functions/src/datetime/date_trunc.rs) · [`timestamps.slt`](https://github.com/apache/datafusion/blob/dcaac3c02be561d15608cdc24833a7f388efad51/datafusion/sqllogictest/test_files/datetime/timestamps.slt) · [`sort_pushdown.rs`](https://github.com/apache/datafusion/blob/dcaac3c02be561d15608cdc24833a7f388efad51/datafusion/physical-optimizer/src/ensure_requirements/enforce_sorting/sort_pushdown.rs)

| Realism | Verifiability | Transfer | Contamination resistance | Setup cost | Diversity |
| :---: | :---: | :---: | :---: | :---: | :---: |
| 4 | 4 | 4 | 4 | 4 | 4 |

Public event risk **high**. Proposed variant risk **medium**. Setup cost runs from 1 (light) to 5 (heavy).

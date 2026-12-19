# C42 · Trace nested memory-to-SSA promotion through branch interfaces

**Repository.** pliron-org/pliron.

**Snapshot.** 2026-11-13 default-branch snapshot · [`d576e31300bd00fe16b7b8c93261857d777680f9`](https://github.com/pliron-org/pliron/commit/d576e31300bd00fe16b7b8c93261857d777680f9).

**Source.** Public nested-region promotion extension #320, an explicit region-interface contract for carries and receivers. [Public event](https://github.com/pliron-org/pliron/pull/320).

**Category.** Rust compiler lowering and ownership. **Design.** investigation. **Size.** Medium–large. **Grading.** `checkable_answer`.

**Source anchors.** [`mem2reg.rs`](https://github.com/pliron-org/pliron/blob/d576e31300bd00fe16b7b8c93261857d777680f9/src/opts/mem2reg.rs) · [`mem2reg.rs`](https://github.com/pliron-org/pliron/blob/d576e31300bd00fe16b7b8c93261857d777680f9/tests/opts/mem2reg.rs) · [`dominance.rs`](https://github.com/pliron-org/pliron/blob/d576e31300bd00fe16b7b8c93261857d777680f9/src/graph/dominance.rs) · [`Cargo.toml`](https://github.com/pliron-org/pliron/blob/d576e31300bd00fe16b7b8c93261857d777680f9/pliron-llvm/Cargo.toml)

| Realism | Verifiability | Transfer | Contamination resistance | Setup cost | Diversity |
| :---: | :---: | :---: | :---: | :---: | :---: |
| 5 | 4 | 5 | 5 | 4 | 5 |

Public event risk **high**. Proposed variant risk **low**. Setup cost runs from 1 (light) to 5 (heavy).

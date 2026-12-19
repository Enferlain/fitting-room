# C01 · xDSL · Erasing an operation must retire its queued subtree

## Baseline research

**Source and date.** xDSL [use refactor](https://github.com/xdslproject/xdsl/commit/2c096c6e585a3330c2c6634fe4f7c8ad98b20b2b), [walker](https://github.com/xdslproject/xdsl/blob/a7eb17c19b273b5dd3d2ffcc770413a1dded06af/xdsl/pattern_rewriter.py#L697) · Nov 18–19.

**Area.** IR correctness. **Size.** Medium. **Grading.** `new_test`.

**C01 · xdslproject/xdsl** · Snapshot [`a7eb17c19b273b5dd3d2ffcc770413a1dded06af`](https://github.com/xdslproject/xdsl/commit/a7eb17c19b273b5dd3d2ffcc770413a1dded06af) (2026-11-19). Source event [core: add Operand and Successor Use subclasses (#6756)](https://github.com/xdslproject/xdsl/commit/2c096c6e585a3330c2c6634fe4f7c8ad98b20b2b) (2026-11-18). [`pattern_rewriter.py`](https://github.com/xdslproject/xdsl/blob/a7eb17c19b273b5dd3d2ffcc770413a1dded06af/xdsl/pattern_rewriter.py#L697) · [`core.py`](https://github.com/xdslproject/xdsl/blob/a7eb17c19b273b5dd3d2ffcc770413a1dded06af/xdsl/ir/core.py).

**Baseline setup.** Python.

**Audit disposition.** Reserve as a restore-control calibration.

`PatternRewriter.erase` invokes removal listeners before actual detachment. `PatternRewriteWalker` prepopulates a stack, removes pending descendants at removal time, and controls insertion/revisit separately with `apply_recursively`. The public `Use` refactor changed access to use lists near this code. It did not introduce the proposed regression. [Use refactor](https://github.com/xdslproject/xdsl/commit/2c096c6e585a3330c2c6634fe4f7c8ad98b20b2b) · [walker and listeners](https://github.com/xdslproject/xdsl/blob/a7eb17c19b273b5dd3d2ffcc770413a1dded06af/xdsl/pattern_rewriter.py#L697) · [IR operations](https://github.com/xdslproject/xdsl/blob/a7eb17c19b273b5dd3d2ffcc770413a1dded06af/xdsl/ir/core.py)

| Realism | Verifiability | Transfer | Contamination resistance | Setup cost | Diversity |
| :---: | :---: | :---: | :---: | :---: | :---: |
| 4 | 5 | 4 | 2 | 1 | 3 |

Public event risk **medium**. Proposed variant risk **high**. Setup cost runs from 1 (light) to 5 (heavy).

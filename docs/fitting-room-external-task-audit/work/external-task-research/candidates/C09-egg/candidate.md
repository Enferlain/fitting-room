# C09 · egg · Design a pausable optimizer session

## Baseline research

**Source and date.** egg [borrowed rewrites](https://github.com/egraphs-good/egg/commit/ada51f472e242dbd8fcb844102457f322cc855d7), [runner](https://github.com/egraphs-good/egg/blob/73975c9819efb4af2f3c6c1b44fa53f8c5742574/src/run.rs#L526) · Apr 9 / Sep 28 snapshot.

**Area.** Compiler architecture. **Size.** Large. **Grading.** `checkable_answer`.

**C09 · egraphs-good/egg** · Snapshot [`73975c9819efb4af2f3c6c1b44fa53f8c5742574`](https://github.com/egraphs-good/egg/commit/73975c9819efb4af2f3c6c1b44fa53f8c5742574) (2026-09-28). Source event [feat: add RewriteBase<'a, L, N> to relax 'static bound on Rewrite (#365)](https://github.com/egraphs-good/egg/commit/ada51f472e242dbd8fcb844102457f322cc855d7) (2026-04-09). [`run.rs`](https://github.com/egraphs-good/egg/blob/73975c9819efb4af2f3c6c1b44fa53f8c5742574/src/run.rs#L526) · [`egraph.rs`](https://github.com/egraphs-good/egg/blob/73975c9819efb4af2f3c6c1b44fa53f8c5742574/src/egraph.rs) · [`rewrite.rs`](https://github.com/egraphs-good/egg/blob/73975c9819efb4af2f3c6c1b44fa53f8c5742574/src/rewrite.rs).

**Baseline setup.** Rust.

**Audit disposition.** Keep as a Rust design candidate.

`Runner::run` rebuilds before the loop. Within an iteration it runs hooks, searches, applies, and rebuilds before gathering iteration data. `EGraph::rebuild` handles pending congruence repair and metadata propagation. Runner-owned scheduler state, hooks, budgets and history participate in behavior. Borrowable rewrites in nearby history make the lifetime issue concrete. [runner](https://github.com/egraphs-good/egg/blob/73975c9819efb4af2f3c6c1b44fa53f8c5742574/src/run.rs#L526) · [e-graph](https://github.com/egraphs-good/egg/blob/73975c9819efb4af2f3c6c1b44fa53f8c5742574/src/egraph.rs) · [rewrite representation](https://github.com/egraphs-good/egg/blob/73975c9819efb4af2f3c6c1b44fa53f8c5742574/src/rewrite.rs) · [borrowed rewrite work](https://github.com/egraphs-good/egg/commit/ada51f472e242dbd8fcb844102457f322cc855d7) · [rebuild contract](https://egraphs-good.github.io/egg/egg/struct.EGraph.html#method.rebuild)

| Realism | Verifiability | Transfer | Contamination resistance | Setup cost | Diversity |
| :---: | :---: | :---: | :---: | :---: | :---: |
| 5 | 4 | 5 | 5 | 2 | 5 |

Public event risk **medium**. Proposed variant risk **low**. Setup cost runs from 1 (light) to 5 (heavy).

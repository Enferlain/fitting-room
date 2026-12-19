# C09 · Author only

## Design and grading material

- **Contamination.** Low. A model can recall lazy rebuilding from egg's paper and tutorial. The requested durable semantics, counterexample and runner-owned state still need code evidence.
- **Private transformation.** Keep upstream. Provide a fictional maintainership proposal covering two use cases: pause/resume in the same process and durable restart. Require equivalence of the extracted value for a deterministic run within a fixed iteration budget. Ask the author to define separately whether scheduler timing, hook effects and iteration reports are part of the contract. Supply a small case where a child union only induces parent congruence after rebuild.
- **Hidden rubric · `checkable_answer`.** Require a clean publication boundary, valid root IDs, treatment of analysis queues/data and explanations, restoration or explicit exclusion of scheduler and hook state, and a limit convention for iterations and elapsed time. Require a counterexample in which an e-graph-only snapshot loses something observable under the chosen contract. Accept multiple architectures if each states what is preserved and has a bounded, testable migration.
- **Value and difficulty.** Large. The solver must identify ownership and checkpoint semantics before promising a serialization feature. The evidence anchors can be graded mechanically before judging the trade-off analysis.

This proposal uses clean source or a new contract. No upstream regression injection is specified.

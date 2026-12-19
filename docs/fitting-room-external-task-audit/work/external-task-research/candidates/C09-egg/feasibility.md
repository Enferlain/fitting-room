# C09 feasibility

**Canonical setup.** Linux with pinned Rust stable; egg's ordinary features and a deterministic custom analysis/scheduler fixture. Optional ILP solver excluded from this design.

**Baseline slice.** `cargo test --lib`. 22 passed

**Audit observation.** The real library probe found parent classes unequal after a child union but before rebuild, equal afterwards. Rebuilding is a publication boundary for this check. Reconstructing a Runner with a cloned e-graph retained a manually tracked root's extraction but the new runner had zero registered roots and did not run the old external hook. With dependent rules the cost-one goal was reached after two iterations, while one iteration retained a cost-two expression; avoid grading which tied cost-two root wins. Treat custom analysis, explanation state, hook state, scheduler backoff, elapsed-time/iteration budget and deterministic context as separate contract decisions. A clone is evidence about graph/runner ownership, not a demonstration that serialization persists graphs or restores hooks.

[Probe log](../../evidence/c09.log). See [probe commands](../../evidence/README.md).

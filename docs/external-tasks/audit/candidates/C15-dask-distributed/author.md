# C15 · Author only

## Design and grading material

- **Contamination.** Low. The public patch explains one sync interleaving. It gives no async coverage or freshness contract for the supplied multi-writer timeline.
- **Private transformation.** Preserve the sync fix. Provide a case where a slow periodic summary overlaps a request for all workers, then inject an intervening worker change into the timeline. Ask for compatible coverage and freshness semantics rather than for a specific cache implementation.
- **Hidden rubric · `checkable_answer`.** Grade identification of all cache writers, count semantics (`0`, positive `n_workers`, `-1`), sync versus async call paths and failure behavior of refresh. Require a precise rule for stale or narrower responses and behavior when the cluster changes within a polling interval, plus three controlled tests. Accept a direct explicitly awaitable RPC or separated caches with a clear ordering/coverage policy. Treat fetch completion or local sequence as local ordering unless a real server epoch is provided.
- **Value and difficulty.** Large. It probes API compatibility and how code makes meaning out of asynchronous results. It is a viable alternate to C09 for a runtime-focused form.

This proposal uses clean source or a new contract. No upstream regression injection is specified.

# C01 · Author only

## Design and grading material

- **Contamination.** Medium. Public source exposes the correct subtree purge and a code-aware model may recall it. The adjacent use-list patch has no effect on this failure. Test exact upstream restoration as an open-web control if lookup is permitted.
- **Private transformation.** On the pinned modern snapshot, simplify the removal bookkeeping to retire only the reported owner. Keep the listener timing, operand revisit heuristic and core IR intact. This models a refactor that mistakes a removal notification for a leaf event. The nested shape and replacement arm should be authored independently of the public `Use` changes.
- **Hidden verifier · `new_test`.** Record pattern visits for two-level nesting with an unaffected sibling, using both erasure and replacement. Force parent-first scheduling so pending descendants exist. Assert that discarded descendants are never processed, the sibling and valid new operations still follow configured traversal, and final IR verifies. Exercise recursive and one-pass modes on fixtures that give each mode meaningful assertions. Test an owner with multiple blocks to reject a single-block fix.
- **Value and difficulty.** Medium. The problem sits between IR ownership and callback-driven scheduling. A good patch makes removal invalidate the queued region before ownership information disappears and preserves separate revisit behavior. A full reachability scan before every visit should fail an operation-count guard only if pilot measurements show it is materially expensive.

## Restore and contamination controls

- **Mutated base.** Yes, pin of public default branch in baseline
- **Pristine restoration.** Yes, for observable fix; a requested regression test remains work
- **Historical public patch.** No, Use-list refactor is orthogonal
- **Semantic near-miss.** Retire owner and only immediate children: fails grandchild/multiblock case

These are predictions about the authoring design. Run the controls after constructing the variant.

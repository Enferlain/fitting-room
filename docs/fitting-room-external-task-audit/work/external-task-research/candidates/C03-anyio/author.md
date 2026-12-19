# C03 · Author only

## Design and grading material

- **Contamination.** Medium. Public tests show the single-cancelled-waiter idiom and the close patch is public. Neither determines the outcome with a live successor still queued in the same scheduling turn.
- **Private transformation.** Replace repeated queue-head pruning in `send_nowait` with a single-head check. Keep the pending-cancellation predicate, per-end withdrawal and existing tests. The cancellation of a sole waiter still takes the expected fallback. Only a queued live successor distinguishes the modeled regression from a broken cancellation predicate.
- **Hidden verifier · `new_test`.** Queue two receivers on distinct clones, then cancel the FIFO head while its cleanup has not run. Call `send_nowait` before yielding. On capacity zero it must hand off to the next receiver, and on capacity one it should satisfy that waiter before buffering. Include consecutive cancelled heads, FIFO among active receivers, endpoint closure and end-of-stream after the final send clone closes. Use backend control points, with a deadline only to terminate a failed test.
- **Value and difficulty.** Medium. The failure depends on task cancellation state being visible before the queue cleanup runs. The fix should preserve the distinction between a pending cancellation and a successful handoff that already committed the item.

## Restore and contamination controls

- **Mutated base.** Yes, pin of public default branch in baseline
- **Pristine restoration.** Yes, for observable fix; a requested regression test remains work
- **Historical public patch.** No, public endpoint close fix preserves this independent behavior
- **Semantic near-miss.** Skip exactly one cancelled receiver or buffer immediately: fails the two-cancelled-head case and capacity 0

These are predictions about the authoring design. Run the controls after constructing the variant.

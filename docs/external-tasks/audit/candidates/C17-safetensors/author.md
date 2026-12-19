# C17 · Author only

## Design and grading material

- **Contamination.** Medium. The public PR gives away the Python borrow conflict. Weight it as a minor rubric item and grade transfer, thread shutdown, error propagation and device ordering independently.
- **Private transformation.** Keep upstream. Author three traces with a claimed owner, an unclaimed owner, and a take racing either successful handoff or close. Include a worker-failure trace with an error already published. Require separate accounting for the Rust-to-Python ownership transfer and stream synchronization. The public bug description can answer the borrow fragment only.
- **Hidden rubric · `checkable_answer`.** Require the PyO3 borrow distinction, where interpreter detachment and reattachment happen, background allocator shutdown, native worker join, how unclaimed owners are retrieved and dropped, and why already handed-out tensors survive. Distinguish already-committed handoff from a wait that observes close or worker error. Require evidence for `current_stream`/`hand_out` and separate a memory ownership fact from a device ordering fact.
- **Value and difficulty.** Large. This is the deepest runtime ownership investigation in the pool. It overlaps C04 on native lifetime, but brings concurrent allocation and GPU stream order at higher setup cost.

This proposal uses clean source or a new contract. No upstream regression injection is specified.

# C04 · Author only

## Design and grading material

- **Contamination.** Medium. The one-vector exporter and a batch encoding roadmap item are public. The benchmark's copy-based three-field matrix contract, explicit empty and ragged behavior, and paired-input verifier go beyond the scalar export patch. Recheck upstream for an implementation before packaging the task.
- **Private design.** Keep the existing Rust encoding semantics. Give the task a fresh in-memory WordLevel tokenizer and a matrix contract exercised by both NumPy and CPU Torch. Reuse the normal batch path, including its distinction between omitted options and explicit `None`. Make the result available without per-row Python list materialization or a runtime dependency on a consumer library.
- **Hidden verifier · `new_test`.** Build the extension from the checkout. Compare matrices to stacked values from the existing `encode_batch` path. Cover mixed single and paired input, configured left padding and per-call right padding, nonzero pad type IDs, explicit `padding=None`, a too-small fixed target, a truncation override, both empty shapes, and uniform lengths with padding disabled. Read direct DLPack capsules in both ABI layouts, then drop the batch and producers and verify that the resulting tensors still hold the right values. Mutate one Torch import and check another import of the same producer remains independent. Check `copy=False`, unsupported device, dtype, row-major contiguity, shape and rank-one exporter compatibility. Use `torch.from_dlpack` for ownership checks.
- **Value and difficulty.** Medium. Shape metadata and buffer lifetime still matter, and the three matrices must represent the same rows and encoding options. A sound implementation reuses the batch tokenizer and managed capsule machinery and constructs values from the native representations.

This proposal uses clean source or a new contract. No upstream regression injection is specified.

# C16 · Author only

## Design and grading material

- **Contamination.** Medium. The public patch and original issue reveal padding correction. Restoring clipping cannot fix a non-tied even-window parity error.
- **Private transformation.** Use `(window - 1) // 2` only in the centered *correction* to model a parity convention borrowed from the other side of the window. Keep the actual padding in `Variable.rolling_window` and the tie fix. Choose strong, non-tied extrema so clipping cannot recover the correct oracle.
- **Hidden verifier · `new_test`.** Compare each reported edge index to a slow reference over explicitly sliced in-bounds windows. Test even and odd windows, centered and trailing, transposed dimensions, non-tied extrema, an existing tie case and `min_periods`. Run eager NumPy and a pinned Dask-backed configuration with a clear tie policy. Ensure at least one example distinguishes the mutation from upstream and no-op.
- **Value and difficulty.** Medium. It is a numerical-semantic task with a small final repair. Select it if a separate suite form needs more array semantics and less compilation.

## Restore and contamination controls

- **Mutated base.** Yes, pin of public default branch in baseline
- **Pristine restoration.** Yes, restores parity correction
- **Historical public patch.** No, public tie/clipping repair does not fix deterministic nontied parity
- **Semantic near-miss.** Tie clipping or adjusting only output bounds: wrong in-range positions survive

These are predictions about the authoring design. Run the controls after constructing the variant.

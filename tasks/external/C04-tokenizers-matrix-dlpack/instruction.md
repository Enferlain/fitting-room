<!-- external task C04; the statement is visible/TASK.md in the trial -->
# Export tokenizer batches to tensor libraries

Extend `CompiledTokenizer` with `encode_batch_dlpack(inputs, **options)`. Accept the same inputs and keyword options as `encode_batch` and use the same defaults, including the distinction between omitted padding or truncation and explicitly passing `None`.

Return a batch with `ids_dlpack`, `type_ids_dlpack`, and `attention_mask_dlpack`. Each producer must export a contiguous CPU int64 matrix in input order with the values from `encode_batch`. Raise `ValueError` for ragged rows. An empty input batch has shape `(0, 0)`. N empty results have shape `(N, 0)`. Preserve the existing DLPack ABI selection, copy and device behavior, and give independent storage to each export. A consumer may retain its tensor after deleting the producer. Keep the existing rank-one exports compatible. Build the buffers in Rust without depending on NumPy or PyTorch at runtime.

Run `bash build-local.sh` to build and load the extension from this trial checkout.

The repository is in your working directory.

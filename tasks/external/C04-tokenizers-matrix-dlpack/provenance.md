# C04 · Tokenizers matrix DLPack export

External task from the 2026-11-20 audit, authored in batch 01 on 2026-11-21 and
validated there under Bubblewrap with Rust 1.100.0, GCC 14.2.0, CPython 3.12.14,
PyTorch 2.15.0+cpu and NumPy 2.5.5 (no-op rejected, oracle 5/5 with one cold
build, alternative accepted, near miss rejected on a batch of empty rows, upstream
smoke passed). The snapshot is Tokenizers at `d9106448` (the bindings files and the
Rust crate they build) plus the batch's visible files, with digests identical to the
batch-01 staging record; `tokenizers/LICENSE` is a regular copy, as staged, of an
upstream symlink. The 154 locked crates are vendored into the store at
`/toolchain/vendor`, which the task's `.cargo/config.toml` names.

The verifier builds the extension with the original `build-local.sh` (a cold build
inside the trial), then imports only that build and checks both DLPack ABIs, NumPy,
empty and ragged batches, padding, type IDs, truncation, dtype, device, copies and
independent storage.

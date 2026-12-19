# C04 · Tokenizers · Export rectangular encoded batches through DLPack

## Baseline research

**Source and date.** Tokenizers [#2709](https://github.com/huggingface/tokenizers/commit/2b11b806138807bd7a1cc5fa15c7d92a31ed8733) · Nov 19.

**Area.** Python/Rust ABI. **Size.** Medium. **Grading.** `new_test`.

**C04 · huggingface/tokenizers** · Snapshot [`d9106448613a8b19cc6d1ad4212daed34bf2d95f`](https://github.com/huggingface/tokenizers/commit/d9106448613a8b19cc6d1ad4212daed34bf2d95f) (2026-11-20). Source event [feat(python): remove `numpy` dependency, implement `__dlpack__` (#2709)](https://github.com/huggingface/tokenizers/commit/2b11b806138807bd7a1cc5fa15c7d92a31ed8733) (2026-11-19). [`dlpack.rs`](https://github.com/huggingface/tokenizers/blob/d9106448613a8b19cc6d1ad4212daed34bf2d95f/bindings/python/src/dlpack.rs#L71) · [`encoding.rs`](https://github.com/huggingface/tokenizers/blob/d9106448613a8b19cc6d1ad4212daed34bf2d95f/bindings/python/src/encoding.rs) · [`test_encoding.py`](https://github.com/huggingface/tokenizers/blob/d9106448613a8b19cc6d1ad4212daed34bf2d95f/bindings/python/tests/test_encoding.py) · [`tokenizers.pyi`](https://github.com/huggingface/tokenizers/blob/d9106448613a8b19cc6d1ad4212daed34bf2d95f/bindings/python/python/tokenizers/tokenizers.pyi).

**Baseline setup.** Rust, PyO3, NumPy.

**Audit disposition.** Promote the corrected batch DLPack feature.

The existing exporter creates a fresh int64 allocation per call and supports legacy and versioned capsules. The native batch path finishes results in input order, then applies padding. The core stores absent type IDs and attention masks compactly, with logical defaults 0 and 1 respectively. Fixed padding leaves sequences longer than its target intact, so an explicit padding option can still produce a ragged batch. The original draft's `Encoding.offsets` oracle was absent at the pinned revision. The v1 pipeline drops token offsets, and restoring alignment tracking is a separate upstream roadmap item. [DLPack change](https://github.com/huggingface/tokenizers/commit/2b11b806138807bd7a1cc5fa15c7d92a31ed8733) · [exporter](https://github.com/huggingface/tokenizers/blob/d9106448613a8b19cc6d1ad4212daed34bf2d95f/bindings/python/src/dlpack.rs#L71) · [Python encoding](https://github.com/huggingface/tokenizers/blob/d9106448613a8b19cc6d1ad4212daed34bf2d95f/bindings/python/src/encoding.rs) · [batch binding](https://github.com/huggingface/tokenizers/blob/d9106448613a8b19cc6d1ad4212daed34bf2d95f/bindings/python/src/compiled.rs#L172-L215) · [core encoding](https://github.com/huggingface/tokenizers/blob/d9106448613a8b19cc6d1ad4212daed34bf2d95f/tokenizers/tk-encode/src/tokenizer/pipeline/mod.rs#L463-L489) · [padding](https://github.com/huggingface/tokenizers/blob/d9106448613a8b19cc6d1ad4212daed34bf2d95f/tokenizers/tk-encode/src/utils/padding.rs#L51-L80) · [roadmap](https://github.com/huggingface/tokenizers/blob/d9106448613a8b19cc6d1ad4212daed34bf2d95f/README.md#L87-L114)

| Realism | Verifiability | Transfer | Contamination resistance | Setup cost | Diversity |
| :---: | :---: | :---: | :---: | :---: | :---: |
| 5 | 5 | 5 | 4 | 3 | 5 |

Public event risk **high**. Proposed variant risk **medium**. Setup cost runs from 1 (light) to 5 (heavy).

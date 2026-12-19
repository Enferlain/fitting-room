# C36 · Attribute a CPU compile burst and generated-code boundary

**Repository.** pytorch/pytorch.

**Snapshot.** PyTorch 2.15.0+cpu wheel's exact source commit · [`d0f2af8b66b20da4baa50644c0cd3f887a2eae2e`](https://github.com/pytorch/pytorch/commit/d0f2af8b66b20da4baa50644c0cd3f887a2eae2e).

**Source.** Public automatic dynamic shapes docs and Inductor debug-trace test. The task supplies an independent call/shape sequence.

**Category.** Inductor lowering and diagnostics. **Design.** investigation. **Size.** Medium. **Grading.** `checkable_answer`.

**Source anchors.** [`test_debug_trace.py`](https://github.com/pytorch/pytorch/blob/d0f2af8b66b20da4baa50644c0cd3f887a2eae2e/test/inductor/test_debug_trace.py) · [`compile_fx.py`](https://github.com/pytorch/pytorch/blob/d0f2af8b66b20da4baa50644c0cd3f887a2eae2e/torch/_inductor/compile_fx.py) · [`config.py`](https://github.com/pytorch/pytorch/blob/d0f2af8b66b20da4baa50644c0cd3f887a2eae2e/torch/_dynamo/config.py) · [`cpp.py`](https://github.com/pytorch/pytorch/blob/d0f2af8b66b20da4baa50644c0cd3f887a2eae2e/torch/_inductor/codegen/cpp.py)

| Realism | Verifiability | Transfer | Contamination resistance | Setup cost | Diversity |
| :---: | :---: | :---: | :---: | :---: | :---: |
| 5 | 5 | 5 | 5 | 2 | 5 |

Public event risk **medium**. Proposed variant risk **low**. Setup cost runs from 1 (light) to 5 (heavy).

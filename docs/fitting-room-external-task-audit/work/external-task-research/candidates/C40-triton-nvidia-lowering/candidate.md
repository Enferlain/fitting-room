# C40 · Follow a masked tail reduction from Triton IR to sm86

**Repository.** triton-lang/triton.

**Snapshot.** 2026-08-28 v3.8.0 release, matching the installed wheel · [`c01b6774b1865984607d89d89d3a10833de92037`](https://github.com/triton-lang/triton/commit/c01b6774b1865984607d89d89d3a10833de92037).

**Source.** NVIDIA backend stage registration and public masked-load/reduction APIs. Maintained release wheel chosen to pin the offline path.

**Category.** NVIDIA lowering and semantic audit. **Design.** investigation and design review. **Size.** Medium. **Grading.** `checkable_answer`.

**Source anchors.** [`compiler.py`](https://github.com/triton-lang/triton/blob/c01b6774b1865984607d89d89d3a10833de92037/third_party/nvidia/backend/compiler.py) · [`compiler.py`](https://github.com/triton-lang/triton/blob/c01b6774b1865984607d89d89d3a10833de92037/python/triton/compiler/compiler.py) · [`core.py`](https://github.com/triton-lang/triton/blob/c01b6774b1865984607d89d89d3a10833de92037/python/triton/language/core.py) · [`02-fused-softmax.py`](https://github.com/triton-lang/triton/blob/c01b6774b1865984607d89d89d3a10833de92037/python/tutorials/02-fused-softmax.py)

| Realism | Verifiability | Transfer | Contamination resistance | Setup cost | Diversity |
| :---: | :---: | :---: | :---: | :---: | :---: |
| 5 | 4 | 5 | 4 | 3 | 5 |

Public event risk **medium**. Proposed variant risk **low**. Setup cost runs from 1 (light) to 5 (heavy).

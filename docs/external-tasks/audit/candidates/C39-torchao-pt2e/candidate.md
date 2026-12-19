# C39 · Trace quantized linear graph normalization across export boundaries

**Repository.** pytorch/ao.

**Snapshot.** 2026-11-18 default-branch snapshot · [`a791dcb26432500f99d40271c81ee8e2753cf99a`](https://github.com/pytorch/ao/commit/a791dcb26432500f99d40271c81ee8e2753cf99a).

**Source.** Public #5101 aligned affine observer targets with exported FX overloads and updated folding/metadata consumers. [Public event](https://github.com/pytorch/ao/pull/5101).

**Category.** Quantization and compiler/runtime interop. **Design.** investigation. **Size.** Medium–large. **Grading.** `checkable_answer`.

**Source anchors.** [`observer.py`](https://github.com/pytorch/ao/blob/a791dcb26432500f99d40271c81ee8e2753cf99a/torchao/quantization/pt2e/observer.py) · [`reference_representation_rewrite.py`](https://github.com/pytorch/ao/blob/a791dcb26432500f99d40271c81ee8e2753cf99a/torchao/quantization/pt2e/reference_representation_rewrite.py) · [`constant_fold.py`](https://github.com/pytorch/ao/blob/a791dcb26432500f99d40271c81ee8e2753cf99a/torchao/quantization/pt2e/constant_fold.py) · [`test_representation.py`](https://github.com/pytorch/ao/blob/a791dcb26432500f99d40271c81ee8e2753cf99a/test/quantization/pt2e/test_representation.py)

| Realism | Verifiability | Transfer | Contamination resistance | Setup cost | Diversity |
| :---: | :---: | :---: | :---: | :---: | :---: |
| 5 | 4 | 5 | 4 | 3 | 5 |

Public event risk **high**. Proposed variant risk **medium**. Setup cost runs from 1 (light) to 5 (heavy).

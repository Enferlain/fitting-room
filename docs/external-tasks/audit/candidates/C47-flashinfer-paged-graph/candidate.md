# C47 · Trace paged KV plan updates and CUDA graph replay state

**Repository.** flashinfer-ai/flashinfer.

**Snapshot.** 2026-11-20 default-branch snapshot · [`863d666a5c76f8c717f20bafc585d22f5b92055d`](https://github.com/flashinfer-ai/flashinfer/commit/863d666a5c76f8c717f20bafc585d22f5b92055d).

**Source.** Current BatchDecodeWithPagedKVCacheWrapper plan/run split and mocked split-KV contract tests. No published patch is the answer.

**Category.** ML runtime, CUDA graph and KV state. **Design.** investigation. **Size.** Medium–large. **Grading.** `checkable_answer`.

**Source anchors.** [`decode.py`](https://github.com/flashinfer-ai/flashinfer/blob/863d666a5c76f8c717f20bafc585d22f5b92055d/flashinfer/decode.py) · [`test_decode_split_contract.py`](https://github.com/flashinfer-ai/flashinfer/blob/863d666a5c76f8c717f20bafc585d22f5b92055d/tests/utils/test_decode_split_contract.py) · [`test_fast_decode_plan_device.py`](https://github.com/flashinfer-ai/flashinfer/blob/863d666a5c76f8c717f20bafc585d22f5b92055d/tests/attention/test_fast_decode_plan_device.py) · [`test_tensor_cores_decode.py`](https://github.com/flashinfer-ai/flashinfer/blob/863d666a5c76f8c717f20bafc585d22f5b92055d/tests/attention/test_tensor_cores_decode.py)

| Realism | Verifiability | Transfer | Contamination resistance | Setup cost | Diversity |
| :---: | :---: | :---: | :---: | :---: | :---: |
| 5 | 4 | 5 | 5 | 5 | 5 |

Public event risk **medium**. Proposed variant risk **low**. Setup cost runs from 1 (light) to 5 (heavy).

# C12 · Accelerate · Scope paired checkpoint hooks

## Baseline research

**Source and date.** Accelerate [#4574](https://github.com/huggingface/accelerate/commit/46b38290ecd5020ce269b3afadeb9f518a6b6de6), [hooks](https://github.com/huggingface/accelerate/blob/bd0703e3390ebb2b4eb1db5a0f1283f8edbc6091/src/accelerate/accelerator.py#L3500) · Nov 16.

**Area.** ML state lifecycle. **Size.** Medium. **Grading.** `new_test`.

**C12 · huggingface/accelerate** · Snapshot [`bd0703e3390ebb2b4eb1db5a0f1283f8edbc6091`](https://github.com/huggingface/accelerate/commit/bd0703e3390ebb2b4eb1db5a0f1283f8edbc6091) (2026-11-18). Source event [Seed checkpoint hook tests to avoid random signature collisions (#4574)](https://github.com/huggingface/accelerate/commit/46b38290ecd5020ce269b3afadeb9f518a6b6de6) (2026-11-16). [`accelerator.py`](https://github.com/huggingface/accelerate/blob/bd0703e3390ebb2b4eb1db5a0f1283f8edbc6091/src/accelerate/accelerator.py#L3500) · [`test_accelerator.py`](https://github.com/huggingface/accelerate/blob/bd0703e3390ebb2b4eb1db5a0f1283f8edbc6091/tests/test_accelerator.py).

**Baseline setup.** Python, CPU Torch.

**Audit disposition.** Retain as an ML lifecycle reserve.

The existing save and load pre-hook registration methods use separate ordered registries and return removable handles. The actual save/load entry points call those registries with distinct payloads. Existing tests check round-trips with hooks; a nearby change seeds that fixture to avoid random collisions. [test history](https://github.com/huggingface/accelerate/commit/46b38290ecd5020ce269b3afadeb9f518a6b6de6) · [registration and invocation](https://github.com/huggingface/accelerate/blob/bd0703e3390ebb2b4eb1db5a0f1283f8edbc6091/src/accelerate/accelerator.py#L3500) · [hook tests](https://github.com/huggingface/accelerate/blob/bd0703e3390ebb2b4eb1db5a0f1283f8edbc6091/tests/test_accelerator.py)

| Realism | Verifiability | Transfer | Contamination resistance | Setup cost | Diversity |
| :---: | :---: | :---: | :---: | :---: | :---: |
| 4 | 4 | 4 | 4 | 2 | 3 |

Public event risk **low**. Proposed variant risk **low**. Setup cost runs from 1 (light) to 5 (heavy).

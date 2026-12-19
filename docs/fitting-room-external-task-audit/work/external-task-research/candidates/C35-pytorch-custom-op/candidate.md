# C35 · Data-dependent custom-op shape at the fake/runtime boundary

**Repository.** pytorch/pytorch.

**Snapshot.** PyTorch 2.15.0+cpu wheel's exact source commit · [`d0f2af8b66b20da4baa50644c0cd3f887a2eae2e`](https://github.com/pytorch/pytorch/commit/d0f2af8b66b20da4baa50644c0cd3f887a2eae2e).

**Source.** Public torch.library fake-kernel contract; register_fake, FakeTensor metadata and opcheck. Public docs demonstrate a single nonzero-like output.

**Category.** PyTorch custom operators. **Design.** new feature. **Size.** Medium. **Grading.** `new_test`.

**Source anchors.** [`custom_ops.py`](https://github.com/pytorch/pytorch/blob/d0f2af8b66b20da4baa50644c0cd3f887a2eae2e/torch/_library/custom_ops.py) · [`fake_impl.py`](https://github.com/pytorch/pytorch/blob/d0f2af8b66b20da4baa50644c0cd3f887a2eae2e/torch/_library/fake_impl.py) · [`library.py`](https://github.com/pytorch/pytorch/blob/d0f2af8b66b20da4baa50644c0cd3f887a2eae2e/torch/library.py) · [`test_custom_ops.py`](https://github.com/pytorch/pytorch/blob/d0f2af8b66b20da4baa50644c0cd3f887a2eae2e/test/test_custom_ops.py)

| Realism | Verifiability | Transfer | Contamination resistance | Setup cost | Diversity |
| :---: | :---: | :---: | :---: | :---: | :---: |
| 5 | 5 | 5 | 4 | 2 | 5 |

Public event risk **high**. Proposed variant risk **low**. Setup cost runs from 1 (light) to 5 (heavy).

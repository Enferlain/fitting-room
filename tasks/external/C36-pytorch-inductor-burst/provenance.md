# C36 · PyTorch Inductor CPU compile burst and wrapper handoff

External task from the 2026-11-20 audit (`docs/external-tasks/audit/candidates/C36-pytorch-inductor/`),
authored in Batch 02 under Podman reusing the pinned PyTorch `2.15.0+cpu` wheel
(`requirements/c35.txt`, source commit `d0f2af8b66b20da4baa50644c0cd3f887a2eae2e`).
Visible-only snapshot (`fixture.py`, `answer-format.json`) with no upstream clone needed.
Every run creates fresh writable `TORCH_COMPILE_DEBUG_DIR` and `TORCHINDUCTOR_CACHE_DIR`
under a temp dir with `force_disable_caches=True`. No GPU required.
Grading uses the shared strict per-claim JSON ledger (`claims.py`).

# Attribute a CPU compile burst and generated wrapper handoff

A small CPU inference function `(x.sin() + 1) @ w` encounters repeated compilations as batch row count `n` changes across `(4, 9, 13, 9)` with contiguous `float32` tensors.

Run `python fixture.py` with fresh writable cache/debug directories (the script sets them inside a temp dir with `force_disable_caches=True` and `TORCH_COMPILE_DEBUG=1`), inspect the emitted Inductor debug artifacts (including `output_code.py`), and explain:

1. Cumulative Dynamo `calls_captured` and `unique_graphs` after each call under `dynamic=False` vs `dynamic=None`.
2. Which input sizes trigger a new graph vs reuse an existing graph under each policy.
3. Whether eager numerical parity holds across all calls.
4. In the generated Inductor wrapper `output_code.py`, which operations are fused into the generated C++ elementwise kernel and how the matrix multiplication is dispatched (fused into the C++ loop vs handed off to an external kernel call).
5. Whether tensor stride/layout varies across calls in this fixture.

Submit `answer.json` matching `answer-format.json`. Base answers strictly on the executed PyTorch configuration and generated wrapper artifacts.

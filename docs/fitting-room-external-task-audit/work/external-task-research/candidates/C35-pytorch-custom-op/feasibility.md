# C35 feasibility

**Canonical setup.** CPython 3.12.14, exact CPU Torch wheel. Optional C++ compiler for Inductor. No PyTorch rebuild.

**Evidence.** On this wheel a deliberately smaller, single-output custom-op probe produced lengths 0, 2 and 4 for identical input shapes. aot_eager fullgraph with capture_dynamic_output_shape_ops and all four opcheck checks passed. This establishes the path, with two-output and no-alias integration still to author.

[Probe log](../../evidence/c35.log). See [probe commands](../../evidence/README.md).

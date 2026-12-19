# C36 feasibility

**Canonical setup.** Linux x86-64, CPython 3.12, exact CPU Torch, working GCC/G++ and staged headers. No GPU.

**Evidence.** CPU Inductor ran (sin(x)+1) @ w for rows 4/9/13/9. Cumulative Dynamo unique graphs were 1/2/3/3 with dynamic=False and 1/2/2/2 with dynamic=None. Extracted output_code.py contains cpp_fused_add_sin and extern_kernels.mm. Cache-disable flags were set. This is evidence for this fixture only.

[Probe log](../../evidence/c36.log). See [probe commands](../../evidence/README.md).

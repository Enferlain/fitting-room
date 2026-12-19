# C40 feasibility

**Canonical setup.** Triton 3.8.0 wheel, Linux CPython 3.12 for offline sm86 compilation. For execution, one NVIDIA Ampere GPU with a validated CUDA driver/toolchain; no multi-GPU or Hopper-only primitive.

**Evidence.** Real offline sm86 compilation emitted TTIR, TTGIR, LLVM IR, PTX and a cubin. Artifacts are attached as author evidence. No NVIDIA device was available for kernel execution. The probe uses a single max reduction, and the additional dual-consumer trace is private authoring work.

[Probe log](../../evidence/c40.log). See [probe commands](../../evidence/README.md).

# C38 feasibility

**Canonical setup.** GCC/CMake/Ninja, CPU libllama with small pinned or generated GGUF fixtures. Optional CUDA offload is a separate arm with the same config; promotion requires measured architecture-specific behavior.

**Evidence.** Built the upstream test-llama-context target in Release with curl, tools, examples and server disabled. The generated-dummy sweep and downloaded dense model fixtures are distinct entry points. The official dense-model case ran with 12 passed, 6 skipped, 0 failed. Recurrent rollback and the quantized cache rotation subcase were among the skips. Partial and on-device behavior must be established for the explicitly selected target.

[Probe log](../../evidence/c38.log). See [probe commands](../../evidence/README.md).

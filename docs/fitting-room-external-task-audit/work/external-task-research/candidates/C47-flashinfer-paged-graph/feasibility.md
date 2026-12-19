# C47 feasibility

**Canonical setup.** Linux with matching CUDA Torch, FlashInfer toolkit/JIT and one NVIDIA GPU. Ampere is the proposed target; the precise wheel/backend/driver combination is a setup gate. No Hopper/CuTe-only backend.

**Evidence.** Source shows graph branch copies into preallocated indptr, last-page-length, and bounded index buffers; eager branch can replace buffers. Read test coverage for fixed batch and copy ordering. No local GPU execution; do not promote until FA2 replay on the pinned NVIDIA setup passes.

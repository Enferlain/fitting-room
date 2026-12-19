# Candidate index

C01–C34 retain their original identities. C18–C34 are source leads and have no evaluated-task draft. C35–C48 are targeted additions from the audit.

| Candidate | Repository / title | Area | Baseline evidence |
|---|---|---|---|
| [C01](candidates/C01-xdsl/candidate.md) | xdsl | IR correctness | Detailed candidate |
| [C02](candidates/C02-tinygrad/candidate.md) | tinygrad | Compiler investigation | Detailed candidate |
| [C03](candidates/C03-anyio/candidate.md) | anyio | Async correctness | Detailed candidate |
| [C04](candidates/C04-tokenizers/candidate.md) | tokenizers | Python/Rust ABI | Detailed candidate |
| [C05](candidates/C05-zarr/candidate.md) | zarr | Performance diagnosis | Detailed candidate |
| [C06](candidates/C06-pytest-xdist/candidate.md) | pytest-xdist | Runtime investigation | Detailed candidate |
| [C07](candidates/C07-pluggy/candidate.md) | pluggy | Review triage | Detailed candidate |
| [C08](candidates/C08-ninja/candidate.md) | ninja | Build investigation | Detailed candidate |
| [C09](candidates/C09-egg/candidate.md) | egg | Compiler architecture | Detailed candidate |
| [C10](candidates/C10-lark/candidate.md) | lark | Parser ownership | Detailed candidate |
| [C11](candidates/C11-mcp-python-sdk/candidate.md) | mcp-python-sdk | Tool protocol compatibility | Detailed candidate |
| [C12](candidates/C12-accelerate/candidate.md) | accelerate | ML state lifecycle | Detailed candidate |
| [C13](candidates/C13-meson/candidate.md) | meson | Review triage | Detailed candidate |
| [C14](candidates/C14-maturin/candidate.md) | maturin | Docs and migration | Detailed candidate |
| [C15](candidates/C15-dask-distributed/candidate.md) | dask-distributed | Runtime design | Detailed candidate |
| [C16](candidates/C16-xarray/candidate.md) | xarray | Numerical correctness | Detailed candidate |
| [C17](candidates/C17-safetensors/candidate.md) | safetensors | Native/ML investigation | Detailed candidate |
| [C18](candidates/C18-naga/candidate.md) | naga | Shader diagnostics | Bank lead |
| [C19](candidates/C19-uv/candidate.md) | uv | Dependency/tooling | Bank lead |
| [C20](candidates/C20-h5py/candidate.md) | h5py | Native configuration | Bank lead |
| [C21](candidates/C21-llvmlite/candidate.md) | llvmlite | FFI lifecycle | Bank lead |
| [C22](candidates/C22-tokio/candidate.md) | tokio | Runtime/performance | Bank lead |
| [C23](candidates/C23-tenacity/candidate.md) | tenacity | Retry policy | Bank lead |
| [C24](candidates/C24-numcodecs/candidate.md) | numcodecs | Free-threaded native | Bank lead |
| [C25](candidates/C25-networkx/candidate.md) | networkx | Graph performance | Bank lead |
| [C26](candidates/C26-pypa-build/candidate.md) | pypa-build | Tooling docs | Bank lead |
| [C27](candidates/C27-hatch/candidate.md) | hatch | Matrix tooling | Bank lead |
| [C28](candidates/C28-xdsl-emitc/candidate.md) | xdsl-emitc | Dialect verification | Bank lead |
| [C29](candidates/C29-lark-reconstructor/candidate.md) | lark-reconstructor | Grammar and tooling | Bank lead |
| [C30](candidates/C30-meson-coredata/candidate.md) | meson-coredata | Migration design | Bank lead |
| [C31](candidates/C31-pyo3/candidate.md) | pyo3 | Free-threading migration | Bank lead |
| [C32](candidates/C32-accelerate-fsdp/candidate.md) | accelerate-fsdp | ML distributed integration | Bank lead |
| [C33](candidates/C33-wgpu-hal/candidate.md) | wgpu-hal | GPU backend integration | Bank lead |
| [C34](candidates/C34-dask-nanny/candidate.md) | dask-nanny | Process lifecycle | Bank lead |
| [C35](candidates/C35-pytorch-custom-op/candidate.md) | Data-dependent custom-op shape at the fake/runtime boundary | PyTorch custom operators | Probe or build |
| [C36](candidates/C36-pytorch-inductor/candidate.md) | Attribute a CPU compile burst and generated-code boundary | Inductor lowering and diagnostics | Probe or build |
| [C37](candidates/C37-pybind11-free-threading/candidate.md) | Preserve extension state under threads and interpreter teardown | CPython 3.14t C++ bindings | Probe or build |
| [C38](candidates/C38-llama-cpp-sequence-state/candidate.md) | Inspect sequence-state rollback, migration and destination ownership | ML runtime state and offloading | Probe or build |
| [C39](candidates/C39-torchao-pt2e/candidate.md) | Trace quantized linear graph normalization across export boundaries | Quantization and compiler/runtime interop | Probe or build |
| [C40](candidates/C40-triton-nvidia-lowering/candidate.md) | Follow a masked tail reduction from Triton IR to sm86 | NVIDIA lowering and semantic audit | Probe or build |
| [C41](candidates/C41-cranelift-x64-shifts/candidate.md) | Review x64 shift-count lowering for narrow CLIF integers | Rust compiler/code generation | Source |
| [C42](candidates/C42-pliron-mem2reg/candidate.md) | Trace nested memory-to-SSA promotion through branch interfaces | Rust compiler lowering and ownership | Source |
| [C43](candidates/C43-datafusion-sort-properties/candidate.md) | Distinguish safe order propagation from a real sort requirement | Rust data compiler and plan properties | Source |
| [C44](candidates/C44-pydantic-ai-retry/candidate.md) | Trace tool retry accounting across repeated runs | Agent tool lifecycle and state | Probe or build |
| [C45](candidates/C45-langgraph-checkpoints/candidate.md) | Distinguish latest-state recovery from historical replay | Durable agent state and provenance | Probe or build |
| [C46](candidates/C46-sandbox-lifecycle/candidate.md) | Specify trial-local sandbox setup and teardown ownership | Agent sandbox lifecycle and configuration provenance | Source |
| [C47](candidates/C47-flashinfer-paged-graph/candidate.md) | Trace paged KV plan updates and CUDA graph replay state | ML runtime, CUDA graph and KV state | Source |
| [C48](candidates/C48-agents-approval-provenance/candidate.md) | Account for one-call approval decisions across pause and resume | Agent permissions, provenance and trial state | Probe or build |

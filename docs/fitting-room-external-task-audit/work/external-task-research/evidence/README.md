# Author-only probe evidence

These are observations on upstream code and small factual fixtures. Probe sources and their outputs may disclose rubric answers. Keep this directory in author space. No source mutation, benchmark verifier, oracle patch or candidate under test is distributed here.

The commands below assume the checkout named in each candidate card and a Python environment with its staged dependencies. Point each import at the pinned checkout. Build products and host paths in logs identify the audit runs. They are illustrative paths, and the archive omits the installed environments. On the pinned baseline the Python probes used CPython 3.12.14; CPU PyTorch was 2.15.0+cpu at d0f2af8b66b20da4baa50644c0cd3f887a2eae2e.

| Evidence | Reproduce the factual observation |
|---|---|
| [C01 log](c01.log) | Run `python probes/c01.py` against pinned xDSL. Front-of-walk erasure, replacement, one-pass and recursive modes are covered. |
| [C02 parallel](c02.log) / [serial](c02-serial.log) | Run `probes/c02.py` with `DEV=CPU:X86 SCACHE=1 DEBUG=1 PARALLEL=2`, then with `PARALLEL=0` in a fresh process. Put the source and `probes/` on the Python import path and set `AUDIT_WORKER_LOG` to a fresh writable log path. The subprocess hook records compiler PIDs and delegates to the original. Counts exclude input construction. Schedule timings and PIDs are illustrative. |
| [C03 log](c03.log) | Run `python probes/c03.py` with pinned AnyIO and Trio. Receiver assignment is the observable, and completion ordering may vary. |
| [C04 log](c04.log) | Build existing Tokenizers from the checkout via `maturin develop --locked`, then run `python probes/c04.py` with NumPy and CPU Torch. Existing scalar exporters only. |
| [C06 log](c06.log) | Run `python probes/c06.py` with pinned pytest-xdist and execnet. Transport is mocked. Scheduler, queue and worker removal are the real classes/methods. Worker prefetch is represented by a supplied local queue. |
| [C07 log](c07.log) | Run `python probes/c07.py` with pinned Pluggy. The distribution metadata provider is synthetic; registration/removal is real. |
| [C08 log](c08.log) | Build pinned Ninja and run `python probes/c08.py /absolute/path/to/ninja` on a filesystem with subsecond mtime precision. The script asserts actual time ordering. Each step invokes a new Ninja process with `-d explain -v -j1`. |
| [C09 log](c09.log) | Place `probes/egg-fixture` next to the pinned egg checkout or update its Cargo path dependency to the checkout. Build and run with Rust 1.94.1. No optional external extraction solver. |
| [C13 log](c13.log) | Put Meson source and its `run_tests.py` on the Python import path and CMake on PATH, then run `python probes/c13.py`. Audit used CMake 4.4.5. The probe shell calls are ordinary CMake scripts in a temporary directory. |
| [C35 log](c35.log) | Run `python probes/c35.py` with CPU Torch. One-output surrogate proves the registration path only. |
| [C36 log](c36.log) and [generated wrapper](c36-inductor/output_code.py) | Run `python probes/c36.py` with CPU Torch, local C++ toolchain, `TORCH_COMPILE_DEBUG=1` and fresh `TORCH_COMPILE_DEBUG_DIR` and `TORCHINDUCTOR_CACHE_DIR`. The archive preserves artifacts from the first generalized graph. |
| [C37 log](c37.log) | Adapt paths in `probes/c37.sh` to pinned pybind11, CPython 3.14.10t with development headers and GCC 14.2. The source being built is the upstream test extension. |
| [C38 log](c38.log) | Configure pinned llama.cpp with CPU only, `LLAMA_CURL=OFF`, tests enabled and tools/examples/server off. Build `test-llama-context`. `ctest -R '^test-llama-context-model$'` downloads/verifies the stock tiny-model fixture once; stage its SHA-pinned bytes before offline runs. |
| [C39 log](c39.log) | On matching CPU Torch with expecttest, run `pytest -q test/quantization/pt2e/test_representation.py -k dynamic_linear_4bit_groupwise` with the TorchAO source on the import path. |
| [C40 log](c40.log) and [PTX](c40-ir/max_row.ptx) | Run `python probes/c40.py <fresh-output-directory>` against Triton 3.8.0. Source, TTIR, TTGIR, LLVM IR and NVIDIA target code are available. GPU execution is a separate setup step. |
| [C44 log](c44.log) | Run `python probes/c44.py` against pinned pydantic-ai-slim. It uses the internal fake provider and no model API. |
| [C45 log](c45.log) | Run `python probes/c45.py` against pinned LangGraph and checkpoint packages. The in-memory saver signals when its successful sibling write is persisted. |
| [C48 log](c48.log) | On pinned Agents SDK, run `pytest -q tests/test_run_state.py -k 'serializes_and_restores_approvals or rejection_is_scoped_to_call_ids or exact_call_override_round_trips_with_sticky_default'`. |

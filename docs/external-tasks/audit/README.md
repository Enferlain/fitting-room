# fitting-room external task audit

20 November 2026

**Recommended first authoring batch** · C35, C02, C45, C37, C04, C13, and C48. They cover compiler/runtime boundaries, free-threaded native state, real review triage, durable workflow state, and human approval provenance. They fit a CPU-first authoring pass. C06 and C08 are the strongest ready alternates.

The corrected baseline is retained byte for byte with C01–C34 unchanged as candidate identities. This pass added **14 targeted candidates, C35–C48**, and scored **31 detailed designs**. Existing scores and dispositions reflect the audit. Runtime probes exercised upstream code, and the batch is still a proposal. No task variant, hidden verifier or oracle patch was built.

- [Corrected baseline report](baseline/fitting-room-external-task-research.md)
- [Candidate index](INDEX.md)
- [Six-axis score matrix and separate public/variant risks](SCORES.md)
- [Restore controls and trial staging boundary](CONTAMINATION.md)
- [Author-only factual probe evidence](evidence/README.md)

## First authoring batch

| Candidate | Why it goes first | Setup and first validation gate |
|---|---|---|
| C35 PyTorch custom op | A new two-output operator contract exercises FakeTensor shape identity, real dispatch, metadata and compilation with the exact CPU wheel. | Light–moderate. Confirm one shared symbolic row count across results and compare zero/nonzero eager vs compiled cases. |
| C02 tinygrad | Working empirical separation of schedule, program compile, process workers and JIT replay. | Light–moderate. Freeze a two-kernel CPU fixture and a serial control, including input and cache flags. |
| C45 LangGraph | Same final output can conceal different work and external effects during resume and replay. | Light. Freeze deterministic persist-before-fail timeline with independent thread runs. |
| C37 pybind11 | Adds CPython 3.14t, C++ and interpreter teardown. The architecture grade depends on more than whether a module imports. | Moderate. Pin regular/3.14t interpreters and validate the ownership test during task authoring. |
| C04 Tokenizers | The corrected batch contract needs actual Rust shape packing, Python ABI negotiation and buffer lifetime. | Moderate native build. Build only from the trial tree and verify both matrix ABIs, ragged inputs and distinct empty shapes. |
| C13 Meson | Two true and two false findings test actual engineering review. The literal-argument control has an objective outcome. | Light–moderate. CMake/GCC/Ninja. Preserve pure query reuse and separately grade finding dispositions. |
| C48 Agents SDK | Closest to application-level approval and provenance work. All tools and decisions in the fixture are local and deterministic. | Light. Pin the fake provider trace and count approved, declined and fresh-run dispatch outcomes. |

This batch deliberately includes one staged-regression review. Pristine Meson restoration should earn behavioral points and still leave finding disposition work. Use free response with explicit evidence for findings and investigation scored claims.

## Strongest 20 overall

Rank weighs empirical confidence, transfer, novelty, and package readiness. Setup cost is reported separately in [SCORES.md](SCORES.md).

| Rank | Candidate | Why it earns its place / remaining gate |
|---:|---|---|
| 1 | C35 PyTorch custom op | Robust new contract spanning real dispatch, symbolic output and compilation. CPU stock surrogate passed. |
| 2 | C02 tinygrad | Instrumented cache separation, actual child compiler PIDs and new values on steady replay. |
| 3 | C45 LangGraph | Directly measured successful-write reuse versus explicit replay in a deterministic fixture. |
| 4 | C37 pybind11 | Real 3.14t extension import with the GIL disabled and separate interpreter internals. Application teardown still has a design rubric. |
| 5 | C08 Ninja | Real mixed-output incremental builds and a contrary result when the command log disappears. |
| 6 | C06 pytest-xdist | Three controlled ownership branches, including the empty-ack retry and crash rescheduling. |
| 7 | C04 Tokenizers | Novel batch shape and cross-language ownership with a demonstrated native baseline. |
| 8 | C13 Meson | Stronger confirmed controls for a realistic caching review. Pristine restoration repairs behavior. |
| 9 | C36 Inductor | CPU-generated wrapper and graph-count evidence give coverage of graph guards and code generation. |
| 10 | C48 Agents SDK | Narrow, verifiable permissions/provenance work with explicit approval and denial and no live provider. |
| 11 | C09 egg | High-value design on graph/runner state ownership with a real counterexample to naive graph-only recovery. |
| 12 | C39 TorchAO | Good quantized compiler boundary and a passing stock CPU case. Public fix is highly visible, so fresh graph slices matter. |
| 13 | C44 Pydantic AI | Low-cost agent run retry state with a real fake-provider probe and scoped policy. |
| 14 | C38 llama.cpp | Dense context tests passed from source. Architecture-specific partial state and offloaded runs still need their own evidence. |
| 15 | C41 Cranelift | Strong Rust instruction-selection contract with runnable public filetests. Full runner staging remains. |
| 16 | C42 Pliron | Nested lowering and dialect interfaces fit the target work closely. The core compiled, but tests need matching LLVM. |
| 17 | C40 Triton | Real sm86 compiler artifacts from a clean wheel. Device results and performance claims require hardware. |
| 18 | C07 Pluggy | Good review calibration. Historical replay fixes one report, and pristine restoration fixes both behaviors. |
| 19 | C46 Sandbox runtime | Useful setup/teardown ownership and defensive provenance task based on mocked resources. Run the proposed Linux mock timeline before authoring. |
| 20 | C47 FlashInfer | Distinct capture/plan/replay and KV metadata boundary. Gate on a supported single-GPU FA2 replay. |

C43 DataFusion is the first Rust reserve after those 20. Its time-bucket order guarantee is substantive. It needs an independent timezone fixture and a clean Rust build. C01, C03 and C05 are useful lower-cost calibration. They moved out of the top group because exact pinned upstream restoration suffices for the core repaired behavior.

## Existing candidate changes

| Candidate | Decision | Audit consequence |
|---|---|---|
| C01 xDSL | Down to calibration | Clean recursion can revisit live ops. Grading exact visit counts would reject legitimate behavior. Deletion and replacement still have clear invariants. |
| C02 tinygrad | Up | Actual scheduling hits, program builds, child PIDs, dispatches and JIT stages replace inferred facts for the tested x86 path. |
| C03 AnyIO | Down to calibration | Tested both backends and two capacities. Assignments are stable even when Trio resumes live receivers in a different order. Discovery wording now reports symptoms. |
| C04 Tokenizers | Kept high | Existing scalar ABIs and independent outputs checked again. Batch shape/packing is new. |
| C06 pytest-xdist | Up | Empty acknowledgement may immediately lead to another request. Donor abort redistributes remaining assignments; global queue can already be drained. |
| C07 Pluggy | Down to review reserve | The rename and zero-hook cases now have independent controls. Public replay can repair one genuine finding, and clean restoration can fix implementation points. |
| C08 Ninja | Up | Deleting the full build log scheduled both consumers. The investigation now grades their missing command records separately from the producer timestamp. |
| C09 egg | Kept high | Runtime graphs/roots/callback experiments support the architecture question. A clone is neither durable serialization nor a complete resume. |
| C13 Meson | Up into first batch | The false report now concerns distinct literal arguments at the same directory and environment, with no path-alias ambiguity. The failing-configure false report has an explicit exception seam. |

For C03, C05, C10 and C16 the primary drafts now sound like maintainer reports. They give observed symptoms, clear configuration and expected behavior. They omit queue-pruning details, the sync forwarding site, the mutable lexer counter, and the padding-correction mechanism respectively. C01 also uses a diagnostic symptom. Reviews keep candidate findings visible because assessing those reports is the work.

**Drop from immediate authoring** · C10 and C16 in their current injection form. Their small source-restorable patches are suitable only for calibration. Defer C11 because a visible TODO and nearby fixes narrow the task heavily. Defer C14 in this batch because the public guide reveals most of the happy path and the new compiler/runtime candidates provide greater coverage. Preserve their IDs and notes. C21, C23, C26, C32 and C33 retain their baseline cautions. A lead can return with a genuinely different contract and a feasible setup.

## What the added candidates cover

- **PyTorch compilation and ML state** · C35, C36 and C39 cover custom operators, Inductor and quantized graph representation. C38 adds C++ inference and per-sequence saved state; its target-specific offload arm is optional.
- **Native state and Rust compiler work** · C37 adds CPython 3.14t and C++. C41–C43 cover instruction selection, memory-to-register promotion and optimizer plan properties in Rust.
- **NVIDIA compiler and runtime** · C40 actually emitted sm86 artifacts offline. C47 adds separate CUDA graph plan/replay state. Pin an Ampere-capable route before any real device grading. The offline C40 trace is usable without device access.
- **Agent infrastructure** · C44 retries, C45 checkpoint versus replay state, C46 sandbox lifecycle and initialization provenance, and C48 user decisions across a paused/resumed run. Scenarios use fake providers or mock resources and have no live permissions or services.

## Environment and hardware

- First-batch work is CPU-only. CPython defaults to 3.12 for these probes. C37 additionally needs actual 3.14t with development headers. C04 and C37 add native builds. Stage PyTorch CPU wheels, Rust/C++ toolchains and immutable data before trial assembly.
- C40 fits offline codegen from the released Triton wheel. A later execution arm can target one RTX 3090 or RTX 3080-class sm86 card with a verified driver. C47 needs one actual NVIDIA device and matching CUDA Torch/toolkit, FlashInfer and validated FA2 path. Neither needs two GPUs. C17 and any GPU offload arm for C38 remain gated. This workspace did not have a CUDA device.
- The C42 default test command failed at LLVM dependency discovery. Core Rust compiled. The existing test harness needs LLVM 23.1 matching llvm-sys 231.0.2 or a validated standalone fixture that avoids the existing native dev dependency. C41/C43 similarly require a pinned full build before grading executed-code or plan claims.

## How to use the archive

A developed candidate has four files. `candidate.md` contains research and source metadata. `task-draft.md` is the proposed prompt. `author.md` holds expected findings and grading design. `feasibility.md` contains environment and empirical facts. The 17 older leads C18–C34 have metadata and feasibility notes because they do not yet have an authored task. The complete archive is for benchmark authors.

For eventual trials, copy the individually approved prompt and expressly allowed fixtures only. The archive, author folders and baseline are private evaluation material. [CONTAMINATION.md](CONTAMINATION.md) specifies the exact staging and control procedure. Pristine replay remains a major threat for restore-only cases, even with history removed. The outcome to record is whether a restored tree passes behavior and whether independent diagnosis/triage credit remains.

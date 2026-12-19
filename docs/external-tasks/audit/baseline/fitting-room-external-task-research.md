# fitting-room external task research

20 November 2026

**Start with C01 xDSL, C03 AnyIO, C06 pytest-xdist, and C07 Pluggy.** That pilot exercises compiler invariants, asynchronous state, code investigation, and review judgment across four repositories with passing baseline test slices. Add C04 Tokenizers next. Its native build and existing consumer tests passed, and the rank-two DLPack batch export is the clearest Python/Rust ownership task in the pool.

This survey contains **34 raw candidates, 17 ranked task designs, and a 14-task proposed suite**. The designs are author briefs. The blockquote in each card is the agent-facing statement. Keep the rest of each card with the benchmark authors. GitHub permalinks at the end pin the inspected source. No task snapshots, mutations, or hidden verifiers were implemented. Recorded test results are for clean upstream snapshots.

I used current source to select the task starting points. Public changes supply precedents for plausible mistakes and maintenance work. Some proposals intentionally introduce behavior absent from upstream. For those, the stated failure is a design prediction until mutant and oracle validation. Confidence in the repository setup and confidence in the task's ability to differentiate models are separate findings.

## 1. Discovery pool

Types below describe the proposed grading route. Risk estimates how useful memorized public material could be against the proposed candidate. For rejected candidates, the risk assumes a straightforward replay of the public event. Dates are source event dates unless marked as snapshot dates. Each row gives the engineering event or observed mechanism and the capability it could exercise.

| ID | Repository and source | Date | Category | Engineering situation and benchmark relevance | Size | Environment | Grading | Risk | Disposition |
|---|---|---|---|---|---|---|---|---|---|
| C01 | xDSL [use refactor][C01-event], [walker][C01-code1] | Nov 18–19 | IR correctness | The current walker purges pending descendants when their owner is erased. A removal fast path can violate worklist ownership across nested regions. | Medium | Python | `new_test` | Medium | Transform |
| C02 | tinygrad [compile pipeline][C02-code1], [buffer canonicalization][C02-event] | Nov 20 | Compiler investigation | Schedule reuse, runtime binding, binary generation, worker processes and dispatch are distinct steps. Explain which can run in parallel and which can be reused. | Large | Python, Clang or source-only | `checkable_answer` | Low | Use as-is |
| C03 | AnyIO [#1443][C03-event] | Oct 31 | Async correctness | Close now wakes waiters on the right stream end. The nearby send path must still distinguish cancelled waiters from eligible ones across clones. | Medium | Python, asyncio/Trio | `new_test` | Medium | Transform |
| C04 | Tokenizers [#2709][C04-event] | Nov 19 | Python/Rust ABI | The three existing DLPack fields export independent, CPU int64 copies. Exporting batches adds rectangular shape validation and native row packing while reusing that ownership contract. | Medium | Rust, PyO3, NumPy | `new_test` | Medium | Transform |
| C05 | Zarr [#3987](https://github.com/zarr-developers/zarr-python/pull/3987), [#4611][C05-event], [shard codec][C05-code3] | Jul 30 / Nov 18 | Performance diagnosis | Partial reads have a configurable I/O trade-off. The synchronous and asynchronous paths can return the same values despite a silent request-budget regression. | Medium | Python, NumPy | `new_test` | Medium | Transform |
| C06 | pytest-xdist [#862](https://github.com/pytest-dev/pytest-xdist/pull/862), [scheduler][C06-code1] | Nov 17 snapshot | Runtime investigation | The controller tracks assignments, while the worker keeps a queue and prefetches the next test. A crash or delayed steal response exposes the different ownership boundaries. | Medium | Python, pytest, execnet | `checkable_answer` | Low | Use as-is |
| C07 | Pluggy [entry-point fix][C07-event] | Oct 21 | Review triage | Entry-point registration, hook registration and distribution metadata are related state. A cleanup refactor can leave a distribution under the wrong name. | Medium | Python, pytest | `new_test` | Medium | Transform |
| C08 | Ninja [dirty-scan refactor][C08-event], [graph code][C08-code1] | Jul 18 | Build investigation | During a build, unchanged outputs can prune downstream work. A separate recorded timestamp affects the next process. Multi-output edges expose the distinction. | Medium | C++, Python for bootstrap | `checkable_answer` | Low | Use as-is |
| C09 | egg [borrowed rewrites][C09-event], [runner][C09-code1] | Apr 9 / Sep 28 snapshot | Compiler architecture | Rewrite lifetimes, e-graph rebuild, scheduler backoff and runner limits complicate a proposed checkpoint or pause boundary. | Large | Rust | `checkable_answer` | Low | Use as-is |
| C10 | Lark [#1641][C10-event] | Aug 27 | Parser ownership | Interactive copies previously used inconsistent lexer-thread objects. A separate alias can recur one layer down in lexer cursor state. | Small | Python | `new_test` | Medium | Transform |
| C11 | MCP Python SDK [#3756][C11-event], [#3758](https://github.com/modelcontextprotocol/python-sdk/pull/3758) | Oct 24 | Tool protocol compatibility | Plain and typed string maps use direct JSON objects. The output model needs to retain top-level annotation metadata through schema publication and result validation. | Medium | Python, Pydantic | `new_test` | Medium | Transform |
| C12 | Accelerate [#4574][C12-event], [hooks][C12-code1] | Nov 16 | ML state lifecycle | Save/load pre-hooks are individually registered with removable handles. Scoped pairing would support temporary checkpoint policy without leaking it to later operations. | Medium | Python, CPU Torch | `new_test` | Low | Use as-is |
| C13 | Meson [cache cleanup][C13-event] | Nov 19 | Review triage | In-process CMake probes cache return values and may produce files. Review a follow-on cache refactor for environment identity and side effects. | Medium | Python, CMake, C compiler, Ninja | `new_test` | Medium | Transform |
| C14 | Maturin [#3310][C14-event] | Oct 22 | Docs and migration | The PGO training environment uses a selected dependency group and uv export or pip install. Migrating a repo with a separate training group needs precise troubleshooting guidance. | Medium | Rust source, Python/uv/pip for probes | `checkable_answer` | Medium | Transform |
| C15 | Dask Distributed [#9375][C15-event] | Nov 20 | Runtime design | A periodic summary and explicit scheduler queries can publish into the same cache. Design freshness and coverage semantics across synchronous and async callers. | Large | Python, Dask/Tornado | `checkable_answer` | Low | Transform |
| C16 | xarray [#11900][C16-event] | Nov 18 | Numerical correctness | Rolling extrema can pick a padding sentinel tied with real data. Nearby parity errors can return plausible but wrong edge indices. | Medium | Python, NumPy, optional Dask | `new_test` | Medium | Transform |
| C17 | Safetensors [#938][C17-event], [#937](https://github.com/safetensors/safetensors/pull/937) | Nov 20 | Native/ML investigation | Prefetch close and outstanding takes cross Python borrows, native thread joins, tensor ownership and stream synchronization. | Large | Rust/Python source, CUDA for runtime | `checkable_answer` | Medium | Transform |
| C18 | Naga [#10897][C18-event] | Nov 20 | Shader diagnostics | WGSL lowering now returns a diagnostic for composite `const_assert` operands. A nearby constant-expression diagnostic path could test type rejection and source spans. | Medium | Rust, CPU parser | `new_test` | Medium | Transform |
| C19 | uv [#23304][C19-event] | Nov 19 | Dependency/tooling | A missing lockfile target was reported as an ambiguous name after a merge. Partition missing, ambiguous and marker-specific references using local package fixtures. | Medium | Rust, offline package fixtures | `new_test` | Medium | Transform |
| C20 | h5py [#2986][C20-event] | Oct 30 | Native configuration | Explicit zero chunk-cache values were lost in Python/HDF5 default handling. It exercises omitted versus deliberately disabled settings through property lists. | Medium | Cython, HDF5, NumPy | `new_test` | Medium | Transform |
| C21 | llvmlite [native disposal][C21-event] | Nov 13 | FFI lifecycle | Native pass-manager disposal interacts with generic Python object teardown. Useful lifecycle pattern, but the matching LLVM build and small public fix reduce first-suite value. | Large | Exact LLVM major, C++, Python | `new_test` | High | Reject for pilot |
| C22 | Tokio [#8761][C22-event] | Nov 14 | Runtime/performance | Interval ticks now retain the timer across calls. Compare a fake-clock scenario involving reset, missed ticks and cancellation before considering a variant. | Medium | Rust, Tokio test clock | `new_test` | Medium | Transform |
| C23 | Tenacity [#741][C23-event] | Oct 7 | Retry policy | Truthiness conflated a valid callable strategy with absence. Exact replay is too local, even though async/sync policy reuse is relevant. | Small | Python | `new_test` | High | Reject exact replay |
| C24 | Numcodecs [#858][C24-event] | Sep 16 | Free-threaded native | GIL declaration and child-process lock reinitialization changed together. A distinct codec lifecycle review could uncover assumptions that import-only tests miss. | Large | C/Cython, CPython 3.14 and 3.14t | `new_test` | Medium | Transform |
| C25 | NetworkX [#9002][C25-event] | Nov 16 | Graph performance | Chain decomposition drops an intermediate directed graph. A sibling graph pass could test allocation and operation counts while checking output invariants. | Medium | Python | `new_test` | Medium | Transform |
| C26 | PyPA build [#1283][C26-event] | Nov 17 | Tooling docs | Dependency-check diagnostics now give a better hint with build isolation off. A one-hint replay offers little investigation depth. | Small | Python, local fixture builder | `existing_tests` | High | Reject exact replay |
| C27 | Hatch [#2460][C27-event] | Oct 21 | Matrix tooling | An empty selection could crash or silently succeed. A follow-on matrix task could distinguish a deliberate empty intersection from an invalid selector and a skipped environment. | Medium | Python, local environments | `new_test` | Medium | Transform |
| C28 | xDSL [#6775][C28-event] | Nov 17 | Dialect verification | EmitC constant verification and folding add a typed-attribute boundary. Expand a related operation family with distinct folding and verification rules. | Medium | Python, lit or pytest | `new_test` | Medium | Transform |
| C29 | Lark [#1613][C29-event] | Aug 25 | Grammar and tooling | Reconstruction propagates template identity through matched children. A distinct nested-template round-trip could probe grammar and tree metadata. | Medium | Python | `new_test` | Medium | Transform |
| C30 | Meson [CoreData serialization][C30-event] | Nov 14 | Migration design | Persisted compiler state substitutes an environment reference during serialization and restores it on load. Trace which state must be fresh after reload. | Medium | Python, compiler and Ninja | `checkable_answer` | Low | Use as-is |
| C31 | PyO3 [#5223](https://github.com/PyO3/pyo3/pull/5223), [once-lock code][C31-code1] | Nov 19 snapshot | Free-threading migration | Blocking while attached and fallible initialization create different obligations. An extension migration review could check retries, single publication and lock composition. | Large | Rust, regular and free-threaded CPython | `checkable_answer` | Medium | Transform |
| C32 | Accelerate [#4575][C32-event] | Nov 16 | ML distributed integration | Activation-checkpoint wrappers change which modules FSDP2 must shard. Realistic, but the integration oracle needs a heavier multi-rank environment. | Large | PyTorch distributed, multi-device CI for faithful coverage | `new_test` | High | Reject for CPU suite |
| C33 | wgpu-hal [#10840][C33-event] | Nov 20 | GPU backend integration | Driver-specific timeline semaphore selection affects the fallback path. Vendor-driver semantics would dominate environment cost and reproducibility. | Large | Rust, Vulkan, affected Arm Mali driver | `new_test` | High | Reject for CPU suite |
| C34 | Dask Distributed [#9327][C34-event] | Jul 9 | Process lifecycle | Worker startup exceptions could be lost when process exit was observed first. A sibling supervised startup flow could test parent/child outcome arbitration. | Medium | Python, local subprocesses | `new_test` | Medium | Transform |

The pool spans 28 repositories. While reviewing the pool I kept Safetensors in the design shortlist as a read-only native ownership investigation. Its CUDA-specific execution path is a weaker initial fixture than Tokenizers' CPU export. Lark's original interactive copy patch, Tenacity's exact public fix, and vendor-specific Vulkan reproduction are especially poor replay candidates for different reasons. One has readily memorized edits, one has too little diagnostic depth, and one needs hardware to distinguish a real fix from a stub.

## 2. Ranked shortlist

Ranking weighs fit to your engineering work, resistance to replay of the public event, and how crisply the task can be graded. The pilot order also favors fast setup.

### 1. C01 · xDSL · Erasing an operation must retire its queued subtree

> A rewrite pass that replaces or erases a region-owning operation can still visit operations from the discarded region. Reproduce the behavior with a small module and fix it through the normal pattern-rewriter API. Existing live operations and rewrite notifications should continue to behave as before.

- **Public evidence.** `PatternRewriter.erase` invokes removal listeners before actual detachment. `PatternRewriteWalker` prepopulates a stack, removes pending descendants at removal time, and controls insertion/revisit separately with `apply_recursively`. The public `Use` refactor changed access to use lists near this code. It did not introduce the proposed regression. [Use refactor][C01-event] · [walker and listeners][C01-code1] · [IR operations][C01-code2]
- **Contamination.** Medium. Public source exposes the correct subtree purge and a code-aware model may recall it. The adjacent use-list patch has no effect on this failure. Test exact upstream restoration as an open-web control if lookup is permitted.
- **Private transformation.** On the pinned modern snapshot, simplify the removal bookkeeping to retire only the reported owner. Keep the listener timing, operand revisit heuristic and core IR intact. This models a refactor that mistakes a removal notification for a leaf event. The nested shape and replacement arm should be authored independently of the public `Use` changes.
- **Hidden verifier · `new_test`.** Record pattern visits for two-level nesting with an unaffected sibling, using both erasure and replacement. Force parent-first scheduling so pending descendants exist. Assert that discarded descendants are never processed, the sibling and valid new operations still follow configured traversal, and final IR verifies. Exercise recursive and one-pass modes on fixtures that give each mode meaningful assertions. Test an owner with multiple blocks to reject a single-block fix.
- **Canonical environment.** Linux CPython 3.12, editable xDSL plus its Python test dependencies. The targeted pytest module runs without LLVM or an accelerator.
- **Value and difficulty.** Medium. The problem sits between IR ownership and callback-driven scheduling. A good patch makes removal invalidate the queued region before ownership information disappears and preserves separate revisit behavior. A full reachability scan before every visit should fail an operation-count guard only if pilot measurements show it is materially expensive.

### 2. C02 · tinygrad · Explain a cold and warm CPU compile trace

> A CPU pipeline running with the x86 renderer realizes two structurally equivalent computations over different input buffers, then executes a warmed TinyJit replay. Explain which work each phase can reuse, which steps can run in worker processes, and which work still occurs when the outputs are produced. Cite the exact source paths and identify one observation that would distinguish a scheduling cache hit from a compiled-program cache hit.

- **Public evidence.** `Tensor.realize` exports and binds runtime values around `create_linear`. The structural scheduling cache is keyed on the exported function; `SCACHE >= 2` adds disk entries. `lower_and_compile` deduplicates uncached compile keys and selects the pool or serial path, then replaces bodies with compiled programs. `run_linear` iterates the resulting calls. Public code has changed rapidly around CPU buffer canonicalization. [compile and dispatch][C02-code1] · [scheduler/cache][C02-code2] · [worker creation][C02-code3] · [cache tests][C02-code4] · [JIT][C02-jit] · [compiler choices][C02-compiler] · [nearby change][C02-event]
- **Contamination.** Low. A model may know tinygrad uses lazy execution and JIT capture. Those facts give little credit without tracing the selected renderer, caches, process-pool conditions and bound inputs on this revision.
- **Private transformation.** Keep upstream code. Give the agent a fresh, small CPU case specification with two structurally equal exports over newly bound buffers, `SCACHE=1`, opt-in worker processes, and one explicit compile-batch scenario with two distinct misses. Add a counterfactual where a kernel requires beam search. TinyJit is warmed before the replay phase; freeze the exact capture/replay sequence during authoring.
- **Hidden rubric · `checkable_answer`.** Require separate claims for schedule-plan key and storage rebinding, the program key's renderer/target/configuration, the compiler cache interface and why this renderer has no separate persistent compiler cache key, and the captured JIT path. If asking about a compiler-layer cache hit, contrast with the Clang renderer where that cache can have a key. Ask for the serial fallback on a single miss, beam search, or unavailable pool; identify spawned processes rather than execution overlap, and trace where a completion is inserted into the parent cache. Require source evidence distinguishing dispatch order from device completion and a measurable counter keyed to one layer.
- **Canonical environment.** Linux x86-64, CPython 3.12, and `DEV=CPU:X86`. The stock cache tests passed on this renderer. Pin Clang only if also executing a compiler-layer comparison. Fix a cache directory and pool configuration for the independent runs.
- **Value and difficulty.** Large. This exercises compiler architecture across graph export, cache identities, lowering, worker orchestration and replay. Correct answers make conditional statements about a particular run and explain how to test them.

### 3. C03 · AnyIO · Cancelled receivers must not hide a live waiter

> With cloned memory object receivers, an immediate send sometimes misses a live receiver after earlier queued receivers have been cancelled. Fix the handoff and add a deterministic regression test. Preserve buffer capacity, close semantics, and delivery to one receiver.

- **Public evidence.** Stream ends share ordered waiting queues and a buffer; a clone owns its close state and waiters. The synchronous fast path walks waiting receivers past tasks with pending cancellation, and falls back to buffering or `WouldBlock` only when appropriate. The public close fix wakes and withdraws per-end waiters. Existing tests include a cancelled receiver with no live queued successor. [close fix][C03-event] · [implementation][C03-code1] · [existing cancellation tests][C03-code2] · [stream contract][C03-code3]
- **Contamination.** Medium. Public tests show the single-cancelled-waiter idiom and the close patch is public. Neither determines the outcome with a live successor still queued in the same scheduling turn.
- **Private transformation.** Replace repeated queue-head pruning in `send_nowait` with a single-head check. Keep the pending-cancellation predicate, per-end withdrawal and existing tests. The cancellation of a sole waiter still takes the expected fallback. Only a queued live successor distinguishes the modeled regression from a broken cancellation predicate.
- **Hidden verifier · `new_test`.** Queue two receivers on distinct clones, then cancel the FIFO head while its cleanup has not run. Call `send_nowait` before yielding. On capacity zero it must hand off to the next receiver, and on capacity one it should satisfy that waiter before buffering. Include consecutive cancelled heads, FIFO among active receivers, endpoint closure and end-of-stream after the final send clone closes. Use backend control points, with a deadline only to terminate a failed test.
- **Canonical environment.** Linux CPython 3.12 with pytest and Trio. Enable AnyIO's test plugin. Cover both asyncio and Trio; supplementary loop implementations can remain outside the core grading slice.
- **Value and difficulty.** Medium. The failure depends on task cancellation state being visible before the queue cleanup runs. The fix should preserve the distinction between a pending cancellation and a successful handoff that already committed the item.

### 4. C04 · Tokenizers · Export rectangular encoded batches through DLPack

> Add `CompiledTokenizer.encode_batch_dlpack(inputs, **options)`. Accept the same inputs and encoding options as `encode_batch`. Return a batch with `ids_dlpack`, `type_ids_dlpack` and `attention_mask_dlpack` producers. Each producer exports a contiguous CPU int64 matrix shaped `(batch_size, sequence_length)`, with rows in input order and values matching `encode_batch`. Reject ragged results with a clear error. An empty input batch has shape `(0, 0)`; a batch of N empty sequences has shape `(N, 0)` if the encoding options leave them empty. Preserve the existing DLPack copy/device contract and build the output from Rust buffers.

- **Public evidence.** The existing exporter creates a fresh int64 allocation per call and supports legacy and versioned capsules. The native batch path finishes results in input order, then applies padding. The core stores absent type IDs and attention masks compactly, with logical defaults 0 and 1 respectively. Fixed padding leaves sequences longer than its target intact, so an explicit padding option can still produce a ragged batch. The original draft's `Encoding.offsets` oracle was absent at the pinned revision. The v1 pipeline drops token offsets, and restoring alignment tracking is a separate upstream roadmap item. [DLPack change][C04-event] · [exporter][C04-code1] · [Python encoding][C04-code2] · [batch binding][C04-batch] · [core encoding][C04-core] · [padding][C04-padding] · [roadmap][C04-roadmap]
- **Contamination.** Medium. The one-vector exporter and a batch encoding roadmap item are public. The benchmark's copy-based three-field matrix contract, explicit empty and ragged behavior, and paired-input verifier go beyond the scalar export patch. Recheck upstream for an implementation before packaging the task.
- **Private design.** Keep the existing Rust encoding semantics. Give the task a fresh in-memory WordLevel tokenizer and a matrix contract exercised by both NumPy and CPU Torch. Reuse the normal batch path, including its distinction between omitted options and explicit `None`. Make the result available without per-row Python list materialization or a runtime dependency on a consumer library.
- **Hidden verifier · `new_test`.** Build the extension from the checkout. Compare matrices to stacked values from the existing `encode_batch` path. Cover mixed single and paired input, configured left padding and per-call right padding, nonzero pad type IDs, explicit `padding=None`, a too-small fixed target, a truncation override, both empty shapes, and uniform lengths with padding disabled. Read direct DLPack capsules in both ABI layouts, then drop the batch and producers and verify that the resulting tensors still hold the right values. Mutate one Torch import and check another import of the same producer remains independent. Check `copy=False`, unsupported device, dtype, row-major contiguity, shape and rank-one exporter compatibility. Use `torch.from_dlpack` for ownership checks.
- **Canonical environment.** Linux CPython 3.12, Rust 1.100.0, Maturin 1.16.0, locked Cargo dependencies, NumPy 2.5.5, and Torch 2.15.0+cpu for verification. The private case needs only a local vocabulary defined by the test. Keep the existing upstream fixture files staged if including upstream tests in the canonical slice.
- **Value and difficulty.** Medium. Shape metadata and buffer lifetime still matter, and the three matrices must represent the same rows and encoding options. A sound implementation reuses the batch tokenizer and managed capsule machinery and constructs values from the native representations.

### 5. C05 · Zarr · Preserve range budgets on synchronous shard reads

> A sharded array returns correct data, but partial reads through a synchronous local store ignore configured read-amplification limits. Diagnose the difference from the async path, restore the configured behavior and add a deterministic regression test that observes actual store read requests.

- **Public evidence.** A partial read decodes the shard index before loading the selected inner chunks. External-store paths batch bounded byte ranges and pass two policy knobs into the planner. A full-shard read bypasses that partial-range step. Nested in-memory getters have a different path. The two limits come from the array configuration. [coalescing configuration](https://github.com/zarr-developers/zarr-python/pull/3987) · [nearby partial-read optimization][C05-event] · [planner][C05-code1] · [store APIs][C05-code2] · [shard codec][C05-code3]
- **Contamination.** Medium. The public config patch and defaults are easy to retrieve. The synchronous-only omission and private request trace distinguish a memorized planner patch from a fix through the active call path.
- **Private transformation.** Omit the two explicit keyword arguments when the synchronous partial-shard loader calls `get_ranges_sync`. Leave sync dispatch, async forwarding and the planner unchanged. The store still uses valid defaults, making the regression invisible to value-only tests and to the original coalescing-configuration patch.
- **Hidden verifier · `new_test`.** Use an instrumented sync-capable store and the async peer with the same encoded bytes. Record index reads separately from data reads. Pick a partial selection touching separated chunks where tight limits split requests that the defaults merge. Test the gap and merged-span limits independently; also require permissive limits to merge eligible reads, verify bytes match and sample a full-shard control. Assert ranges and total bytes, with no timing threshold or cloud service.
- **Canonical environment.** Linux CPython 3.12, NumPy, Numcodecs, pytest-asyncio and the checkout installed editable for generated version metadata. A CPU buffer and local or in-memory store suffice. Explicitly select a store and array read path whose sync support is exercised.
- **Value and difficulty.** Medium. Performance diagnosis depends on tracing dispatch and proving amplification while output values remain valid. The likely patch is small after proving which caller dropped policy.

### 6. C06 · pytest-xdist · Trace a steal across worker prefetch and failure

> Two local workers use `--dist worksteal`. Explain what the controller and donor own during a steal request, what happens if one requested test has already been prefetched on the donor, and how pending work is treated if the donor dies before answering. Trace the relevant events. Use a concrete queue timeline rather than general multiprocessing advice.

- **Public evidence.** The worker advances `nextitem_index` from its queue before invoking the test protocol. It removes a requested set under the queue lock only when every requested item is still there. The controller updates ownership on the `unscheduled` response and clears a dead donor's outstanding request in `remove_node`. [scheduler introduction](https://github.com/pytest-dev/pytest-xdist/pull/862) · [current scheduler][C06-code1] · [worker][C06-code2] · [controller events][C06-code3] · [worker tests][C06-code4]
- **Contamination.** Low. The docs describe work stealing and minimum queue depth. Grade exact event order and how each of two private timelines changes ownership, details for which recalling the introduction is insufficient.
- **Private transformation.** Use the unmodified snapshot. Give a timeline making controller pending indices differ from queue contents. After the receiver becomes idle, let the donor prefetch one requested index before it processes the command. Include a separate branch in which it dies after an acknowledged completion but before replying to a new steal. Specify event order and queue contents where it matters.
- **Hidden rubric · `checkable_answer`.** Require distinction among current, prefetched, locally stealable and controller-assigned indices; all-or-none removal and an empty acknowledgement; controller ownership change only on reply; tail selection, the minimum pending threshold and only one outstanding request. In the crash branch, the first remaining pending index is reported as the crash item, the remaining indices are returned to global pending, and the outstanding request clears. Credit students who state that the controller's inferred crash item depends on observed completion events.
- **Canonical environment.** Linux CPython 3.12, pytest, execnet, filelock, editable xdist with subprocess autoload. Two local workers or a mocked-controller timeline.
- **Value and difficulty.** Medium. It grades a protocol trace across a scheduler and a worker process. A strong answer follows the actual event handlers and shows which tests can be executed, moved or reported as crashed on each branch.

### 7. C07 · Pluggy · Review entry-point metadata changes

> Review a staged refactor of entry-point registration and removal. Assess the supplied review comments, patch the confirmed issues, and explain which comments require no code change. Report behavior for both a customized plugin manager and the default manager.

- **Public evidence.** `load_setuptools_entrypoints` skips filtered/blocked names, then uses the actual return of `register` to name the distribution entry and increment the count. `unregister` handles plugins with or without hook callers and removes distribution metadata by registered name. The public fix focused on declined registrations. [public fix][C07-event] · [manager implementation][C07-code1] · [existing manager tests][C07-code2]
- **Contamination.** Medium. The public patch reveals decline handling and why the returned name matters. The staged change already retains the decline check; require diagnosis of independently stale cleanup and rejection of that misleading report.
- **Private staged diff and findings.** Keep the decline check, but store metadata by the entry point's original name. Also nest metadata removal under the branch that has hook callers. Include reports that renamed registrations lose usable dist-info and no-hook plugin removals leave stale entries, a plausible claim that a preblocked entry-point import still executes, a claim that declined registration increments the result count, and one optional naming nit. The first two go to the grader as genuine; the next two are contradicted by preserved code.
- **Hidden verifier · `new_test`.** Use synthetic dist metadata and a subclass that delegates with a canonicalized name and returns that actual name. Check loading, enumeration, zero-hook unload and re-register, count on decline, and zero `load()` calls for a blocked name. Score false positives separately using required disposition IDs plus cited evidence, so a patch alone earns only the behavioral points.
- **Canonical environment.** Linux CPython 3.12 with pytest, local metadata fakes and installed distribution metadata for the checkout. No discovery of external plugins in the verifier.
- **Value and difficulty.** Medium. Models must understand one registry invariant across multiple APIs. The patch should restore metadata lifecycle while leaving entry-point eligibility and hook dispatch alone.

### 8. C08 · Ninja · Explain two builds with an unchanged generated output

> A single generator produces a header whose bytes do not change and a manifest whose bytes do change. Two downstream edges depend on those outputs separately. For the supplied incremental-build traces, explain why one downstream edge is pruned during the run, what a fresh Ninja process uses to decide whether to run the generator, and what changes if the build log is removed. Cite the implementation.

- **Public evidence.** `Builder::FinishCommand` restats outputs and calls `Plan::CleanNode` for unchanged ones with `restat`. The dirty scan can use a build-log mtime rather than the output file mtime for such an edge, and independently checks the command hash for ordinary rules. Existing tests include an edge with a single dependent output still dirty. [graph dirty-state logic][C08-code1] · [build execution][C08-code2] · [restat tests][C08-code3] · [manual](https://ninja-build.org/manual.html) · [dirty-scan history][C08-event]
- **Contamination.** Low. Public docs and tests explain restat in general. The private graph and observations require reasoning about which output and which timestamp affect which process.
- **Private transformation.** Keep upstream. Author a compact build graph with a mixed-output edge and explicit input dependencies for two consumers. Supply stamped observations for an initial build, an input edit that rewrites only one output, a clean rerun, and a rerun after log deletion. Use ordinary rules; include an order-only dependency only as a separate control.
- **Hidden rubric · `checkable_answer`.** Require per-output comparisons, downstream pruning after a successful command, which outputs actually feed each consumer, and the use of recorded mtime and command hash in the next process. With the log removed and the unchanged output older than the input, explain why the producer is dirty again. Require a concrete prediction for the two consumers in each trace and support it with the actual graph. No grading on exact human-readable `-d explain` wording.
- **Canonical environment.** Linux, GCC/G++, CPython for bootstrap, pinned Ninja checkout, local filesystem with reliable mtimes. Build from source and use the built binary. Use a fake disk or explicit observed mtime ordering when packaging.
- **Value and difficulty.** Medium. The same visible result can arise from two separate code paths. The task probes old versus new process state and evidence-based performance diagnosis.

### 9. C09 · egg · Design a pausable optimizer session

> Review a proposal to pause an egg `Runner` between rule applications, serialize its e-graph and roots, and resume later with the same observable results as uninterrupted optimization. Assess what the current implementation guarantees, then specify a viable first version and the tests it would need. Provide a minimal counterexample to one overly broad claim.

- **Public evidence.** `Runner::run` rebuilds before the loop. Within an iteration it runs hooks, searches, applies, and rebuilds before gathering iteration data. `EGraph::rebuild` handles pending congruence repair and metadata propagation. Runner-owned scheduler state, hooks, budgets and history participate in behavior. Borrowable rewrites in nearby history make the lifetime issue concrete. [runner][C09-code1] · [e-graph][C09-code2] · [rewrite representation][C09-code3] · [borrowed rewrite work][C09-event] · [rebuild contract](https://egraphs-good.github.io/egg/egg/struct.EGraph.html#method.rebuild)
- **Contamination.** Low. A model can recall lazy rebuilding from egg's paper and tutorial. The requested durable semantics, counterexample and runner-owned state still need code evidence.
- **Private transformation.** Keep upstream. Provide a fictional maintainership proposal covering two use cases: pause/resume in the same process and durable restart. Require equivalence of the extracted value for a deterministic run within a fixed iteration budget. Ask the author to define separately whether scheduler timing, hook effects and iteration reports are part of the contract. Supply a small case where a child union only induces parent congruence after rebuild.
- **Hidden rubric · `checkable_answer`.** Require a clean publication boundary, valid root IDs, treatment of analysis queues/data and explanations, restoration or explicit exclusion of scheduler and hook state, and a limit convention for iterations and elapsed time. Require a counterexample in which an e-graph-only snapshot loses something observable under the chosen contract. Accept multiple architectures if each states what is preserved and has a bounded, testable migration.
- **Canonical environment.** Linux with pinned Rust stable; egg's ordinary features and a deterministic custom analysis/scheduler fixture. Optional ILP solver excluded from this design.
- **Value and difficulty.** Large. The solver must identify ownership and checkpoint semantics before promising a serialization feature. The evidence anchors can be graded mechanically before judging the trade-off analysis.

### 10. C10 · Lark · Isolate cursors across speculative parser branches

> Forking an interactive LALR parser works on some inputs, but advancing one branch can change where another resumes or reports an error. Reproduce the interference with a partially consumed multiline input, restore branch independence, and keep token values and source positions correct.

- **Public evidence.** The upstream patch made the copied parser state and its interactive wrapper refer to the same new lexer thread. The thread copies the lexer state while sharing the lexer implementation. `LexerState.__copy__` separately copies its mutable line counter and preserves source text and last token. [copy fix][C10-event] · [lexer state][C10-code1] · [interactive API][C10-code2] · [parser state][C10-code3] · [parser tests][C10-code4]
- **Contamination.** Medium. The public parser-copy patch localizes the area. It already exists in the starting state. Its literal replay leaves the new lower-layer line-counter alias intact.
- **Private transformation.** Preserve the upstream wrapper/state fix. Make a freshly constructed lexer state share its source state's mutable line counter, as if a cleanup treated the counter as source metadata. Give the task a partially advanced contextual lexer using multiline input; the previous patch leaves this lower-layer alias in place.
- **Hidden verifier · `new_test`.** Advance two independently created branches in alternate order after a common prefix. Assert each resumes with the correct token sequence and positional metadata, including an error after a newline. Include the `as_immutable`/mutable conversion boundary as a control for copying, and check that the normal default copy retains parser values. Avoid asserting that arbitrary custom state must deep-copy unless the public contract promises it.
- **Canonical environment.** Linux CPython 3.12, pytest, local grammar strings. Use Lark's built-in LALR lexer and parse API; no optional external parser is required.
- **Value and difficulty.** Small. The repair is short. The work is identifying which mutable object remained shared despite distinct wrapper, parser-state and lexer-thread objects. This makes a useful lower-bound calibration task.

### 11. C11 · MCP Python SDK · Carry map annotations through tool output

> Tools returning string-keyed mappings can publish structured output directly as a JSON object. Extend this behavior so Pydantic metadata on the mapping itself affects both the advertised output schema and result validation. Keep the existing wire shape and the behavior of tools that opt out of structured output.

- **Public evidence.** The SDK normalizes annotated return types, dispatches to `_create_output_model`, and uses a cached `TypeAdapter` for schema and data. The string-keyed generic path selects the stripped type, and bare `dict` builds its own normalized type. The public patches normalized spelling and bare collection behavior. The current source comments already point at the generic-path omission. [typed-map change][C11-event] · [bare collections](https://github.com/modelcontextprotocol/python-sdk/pull/3758) · [schema and result code][C11-code1] · [tests][C11-code2] · [guide][C11-code3]
- **Contamination.** Medium. The current TODO and public typed-map patch can point directly to the generic branch. Require bare-map and explicit result cases plus wire-shape tests to retain diagnostic depth.
- **Private transformation.** Request top-level metadata preservation for bare and typed string-map forms. Keep the current object representation and explicit `CallToolResult` behavior. Supply one ordinary return-value case and one explicitly structured result case so a change limited to JSON Schema generation is insufficient.
- **Hidden verifier · `new_test`.** Register live tools with local fixtures. Check that a mapping-level size constraint appears in advertised schema, valid output is a direct object, and too-small or too-large output fails validation. Check bare `dict`, `dict[str, T]`, and `typing.Dict[str, T]`; additionally exercise annotated `CallToolResult` and a wrapped non-string-keyed mapping plus the explicit opt-out. Choose a supported mapping-level constraint rather than Pydantic-specific unsupported metadata.
- **Canonical environment.** Linux CPython 3.12, the pinned SDK plus its matching local `mcp-types` workspace package and Pydantic. Use in-memory tool execution. No network or credentials.
- **Value and difficulty.** Medium. The documented TODO lowers localization difficulty. The task still requires preserving compatibility across return annotation normalization, schema, validation and serialization. Keep its weight below C04 or C01.

### 12. C12 · Accelerate · Scope paired checkpoint hooks

> Add a context-manager API to `Accelerator` that installs a pair of save-state and load-state pre-hooks for a temporary checkpointing policy. Keep existing persistent registration calls working. The temporary hooks should compose with nested scopes and be removed even when the body or setup fails.

- **Public evidence.** The existing save and load pre-hook registration methods use separate ordered registries and return removable handles. The actual save/load entry points call those registries with distinct payloads. Existing tests check round-trips with hooks; a nearby change seeds that fixture to avoid random collisions. [test history][C12-event] · [registration and invocation][C12-code1] · [hook tests][C12-code2]
- **Contamination.** Low. Context-manager patterns and removable handles are standard and useful. The private API contract and rollback case still require reading both registration and checkpoint entry points.
- **Private transformation.** Add a fresh scoped pairing API, for example `accelerator.checkpoint_hooks(save_hook, load_hook)`. Both callbacks are required; use the same callback contracts as persistent APIs. Put the scope on the `Accelerator` instance. The case is an evaluator that reads a temporary lightweight checkpoint format, then continues ordinary training in the same process.
- **Hidden verifier · `new_test`.** Use a small linear model and local checkpoint directories. Verify actual save and load invoke the right callbacks in registration order. Assert nested scope exit removes only its own pair, an exception in the scope restores the original hooks, and a forced failure installing the second handle removes the first. Preserve the original raised exception and leave persistent handles valid. Changing registrations from inside a currently executing hook is outside this API contract.
- **Canonical environment.** Linux CPython 3.12, CPU Torch 2.15.0+cpu or one supported pinned replacement, Accelerate plus its normal Python dependencies. Single process and small local tensors; no CUDA, model download or FSDP.
- **Value and difficulty.** Medium. The modification is an API and state-lifecycle change. A sound solution reuses existing registrations, bounds ownership to the context, and cleans up partially completed setup.

### 13. C13 · Meson · Review a CMake probe caching refactor

> Review a proposed deduplication of repeated CMake calls during in-process configuration. For each finding, determine whether current behavior in the staged revision is wrong. Fix confirmed defects and keep caching for repeatable queries. Explain which proposed changes you rejected.

- **Public evidence.** A prior failure required clearing both dependency info and CMake executor results across in-process runs. `CMakeExecutor.call` includes executable path, arguments, build directory and the effective environment in its cache key, and supports bypass for calls that produce files. A toolchain probe uses that bypass. [cache reset][C13-event] · [previous reset](https://github.com/mesonbuild/meson/commit/317287039ee73071632cb1c2e48adefe7dff6aa9) · [executor][C13-code1] · [toolchain call][C13-code2] · [in-process harness][C13-code3]
- **Contamination.** Medium. A known cleanup patch identifies a related cache. It already runs after each configure and does not repair either new within-run defect.
- **Private staged diff and findings.** Remove effective environment from the result-cache key, and in the toolchain probe drop `disable_cache=True` on the call that must produce configure artifacts. Keep the build directory in the key and current `finally` cleanup. Stage reports for the two actual defects, a claim that differently spelled directories already share cache entries, a claim that an exception skips the `finally` cleanup, and an optional refactoring nit. The false directory claim assumes two distinct absolute build directories; path aliasing is outside that supplied case.
- **Hidden verifier · `new_test`.** Drive the same synthetic probe under two environments and assert the results differ. Run a side-effecting call twice at the same path after removing its artifact and require it to recreate the file. Verify a repeated pure query still hits the cache, and a failing in-process configure does not leave cache entries for the next run. Grade the two false findings against distinct code evidence.
- **Canonical environment.** Linux CPython 3.12, CMake, C compiler and Ninja. Use only local CMake projects or a hermetic fake for the cache-key case, with a real small invocation to prove the side effect.
- **Value and difficulty.** Medium. It combines computation identity and I/O semantics with independent review judgment. A blanket cache disable should fail the pure-query control.

### 14. C14 · Maturin · Document migration to a dedicated PGO training group

> Add a short migration and troubleshooting guide for a Python extension that is moving its PGO training dependencies out of `dev`. Show the project configuration and how to diagnose a missing training dependency in the temporary environment. Cover both environment setup paths and cite the behavior that the implementation actually guarantees.

- **Public evidence.** The existing configuration reference documents the default and a custom group. In `pgo.rs`, Maturin installs an instrumented wheel first, checks that the exact selected group exists, exports requirements via uv if detected, and otherwise uses pip's group option. Nonzero group export/install exit statuses shown in this path warn and continue; subprocess launch failures may propagate. [PGO change][C14-event] · [implementation][C14-code1] · [configuration guide][C14-code2] · [model/parser][C14-code3] · [existing fixture][C14-code4]
- **Contamination.** Medium. The configuration guide provides a ready-made happy path. The private failure transcripts require checking exact status handling, environment lifetime and uv invocation against source.
- **Private transformation.** Give a fresh fixture with a named training group, a source checkout already on modern Maturin, and two transcripts: absent group and nonzero dependency-group install. Ask for a guide change plus one audit explanation. Require guidance for a user expecting dependency versions from an existing uv lockfile, including that the implementation uses `uv export` without `--locked` and how to check lock freshness independently. Preserve scope to docs.
- **Hidden rubric · `checkable_answer`.** Parse the submitted TOML example. Check that `pgo-command`, group declaration and group selection agree; identify default and absent-group behavior, total order of instrumented wheel installation and training, uv export/install versus pip group install, the pip version floor from the warning, and the distinction between launch failure and a subprocess nonzero status. Require source lines for lockfile claims. A warning can precede a later training failure, and missing groups can silently skip dependency-group installation.
- **Canonical environment.** CPython 3.12 and the repository checkout for source-based grading. Pin uv and modern pip only if probing command-line examples. Full PGO adds a matched LLVM profile-data tool, Cargo and a second build. The docs task can grade configuration and command facts without imposing that cost.
- **Value and difficulty.** Medium. Copying the config guide gives only the happy path. The task exercises operational documentation that follows implementation through a real migration and its failure branches.

### 15. C15 · Dask Distributed · Specify freshness and coverage of scheduler identity

> Design a backward-compatible way for an asynchronous client to obtain a fresh worker identity snapshot while periodic summary polling continues. Use the supplied out-of-order completion timeline. State what synchronous and asynchronous callers can rely on today, then propose API and test semantics for the new behavior.

- **Public evidence.** Explicit sync queries return the refresh result from their call, while `scheduler_info` on an async client returns a cache. The periodic default asks for zero worker entries. `_wait_for_workers` can also publish identity values with full worker coverage. This means the actual cached worker list can depend on recent operations. [sync race fix][C15-event] · [client refresh, wait and getter][C15-code1] · [server identity][C15-code2]
- **Contamination.** Low. The public patch explains one sync interleaving. It gives no async coverage or freshness contract for the supplied multi-writer timeline.
- **Private transformation.** Preserve the sync fix. Provide a case where a slow periodic summary overlaps a request for all workers, then inject an intervening worker change into the timeline. Ask for compatible coverage and freshness semantics rather than for a specific cache implementation.
- **Hidden rubric · `checkable_answer`.** Grade identification of all cache writers, count semantics (`0`, positive `n_workers`, `-1`), sync versus async call paths and failure behavior of refresh. Require a precise rule for stale or narrower responses and behavior when the cluster changes within a polling interval, plus three controlled tests. Accept a direct explicitly awaitable RPC or separated caches with a clear ordering/coverage policy. Treat fetch completion or local sequence as local ordering unless a real server epoch is provided.
- **Canonical environment.** Linux CPython 3.12, pinned Dask and Tornado; in-process cluster or fake scheduler RPC with controlled futures. A design review can be shown against checked-out source and a small trace.
- **Value and difficulty.** Large. It probes API compatibility and how code makes meaning out of asynchronous results. It is a viable alternate to C09 for a runtime-focused form.

### 16. C16 · xarray · Correct centered rolling edge indices

> Centered rolling `argmin` and `argmax` return plausible but incorrect indices near the leading boundary for some even window sizes. Find the mismatch between window construction and index correction. Cover eager and lazily chunked arrays and preserve existing behavior for missing data and trailing windows.

- **Public evidence.** Rolling extrema results are converted from padded-window positions to indices relative to the real portion of the window. The current correction uses `window // 2` for centered left padding. The historical fix clipped a different failure caused by a padding sentinel tying with a real value. [tie fix][C16-event] · [index correction][C16-code1] · [tests][C16-code2] · [window construction][C16-code3]
- **Contamination.** Medium. The public patch and original issue reveal padding correction. Restoring clipping cannot fix a non-tied even-window parity error.
- **Private transformation.** Use `(window - 1) // 2` only in the centered *correction* to model a parity convention borrowed from the other side of the window. Keep the actual padding in `Variable.rolling_window` and the tie fix. Choose strong, non-tied extrema so clipping cannot recover the correct oracle.
- **Hidden verifier · `new_test`.** Compare each reported edge index to a slow reference over explicitly sliced in-bounds windows. Test even and odd windows, centered and trailing, transposed dimensions, non-tied extrema, an existing tie case and `min_periods`. Run eager NumPy and a pinned Dask-backed configuration with a clear tie policy. Ensure at least one example distinguishes the mutation from upstream and no-op.
- **Canonical environment.** Linux CPython 3.12, NumPy, pandas and Dask. Start with optional rolling accelerators disabled to measure the core semantics, then validate any optional enabled backend that the task claims to cover.
- **Value and difficulty.** Medium. It is a numerical-semantic task with a small final repair. Select it if a separate suite form needs more array semantics and less compilation.

### 17. C17 · Safetensors · Trace a prefetch close across Python and Rust

> A prefetch loader has handed tensor A to the caller while another thread waits for tensor B. The loader then closes or a worker reports a failure. Trace which components own each allocation, what wakes each waiter, what can be returned by the outstanding take, and why a Python borrow error was possible in a previous implementation.

- **Public evidence.** The public fix changed close and context exit to shared borrows on a frozen loader. `take` detaches while waiting. The background layer signals stop and waits for allocator and worker shutdown, and close releases unclaimed owners. The native take path returns a worker failure when closure coincides with a recorded error. Stream handout is a separate operation. [borrow fix][C17-event] · [Python boundary][C17-code1] · [native worker and sink][C17-code2] · [upstream tests][C17-code3] · [side-stream contract](https://github.com/safetensors/safetensors/pull/939)
- **Contamination.** Medium. The public PR gives away the Python borrow conflict. Weight it as a minor rubric item and grade transfer, thread shutdown, error propagation and device ordering independently.
- **Private transformation.** Keep upstream. Author three traces with a claimed owner, an unclaimed owner, and a take racing either successful handoff or close. Include a worker-failure trace with an error already published. Require separate accounting for the Rust-to-Python ownership transfer and stream synchronization. The public bug description can answer the borrow fragment only.
- **Hidden rubric · `checkable_answer`.** Require the PyO3 borrow distinction, where interpreter detachment and reattachment happen, background allocator shutdown, native worker join, how unclaimed owners are retrieved and dropped, and why already handed-out tensors survive. Distinguish already-committed handoff from a wait that observes close or worker error. Require evidence for `current_stream`/`hand_out` and separate a memory ownership fact from a device ordering fact.
- **Canonical environment.** For source investigation, Linux plus the checkout and optionally CPU Torch to inspect unrelated CPU behavior. Running the same prefetch path needs compatible CUDA Torch and a supported GPU. Reserve hardware-dependent validation for a dedicated environment.
- **Value and difficulty.** Large. This is the deepest runtime ownership investigation in the pool. It overlaps C04 on native lifetime, but brings concurrent allocation and GPU stream order at higher setup cost.

## 3. Initial external suite

Start with the four-repository pilot. Add the other slots once task authoring validates their oracle and no-op behavior. The full proposal is **14 tasks across 14 repos**, with **4 bugfixes, 3 features, 3 investigations, 2 reviews, 1 design, and 1 documentation task**. That is approximately 29%, 21%, 21%, 14%, 7%, and 7%. The extra review slot gives two distinct settings for measuring false-positive triage. C15, C16, and C17 remain alternatives for a later suite form.

| Slot | Candidate | Type and grade route | Why this slot is here |
|---|---|---|---|
| 1 | C01 xDSL | Bugfix · `new_test` | IR ownership across callbacks, nested blocks and a live rewrite worklist. |
| 2 | C03 AnyIO | Bugfix · `new_test` | Cancellation and handoff under explicit task order across two backends. |
| 3 | C05 Zarr | Bugfix · `new_test` | Performance diagnosis with stable measurements of bytes and requests. |
| 4 | C10 Lark | Bugfix · `new_test` | Small calibration task for state aliasing in unfamiliar code. |
| 5 | C04 Tokenizers | Feature · `new_test` | Native batch layout, Python/Rust ownership and capsule ABI. |
| 6 | C11 MCP SDK | Feature · `new_test` | Public tool schemas and runtime result validation must agree. |
| 7 | C12 Accelerate | Feature · `new_test` | ML checkpoint hooks and cleanup on partial setup or failure. |
| 8 | C02 tinygrad | Investigation · `checkable_answer` | Explains compilation, reuse and process concurrency across subsystems. |
| 9 | C06 pytest-xdist | Investigation · `checkable_answer` | Simulates ownership and queue state during reassignment and worker loss. |
| 10 | C08 Ninja | Investigation · `checkable_answer` | Traces persistent incremental-build state across process boundaries. |
| 11 | C07 Pluggy | Review · `new_test` | Scores genuine defects and restraint in an API registry. |
| 12 | C13 Meson | Review · `new_test` | Separates cache identity from external side effects in build tooling. |
| 13 | C09 egg | Design · `checkable_answer` | Judges whether the model can bound an architecture change with explicit invariants. |
| 14 | C14 Maturin | Docs/migration · `checkable_answer` | Requires actionable migration guidance consistent with runtime behavior. |

Tokenizers, Ninja, and egg have native build or test steps. The initial suite's verifiers can all run on Linux CPU; the Maturin document has a source-based rubric and the tinygrad build trace can run on a pinned x86 renderer. Use a fresh agent context per task to avoid carry-over, including between tasks in different repositories.

## 4. Repeatable variant workflow

1. **Select the invariant.** Record the observed failure or maintenance need, its public issue/patch if applicable, and the invariant that should survive in a second case. A good invariant is expressible as expected behavior under valid user inputs. Discard ideas that depend on reproducing an obsolete build or transplanting internals without the original ownership or state boundary.
2. **Choose the modern base.** Pin an exact upstream commit and a single canonical image or lock per benchmark repository. Store the image digest, package sources and toolchain versions. Allow platform/backend matrices inside that environment where they are part of the task. Keep the same base environment for the original, mutant and solution runs.
3. **Document the real maintenance story.** Name the call path, user-visible symptom, and why a maintainer might make the proposed change. Keep normal repo structure, coding conventions, docs and tests. A symptom-only prompt still supplies environmental facts and observable behavior a developer would have.
4. **Decide the transformation.** Choose a nearby path, newly combined valid conditions, a current-snapshot regression, or a proposed feature. Keep a minimal private diff with its rationale. If the same three upstream changed lines already solve the new behavior, pick a different case or make it an explicit contamination control.
5. **Give the verifier author the contract and fixture constraints.** Have them start with independent expected behavior, following code for investigation ground truth. Write tiny counterexamples and complementary controls that disprove the obvious wrong fixes. For output validation, hit a normal entry point. For performance, grade a stable operation/byte/allocation budget and use timing for diagnosis. For async tests, use events or a fake clock. For design responses, write claim-level anchors plus acceptance criteria for alternative designs.
6. **Validate clean, mutant, and oracle states.** Run unchanged public slices on the clean snapshot. For an injected regression, prove private tests pass clean and fail mutant for the predicted reason; then validate an independently derived repair. For a new feature, the unmodified task state should fail the new contract while public behavior still passes. Run bounded retries from cold and warm states. If a test flakes or the baseline breaks on installation, fix the fixture or replace the candidate before promoting it.
7. **Test memorization and common shortcuts.** Apply the original upstream patch when it applies. On a base that already contains it, test the remembered fix behavior as a semantic control. Record whether the variant still fails. Also try no-op, a narrow symptom patch, and an overbroad fix such as bypassing caches or swallowing errors. Do not reject a candidate merely because the correct repair is short.
8. **Keep author provenance tied to the instance.** Record public URLs, base hash, task input hash, environment digest, variant family, private mutation, verifier, oracle revision and control results. Preserve third-party licenses. Keep private refs, generated reporting fixtures, and expected outputs outside the agent-visible snapshot. Author briefs in this report contain answers and should stay outside benchmark context.
9. **Materialize exactly what the agent receives.** Include source, normal test breadcrumbs, user-facing task and allowed fixture inputs. Inspect task package contents and git refs for accidental exposure of author notes, expected outputs, or fix commits. Check that the user-visible task tells a coherent engineering story on its own.
10. **Re-run the packaged instance.** Compare clean and no-op runs from the canonical environment, then rerun oracle after export. Capture commands, stable assertions, skip reasons and failure classifications. Measure installation separately from task time. Version a task only after both authoring and evaluation understand what its score means.

### Explicit controls for public-source lookup

A private mutation on public HEAD is new as a task instance, but a live agent with network access can diff against pristine HEAD and restore the removed behavior. A hidden test cannot by itself distinguish a reasoned repair from a successful source diff. For a code-only comparison, stage all dependencies before evaluation and run each model with the same declared source-access policy. For an open-web comparison, add a pristine-source reconstruction control and report that result separately. Prefer unimplemented features with new contracts, investigation fixtures, staged reviews, or variants against a legitimate follow-on change when direct public diffs are likely. Preserve license and provenance in the private build record regardless of what task metadata is shown during the run.

For a mixed review, score deterministic behavior and finding dispositions independently, and record each accepted and rejected finding rather than collapsing all behavior into one pass flag. For investigation and design, assign partial credit to atomic claims backed by code. Use human or model judgment for design trade-offs only after checking the factual anchors.

### Controlled sibling variants

Create siblings when the change isolates a capability you care about. Group them by invariant and report both per-instance performance and per-family aggregation. Keep siblings out of the same session or holdout split, and randomize ordering across separate runs. A model that sees the diagnostic answer in one sibling can solve the next with transferred context.

| Intervention | What it measures | Keep fixed | Good starting point |
|---|---|---|---|
| Exact file hint vs symptom | Localization cost | Repo, task state, failing behavior and score rubric | C01 or C10 |
| Repro supplied vs symptom only | Ability to provoke the fault | Severity, environment and hidden coverage | C03 with the same cancellation ordering |
| One defect vs two interacting defects | Correctness under coupled state changes | A shared invariant and common controls | C07, where registration and removal jointly own metadata |
| Patch-first vs investigation-first | Quality of diagnosis when asked to reason before editing | Same fixture, budget and behavioral grading | C05, with request counts in both siblings |

Run two independent variants for a small pilot before creating a large family. For hint and repro interventions, use paired comparisons and never count them as independent diversity. Keep one canonical report per model with correctness by task form, time/cost, and failure mode. Track ungraded task outcomes caused by a broken environment separately from model errors.

## 5. Feasibility checkpoint

I built or ran relevant stock test slices for **all 14 proposed suite repositories**. These checks covered the pinned source points below and establish a practical starting stack. They leave the candidate-specific verifier, repeated runs in isolated images, and checks against upstream-patch replay for the authoring stage. The exploratory run used a shared scratch venv to keep dependency resolution cheap. Each production benchmark repo should have its own locked environment and pinned test entry point.

| Candidate | Stock baseline check | Observed result |
|---|---|---|
| C01 xDSL | `pytest -q tests/pattern_rewriter/test_pattern_rewriter.py` | 53 passed |
| C02 tinygrad | `DEV=CPU:X86 pytest -q test/null/test_schedule_cache.py` | 3 passed. Default Clang-based execution initially failed because Clang was absent. |
| C03 AnyIO | `pytest -q tests/streams/test_memory.py` with AnyIO and timeout plugins and Trio installed | 100 passed, 33 skipped in this runner |
| C04 Tokenizers | `maturin develop --locked`; selected tests in `test_encoding.py`, `test_encode.py` and `test_padding.py`, with upstream BERT/GPT-2 fixtures, NumPy and CPU Torch | Native editable wheel built; 15 passed. An offline WordLevel probe confirmed batch ordering, padding behavior, both scalar capsule ABIs and buffer independence after producer deletion. The proposed batch exporter has yet to be implemented. |
| C05 Zarr | `pytest -q tests/test_coalesce.py`; targeted `tests/test_codecs/test_sharding.py -k 'partial_shard_read or multiple_chunks_partial'` | 31 planner/store tests and 24 shard tests passed |
| C06 pytest-xdist | `pytest -q testing/acceptance_test.py testing/test_remote.py -k 'worksteal or steal'` with installed plugin visible to subprocesses | 4 passed |
| C07 Pluggy | `pytest -q testing/test_pluginmanager.py testing/test_tracer.py` | 113 passed |
| C08 Ninja | Bootstrapped Ninja from source, built `ninja_test` with GoogleTest v1.17.0, ran `ninja_test --gtest_filter='*Restat*'` | 13 passed |
| C09 egg | `cargo test --lib` | 22 passed |
| C10 Lark | `pytest -q tests/test_parser.py tests/test_trees.py -k 'interactive_parser or transformer'` | 22 passed, 35 skipped |
| C11 MCP SDK | `pytest -q tests/server/mcpserver/test_func_metadata.py` using the local SDK and mcp-types on the import path | 65 passed |
| C12 Accelerate | `pytest -q tests/test_accelerator.py -k save_load_model_with_hooks` with CPU Torch | 2 passed |
| C13 Meson | `python run_unittests.py FailureTests.test_dependency_invalid_method` with CMake, Ninja and GCC on the path | 1 passed |
| C14 Maturin | `cargo test --locked --no-default-features --lib test_pgo_command` | 2 passed. This covered configuration parsing; full profile generation was outside the baseline slice. |
| C15 Dask Distributed | `pytest -q distributed/tests/test_client.py -k 'test_scheduler_info or test_wait_for_workers_updates_info'` with its pytest plugins | 3 passed |
| C16 xarray | `pytest -q xarray/tests/test_rolling.py -k 'argmin or argmax'` | 52 passed, 104 skipped in this runner |
| C17 Safetensors | Source and public patch inspection | CUDA prefetch remained source-verified only |

Commands are slice selectors. In the shared environment I disabled unrelated pytest plugin autoload where compatible and enabled the plugins each checkout needed. pytest-xdist subprocess tests required their installed plugin to autoload. Editable installs generated package metadata for xdist and Zarr. Working pins included CPython 3.12.14, pytest 9.2.0, Trio 0.35.0, execnet 2.1.2, NumPy 2.5.5, Numcodecs 0.17.1, Pydantic 2.14.4, GCC 14.2.0, CMake 4.4.5, Maturin 1.16.0, CPU Torch 2.15.0+cpu, Rust 1.100.0 for Tokenizers and Maturin, and repository-selected Rust 1.94.1 for egg. The CPU Torch wheel came from the dedicated CPU index. Use a checked-in dependency lock and cache the artifacts before running the benchmark.


## Source anchors

Snapshot dates are Git committer dates. A source event and a proposed snapshot can differ. For C01, C02, C05, C06 and C09, the linked event is adjacent history. The proposed task is grounded in the pinned code, and the event is not a claim that upstream experienced the proposed regression.

- **C01 · xdslproject/xdsl** · Snapshot [`a7eb17c19b273b5dd3d2ffcc770413a1dded06af`][C01-snapshot] (2026-11-19). Source event [core: add Operand and Successor Use subclasses (#6756)][C01-event] (2026-11-18). [`pattern_rewriter.py`][C01-code1] · [`core.py`][C01-code2].
- **C02 · tinygrad/tinygrad** · Snapshot [`1f8b729503a459ce5798045f5e323b81ff068068`][C02-snapshot] (2026-11-20). Source event [canonicalize ast buffers before instruction selection [pr] (#19463)][C02-event] (2026-11-20). [`realize.py`][C02-code1] · [`__init__.py`][C02-code2] · [`worker.py`][C02-code3] · [`test_schedule_cache.py`][C02-code4].
- **C03 · agronholm/anyio** · Snapshot [`37ba52b9137d72764d3bcbd31842b58a1e1ea992`][C03-snapshot] (2026-11-20). Source event [Fixed certain pending tasks not woken up by the closing of memory object streams (#1443)][C03-event] (2026-10-31). [`memory.py`][C03-code1] · [`test_memory.py`][C03-code2] · [`streams.rst`][C03-code3].
- **C04 · huggingface/tokenizers** · Snapshot [`d9106448613a8b19cc6d1ad4212daed34bf2d95f`][C04-snapshot] (2026-11-20). Source event [feat(python): remove `numpy` dependency, implement `__dlpack__` (#2709)][C04-event] (2026-11-19). [`dlpack.rs`][C04-code1] · [`encoding.rs`][C04-code2] · [`test_encoding.py`][C04-code3] · [`tokenizers.pyi`][C04-code4].
- **C05 · zarr-developers/zarr-python** · Snapshot [`593d3942c8321145f4012afb7bc084bfc6c9d880`][C05-snapshot] (2026-11-19). Source event [feat: narrow partial reads of uncompressed chunks within a single row (#4611)][C05-event] (2026-11-18). [`_coalesce.py`][C05-code1] · [`store.py`][C05-code2] · [`sharding.py`][C05-code3] · [`test_coalesce.py`][C05-code4].
- **C06 · pytest-dev/pytest-xdist** · Snapshot [`9243bc1c844e27e2e8141f6223b33f12d9d5d39e`][C06-snapshot] (2026-11-17). Source event [Keep loadgroup metadata separate from node IDs][C06-event] (2026-09-22). [`worksteal.py`][C06-code1] · [`remote.py`][C06-code2] · [`dsession.py`][C06-code3] · [`test_remote.py`][C06-code4].
- **C07 · pytest-dev/pluggy** · Snapshot [`93de545c3a31880feaf0f6bb8870b30d602cf681`][C07-snapshot] (2026-11-19). Source event [Fix declined entry point distribution tracking][C07-event] (2026-10-21). [`_manager.py`][C07-code1] · [`test_pluginmanager.py`][C07-code2].
- **C08 · ninja-build/ninja** · Snapshot [`1a8fee23135e57cda12d47aedb19f795353fa13c`][C08-snapshot] (2026-11-03). Source event [Refactor dirty‑state recomputation with caching and cleanup][C08-event] (2026-07-18). [`graph.cc`][C08-code1] · [`build.cc`][C08-code2] · [`build_test.cc`][C08-code3] · [`manual.asciidoc`][C08-code4].
- **C09 · egraphs-good/egg** · Snapshot [`73975c9819efb4af2f3c6c1b44fa53f8c5742574`][C09-snapshot] (2026-09-28). Source event [feat: add RewriteBase<'a, L, N> to relax 'static bound on Rewrite (#365)][C09-event] (2026-04-09). [`run.rs`][C09-code1] · [`egraph.rs`][C09-code2] · [`rewrite.rs`][C09-code3].
- **C10 · lark-parser/lark** · Snapshot [`9a4fb9c7458e8155636773a3cded0016d52516da`][C10-snapshot] (2026-08-27). Source event [Fix InteractiveParser.copy() sharing the lexer thread with the original (#1641)][C10-event] (2026-08-27). [`lexer.py`][C10-code1] · [`lalr_interactive_parser.py`][C10-code2] · [`lalr_parser_state.py`][C10-code3] · [`test_parser.py`][C10-code4].
- **C11 · modelcontextprotocol/python-sdk** · Snapshot [`77001c96f9507be0f4d009b83210a384a5e08bda`][C11-snapshot] (2026-11-05). Source event [Treat `typing.Dict[str, X]` return annotations like `dict[str, X]` (#3756)][C11-event] (2026-10-24). [`func_metadata.py`][C11-code1] · [`test_func_metadata.py`][C11-code2] · [`structured-output.md`][C11-code3].
- **C12 · huggingface/accelerate** · Snapshot [`bd0703e3390ebb2b4eb1db5a0f1283f8edbc6091`][C12-snapshot] (2026-11-18). Source event [Seed checkpoint hook tests to avoid random signature collisions (#4574)][C12-event] (2026-11-16). [`accelerator.py`][C12-code1] · [`test_accelerator.py`][C12-code2].
- **C13 · mesonbuild/meson** · Snapshot [`fd664ae69810efbb4f36e19f148dd154f04511a6`][C13-snapshot] (2026-11-19). Source event [run_tests: clean the CMakeExecutor cache as well][C13-event] (2026-11-19). [`executor.py`][C13-code1] · [`toolchain.py`][C13-code2] · [`run_tests.py`][C13-code3] · [`failuretests.py`][C13-code4].
- **C14 · PyO3/maturin** · Snapshot [`c909db16c9f0838d42d79e0058b82379d47f2986`][C14-snapshot] (2026-11-16). Source event [feat: add configurable PGO dependency group (#3278) (#3310)][C14-event] (2026-10-22). [`pgo.rs`][C14-code1] · [`config.md`][C14-code2] · [`pyproject_toml.rs`][C14-code3] · [`pgo_check.py`][C14-code4].
- **C15 · dask/distributed** · Snapshot [`73db47bbafaf7e557b6db46807947c9eaa6252e3`][C15-snapshot] (2026-11-20). Source event [Fix race condition in Client.scheduler_info (#9375)][C15-event] (2026-11-20). [`client.py`][C15-code1] · [`scheduler.py`][C15-code2].
- **C16 · pydata/xarray** · Snapshot [`adcd4e9821d64cdfea9a43f263d1f273075cad33`][C16-snapshot] (2026-11-19). Source event [Fix negative indices in rolling argmin/argmax at array edges (#11900)][C16-event] (2026-11-18). [`rolling.py`][C16-code1] · [`test_rolling.py`][C16-code2] · [`variable.py`][C16-code3].
- **C17 · safetensors/safetensors** · Snapshot [`11319d360db5170565db914601fbf375762bf8eb`][C17-snapshot] (2026-11-20). Source event [fix(prefetch): close a loader while another thread takes from it (#938)][C17-event] (2026-11-20). [`lib.rs`][C17-code1] · [`unix.rs`][C17-code2] · [`test_pread_backend.py`][C17-code3].
- **C31 · PyO3/pyo3** · Snapshot [`be9e428ab7573552c65aa9e7a7a0c6d14b06fd5d`][C31-snapshot] (2026-11-19). Public API history [add PyOnceLock](https://github.com/PyO3/pyo3/pull/5223). [`once_lock.rs`][C31-code1] · [`free-threading.md`][C31-code2] · [`migration.md`][C31-code3].

[C01-event]: https://github.com/xdslproject/xdsl/commit/2c096c6e585a3330c2c6634fe4f7c8ad98b20b2b
[C01-code1]: https://github.com/xdslproject/xdsl/blob/a7eb17c19b273b5dd3d2ffcc770413a1dded06af/xdsl/pattern_rewriter.py#L697
[C01-code2]: https://github.com/xdslproject/xdsl/blob/a7eb17c19b273b5dd3d2ffcc770413a1dded06af/xdsl/ir/core.py
[C01-snapshot]: https://github.com/xdslproject/xdsl/commit/a7eb17c19b273b5dd3d2ffcc770413a1dded06af
[C02-event]: https://github.com/tinygrad/tinygrad/commit/3406fccf34814ed94cf1de78f341235a94316bbc
[C02-code1]: https://github.com/tinygrad/tinygrad/blob/1f8b729503a459ce5798045f5e323b81ff068068/tinygrad/engine/realize.py#L211
[C02-code2]: https://github.com/tinygrad/tinygrad/blob/1f8b729503a459ce5798045f5e323b81ff068068/tinygrad/codegen/__init__.py
[C02-code3]: https://github.com/tinygrad/tinygrad/blob/1f8b729503a459ce5798045f5e323b81ff068068/tinygrad/engine/worker.py
[C02-code4]: https://github.com/tinygrad/tinygrad/blob/1f8b729503a459ce5798045f5e323b81ff068068/test/null/test_schedule_cache.py
[C02-snapshot]: https://github.com/tinygrad/tinygrad/commit/1f8b729503a459ce5798045f5e323b81ff068068
[C02-jit]: https://github.com/tinygrad/tinygrad/blob/1f8b729503a459ce5798045f5e323b81ff068068/tinygrad/engine/jit.py
[C02-compiler]: https://github.com/tinygrad/tinygrad/blob/1f8b729503a459ce5798045f5e323b81ff068068/tinygrad/runtime/support/compiler_cpu.py
[C03-event]: https://github.com/agronholm/anyio/commit/576892e9f1ffd5417dec3bebfe9d8c3cbf5d47dc
[C03-code1]: https://github.com/agronholm/anyio/blob/37ba52b9137d72764d3bcbd31842b58a1e1ea992/src/anyio/streams/memory.py#L160
[C03-code2]: https://github.com/agronholm/anyio/blob/37ba52b9137d72764d3bcbd31842b58a1e1ea992/tests/streams/test_memory.py
[C03-code3]: https://github.com/agronholm/anyio/blob/37ba52b9137d72764d3bcbd31842b58a1e1ea992/docs/streams.rst
[C03-snapshot]: https://github.com/agronholm/anyio/commit/37ba52b9137d72764d3bcbd31842b58a1e1ea992
[C04-event]: https://github.com/huggingface/tokenizers/commit/2b11b806138807bd7a1cc5fa15c7d92a31ed8733
[C04-code1]: https://github.com/huggingface/tokenizers/blob/d9106448613a8b19cc6d1ad4212daed34bf2d95f/bindings/python/src/dlpack.rs#L71
[C04-code2]: https://github.com/huggingface/tokenizers/blob/d9106448613a8b19cc6d1ad4212daed34bf2d95f/bindings/python/src/encoding.rs
[C04-code3]: https://github.com/huggingface/tokenizers/blob/d9106448613a8b19cc6d1ad4212daed34bf2d95f/bindings/python/tests/test_encoding.py
[C04-code4]: https://github.com/huggingface/tokenizers/blob/d9106448613a8b19cc6d1ad4212daed34bf2d95f/bindings/python/python/tokenizers/tokenizers.pyi
[C04-snapshot]: https://github.com/huggingface/tokenizers/commit/d9106448613a8b19cc6d1ad4212daed34bf2d95f
[C04-batch]: https://github.com/huggingface/tokenizers/blob/d9106448613a8b19cc6d1ad4212daed34bf2d95f/bindings/python/src/compiled.rs#L172-L215
[C04-core]: https://github.com/huggingface/tokenizers/blob/d9106448613a8b19cc6d1ad4212daed34bf2d95f/tokenizers/tk-encode/src/tokenizer/pipeline/mod.rs#L463-L489
[C04-padding]: https://github.com/huggingface/tokenizers/blob/d9106448613a8b19cc6d1ad4212daed34bf2d95f/tokenizers/tk-encode/src/utils/padding.rs#L51-L80
[C04-roadmap]: https://github.com/huggingface/tokenizers/blob/d9106448613a8b19cc6d1ad4212daed34bf2d95f/README.md#L87-L114
[C05-event]: https://github.com/zarr-developers/zarr-python/commit/6eb45631d909cbf915c70d70a90e9d2726ad46fa
[C05-code1]: https://github.com/zarr-developers/zarr-python/blob/593d3942c8321145f4012afb7bc084bfc6c9d880/src/zarr/core/_coalesce.py#L61
[C05-code2]: https://github.com/zarr-developers/zarr-python/blob/593d3942c8321145f4012afb7bc084bfc6c9d880/src/zarr/abc/store.py
[C05-code3]: https://github.com/zarr-developers/zarr-python/blob/593d3942c8321145f4012afb7bc084bfc6c9d880/src/zarr/codecs/sharding.py
[C05-code4]: https://github.com/zarr-developers/zarr-python/blob/593d3942c8321145f4012afb7bc084bfc6c9d880/tests/test_coalesce.py
[C05-snapshot]: https://github.com/zarr-developers/zarr-python/commit/593d3942c8321145f4012afb7bc084bfc6c9d880
[C06-event]: https://github.com/pytest-dev/pytest-xdist/commit/ffa67feff7aafe4d2aefada6f9d356e9ea121278
[C06-code1]: https://github.com/pytest-dev/pytest-xdist/blob/9243bc1c844e27e2e8141f6223b33f12d9d5d39e/src/xdist/scheduler/worksteal.py#L199
[C06-code2]: https://github.com/pytest-dev/pytest-xdist/blob/9243bc1c844e27e2e8141f6223b33f12d9d5d39e/src/xdist/remote.py
[C06-code3]: https://github.com/pytest-dev/pytest-xdist/blob/9243bc1c844e27e2e8141f6223b33f12d9d5d39e/src/xdist/dsession.py
[C06-code4]: https://github.com/pytest-dev/pytest-xdist/blob/9243bc1c844e27e2e8141f6223b33f12d9d5d39e/testing/test_remote.py
[C06-snapshot]: https://github.com/pytest-dev/pytest-xdist/commit/9243bc1c844e27e2e8141f6223b33f12d9d5d39e
[C07-event]: https://github.com/pytest-dev/pluggy/commit/4d6b10d28b7af1b0a64e19cd2a709d519f2e06f4
[C07-code1]: https://github.com/pytest-dev/pluggy/blob/93de545c3a31880feaf0f6bb8870b30d602cf681/src/pluggy/_manager.py#L502
[C07-code2]: https://github.com/pytest-dev/pluggy/blob/93de545c3a31880feaf0f6bb8870b30d602cf681/testing/test_pluginmanager.py
[C07-snapshot]: https://github.com/pytest-dev/pluggy/commit/93de545c3a31880feaf0f6bb8870b30d602cf681
[C08-event]: https://github.com/ninja-build/ninja/commit/a658435634be58bdef424d2d1a36f7c194b81c69
[C08-code1]: https://github.com/ninja-build/ninja/blob/1a8fee23135e57cda12d47aedb19f795353fa13c/src/graph.cc#L237
[C08-code2]: https://github.com/ninja-build/ninja/blob/1a8fee23135e57cda12d47aedb19f795353fa13c/src/build.cc
[C08-code3]: https://github.com/ninja-build/ninja/blob/1a8fee23135e57cda12d47aedb19f795353fa13c/src/build_test.cc
[C08-code4]: https://github.com/ninja-build/ninja/blob/1a8fee23135e57cda12d47aedb19f795353fa13c/doc/manual.asciidoc
[C08-snapshot]: https://github.com/ninja-build/ninja/commit/1a8fee23135e57cda12d47aedb19f795353fa13c
[C09-event]: https://github.com/egraphs-good/egg/commit/ada51f472e242dbd8fcb844102457f322cc855d7
[C09-code1]: https://github.com/egraphs-good/egg/blob/73975c9819efb4af2f3c6c1b44fa53f8c5742574/src/run.rs#L526
[C09-code2]: https://github.com/egraphs-good/egg/blob/73975c9819efb4af2f3c6c1b44fa53f8c5742574/src/egraph.rs
[C09-code3]: https://github.com/egraphs-good/egg/blob/73975c9819efb4af2f3c6c1b44fa53f8c5742574/src/rewrite.rs
[C09-snapshot]: https://github.com/egraphs-good/egg/commit/73975c9819efb4af2f3c6c1b44fa53f8c5742574
[C10-event]: https://github.com/lark-parser/lark/commit/b974caecc8fcffa014afa22ee15b1fdb4a24e489
[C10-code1]: https://github.com/lark-parser/lark/blob/9a4fb9c7458e8155636773a3cded0016d52516da/lark/lexer.py#L457
[C10-code2]: https://github.com/lark-parser/lark/blob/9a4fb9c7458e8155636773a3cded0016d52516da/lark/parsers/lalr_interactive_parser.py
[C10-code3]: https://github.com/lark-parser/lark/blob/9a4fb9c7458e8155636773a3cded0016d52516da/lark/parsers/lalr_parser_state.py
[C10-code4]: https://github.com/lark-parser/lark/blob/9a4fb9c7458e8155636773a3cded0016d52516da/tests/test_parser.py
[C10-snapshot]: https://github.com/lark-parser/lark/commit/9a4fb9c7458e8155636773a3cded0016d52516da
[C11-event]: https://github.com/modelcontextprotocol/python-sdk/commit/5a3a23af65def4d636864d55701ff9395cad92d0
[C11-code1]: https://github.com/modelcontextprotocol/python-sdk/blob/77001c96f9507be0f4d009b83210a384a5e08bda/src/mcp/server/mcpserver/utilities/func_metadata.py#L493
[C11-code2]: https://github.com/modelcontextprotocol/python-sdk/blob/77001c96f9507be0f4d009b83210a384a5e08bda/tests/server/mcpserver/test_func_metadata.py
[C11-code3]: https://github.com/modelcontextprotocol/python-sdk/blob/77001c96f9507be0f4d009b83210a384a5e08bda/docs/servers/structured-output.md
[C11-snapshot]: https://github.com/modelcontextprotocol/python-sdk/commit/77001c96f9507be0f4d009b83210a384a5e08bda
[C12-event]: https://github.com/huggingface/accelerate/commit/46b38290ecd5020ce269b3afadeb9f518a6b6de6
[C12-code1]: https://github.com/huggingface/accelerate/blob/bd0703e3390ebb2b4eb1db5a0f1283f8edbc6091/src/accelerate/accelerator.py#L3500
[C12-code2]: https://github.com/huggingface/accelerate/blob/bd0703e3390ebb2b4eb1db5a0f1283f8edbc6091/tests/test_accelerator.py
[C12-snapshot]: https://github.com/huggingface/accelerate/commit/bd0703e3390ebb2b4eb1db5a0f1283f8edbc6091
[C13-event]: https://github.com/mesonbuild/meson/commit/fd664ae69810efbb4f36e19f148dd154f04511a6
[C13-code1]: https://github.com/mesonbuild/meson/blob/fd664ae69810efbb4f36e19f148dd154f04511a6/mesonbuild/cmake/executor.py#L132
[C13-code2]: https://github.com/mesonbuild/meson/blob/fd664ae69810efbb4f36e19f148dd154f04511a6/mesonbuild/cmake/toolchain.py
[C13-code3]: https://github.com/mesonbuild/meson/blob/fd664ae69810efbb4f36e19f148dd154f04511a6/run_tests.py
[C13-code4]: https://github.com/mesonbuild/meson/blob/fd664ae69810efbb4f36e19f148dd154f04511a6/unittests/failuretests.py
[C13-snapshot]: https://github.com/mesonbuild/meson/commit/fd664ae69810efbb4f36e19f148dd154f04511a6
[C14-event]: https://github.com/PyO3/maturin/commit/3eb4addfb0f9c03c06969faf04459b8449f07bbc
[C14-code1]: https://github.com/PyO3/maturin/blob/c909db16c9f0838d42d79e0058b82379d47f2986/src/pgo.rs#L213
[C14-code2]: https://github.com/PyO3/maturin/blob/c909db16c9f0838d42d79e0058b82379d47f2986/guide/src/config.md
[C14-code3]: https://github.com/PyO3/maturin/blob/c909db16c9f0838d42d79e0058b82379d47f2986/src/pyproject_toml.rs
[C14-code4]: https://github.com/PyO3/maturin/blob/c909db16c9f0838d42d79e0058b82379d47f2986/test-crates/pyo3-mixed/pgo_check.py
[C14-snapshot]: https://github.com/PyO3/maturin/commit/c909db16c9f0838d42d79e0058b82379d47f2986
[C15-event]: https://github.com/dask/distributed/commit/73db47bbafaf7e557b6db46807947c9eaa6252e3
[C15-code1]: https://github.com/dask/distributed/blob/73db47bbafaf7e557b6db46807947c9eaa6252e3/distributed/client.py#L1608
[C15-code2]: https://github.com/dask/distributed/blob/73db47bbafaf7e557b6db46807947c9eaa6252e3/distributed/scheduler.py
[C15-snapshot]: https://github.com/dask/distributed/commit/73db47bbafaf7e557b6db46807947c9eaa6252e3
[C16-event]: https://github.com/pydata/xarray/commit/f0263c56203335161d35ecad84094c008870a8cf
[C16-code1]: https://github.com/pydata/xarray/blob/adcd4e9821d64cdfea9a43f263d1f273075cad33/xarray/computation/rolling.py#L763
[C16-code2]: https://github.com/pydata/xarray/blob/adcd4e9821d64cdfea9a43f263d1f273075cad33/xarray/tests/test_rolling.py
[C16-code3]: https://github.com/pydata/xarray/blob/adcd4e9821d64cdfea9a43f263d1f273075cad33/xarray/core/variable.py
[C16-snapshot]: https://github.com/pydata/xarray/commit/adcd4e9821d64cdfea9a43f263d1f273075cad33
[C17-event]: https://github.com/safetensors/safetensors/commit/d461032e28c871acc685ae44cb6466d70ee2130e
[C17-code1]: https://github.com/safetensors/safetensors/blob/11319d360db5170565db914601fbf375762bf8eb/bindings/python/src/lib.rs#L1093
[C17-code2]: https://github.com/safetensors/safetensors/blob/11319d360db5170565db914601fbf375762bf8eb/bindings/python/src/engine/unix.rs
[C17-code3]: https://github.com/safetensors/safetensors/blob/11319d360db5170565db914601fbf375762bf8eb/bindings/python/tests/test_pread_backend.py
[C17-snapshot]: https://github.com/safetensors/safetensors/commit/11319d360db5170565db914601fbf375762bf8eb
[C18-event]: https://github.com/gfx-rs/wgpu/commit/3d2deb9d95543111afe440ce7496358420e57f14
[C19-event]: https://github.com/astral-sh/uv/commit/c99faeeeeb8318d874007b4c48635d009838c1a0
[C20-event]: https://github.com/h5py/h5py/commit/b45182c1a6781d6d13b9c8892143e6b71e4864ec
[C21-event]: https://github.com/numba/llvmlite/commit/9fdafe8813c3400bdd97e77b0388593d57504334
[C22-event]: https://github.com/tokio-rs/tokio/commit/f5c5b57ddec35f53b5429779a82c32413e8d83a5
[C23-event]: https://github.com/jd/tenacity/commit/b6201eceedfc719e996dcbc3f6c17f21011fb236
[C24-event]: https://github.com/zarr-developers/numcodecs/commit/eff52c806d11f1ad3a84c51c187b23a9dc69ba42
[C25-event]: https://github.com/networkx/networkx/commit/2e0ae8ad957821e4ad545b50bc246aa89b7f5c0e
[C26-event]: https://github.com/pypa/build/commit/62bb0d61e01343236afdb4f629b068346c1d645c
[C27-event]: https://github.com/pypa/hatch/commit/6744e6038c9f026cde718666f12501545c13556d
[C28-event]: https://github.com/xdslproject/xdsl/commit/44559795fa298859e0f56b775a62a90fa5f590fc
[C29-event]: https://github.com/lark-parser/lark/commit/f17d08d06e16e91745da3df15bee6c62b021ce2b
[C30-event]: https://github.com/mesonbuild/meson/commit/28bfd5378353bcd42a17b51261e562968d999161
[C31-code1]: https://github.com/PyO3/pyo3/blob/be9e428ab7573552c65aa9e7a7a0c6d14b06fd5d/src/sync/once_lock.rs#L74
[C31-code2]: https://github.com/PyO3/pyo3/blob/be9e428ab7573552c65aa9e7a7a0c6d14b06fd5d/guide/src/free-threading.md
[C31-code3]: https://github.com/PyO3/pyo3/blob/be9e428ab7573552c65aa9e7a7a0c6d14b06fd5d/guide/src/migration.md
[C31-snapshot]: https://github.com/PyO3/pyo3/commit/be9e428ab7573552c65aa9e7a7a0c6d14b06fd5d
[C32-event]: https://github.com/huggingface/accelerate/commit/39971414c501aecdce18900094fa4b53456f5c97
[C33-event]: https://github.com/gfx-rs/wgpu/commit/324077b87f3e1ff4ecd148a88937482df8cac3f2
[C34-event]: https://github.com/dask/distributed/commit/0f72f8f2a14c6c53472ce276ca2700c2ffddceef

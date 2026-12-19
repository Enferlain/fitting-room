# C02 feasibility

**Canonical setup.** Linux x86-64, CPython 3.12, and `DEV=CPU:X86`. The stock cache tests passed on this renderer. Pin Clang only if also executing a compiler-layer comparison. Fix a cache directory and pool configuration for the independent runs.

**Baseline slice.** `DEV=CPU:X86 pytest -q test/null/test_schedule_cache.py`. 3 passed. Default Clang-based execution initially failed because Clang was absent.

**Audit observation.** On CPU:X86 with PARALLEL=2 and SCACHE=1, two realized inputs generated two uncached program builds in two child PIDs, then two CPU kernel dispatches in the parent. The warm run logged a schedule hit with the same key, entered the ordinary compile wrapper without starting compilation, and dispatched both kernels over different buffers. JIT capture entered the JIT compilation wrapper twice, found existing programs, and dispatched both kernels. Steady replay dispatched two kernels without a schedule-log line, compile-wrapper call or worker execution. Counts are fixture-specific. Two PIDs establish process execution, not simultaneous execution. A rerun with PARALLEL=0 compiled both cold tasks in the parent. The beam case remains source-derived. X86 program caching and the Clang persistent compiler cache are separate topics.

[Probe log](../../evidence/c02.log). See [probe commands](../../evidence/README.md).

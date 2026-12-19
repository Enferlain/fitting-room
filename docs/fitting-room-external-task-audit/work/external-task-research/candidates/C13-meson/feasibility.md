# C13 feasibility

**Canonical setup.** Linux CPython 3.12, CMake, C compiler and Ninja. Use only local CMake projects or a hermetic fake for the cache-key case, with a real small invocation to prove the side effect.

**Baseline slice.** `python run_unittests.py FailureTests.test_dependency_invalid_method` with CMake, Ninja and GCC on the path. 1 passed

**Audit observation.** A real CMake script read a controlled environment variable and wrote a stamp. Same executable/path/args with environments A and B cached distinct results. Deleting the stamp and repeating a cached B call returned old stdout and left the stamp absent; explicitly bypassing the result cache recreated the file. A different -D argument at the same path and same environment returned the new argument, so the second result is independently keyed by arguments. Instrumented configure exception emptied the real class caches in finally (3 to 0). The toolchain edit is a counterfactual whose hazard is demonstrated at the executor boundary. Replace the path-spelling report with the distinct-literal-argument report; no path aliases or filesystem identity are part of the finding. The cleanup finding specifies an exception from mesonmain.run after entering the existing try block.

[Probe log](../../evidence/c13.log). See [probe commands](../../evidence/README.md).

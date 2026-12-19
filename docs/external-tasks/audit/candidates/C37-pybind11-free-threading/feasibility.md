# C37 feasibility

**Canonical setup.** Linux GCC 14.2, pybind11 headers from pin, CPython 3.14.10t and a GIL interpreter. Stage matching headers and test interpreter API. No GPU.

**Evidence.** Built upstream mod_per_interpreter_gil.cpp directly against 3.14.10t. Import kept GIL disabled and the second interpreter saw a distinct pybind11 internals address. This verifies toolchain/module tags and internals separation, not application cache behavior.

[Probe log](../../evidence/c37.log). See [probe commands](../../evidence/README.md).

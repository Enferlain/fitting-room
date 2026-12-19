# C21 · llvmlite

## Baseline research

**Source and date.** llvmlite [native disposal](https://github.com/numba/llvmlite/commit/9fdafe8813c3400bdd97e77b0388593d57504334) · Nov 13.

**Area.** FFI lifecycle. **Size.** Large. **Grading.** `new_test`.

**Baseline setup.** Exact LLVM major, C++, Python.

Native pass-manager disposal interacts with generic Python object teardown. Useful lifecycle pattern, but the matching LLVM build and small public fix reduce first-suite value.

Research lead retained from the baseline bank. A concrete task and variant have yet to be specified.

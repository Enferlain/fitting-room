# C24 · numcodecs

## Baseline research

**Source and date.** Numcodecs [#858](https://github.com/zarr-developers/numcodecs/commit/eff52c806d11f1ad3a84c51c187b23a9dc69ba42) · Sep 16.

**Area.** Free-threaded native. **Size.** Large. **Grading.** `new_test`.

**Baseline setup.** C/Cython, CPython 3.14 and 3.14t.

GIL declaration and child-process lock reinitialization changed together. A distinct codec lifecycle review could uncover assumptions that import-only tests miss.

Research lead retained from the baseline bank. A concrete task and variant have yet to be specified.

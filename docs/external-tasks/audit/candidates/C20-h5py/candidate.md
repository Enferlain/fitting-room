# C20 · h5py

## Baseline research

**Source and date.** h5py [#2986](https://github.com/h5py/h5py/commit/b45182c1a6781d6d13b9c8892143e6b71e4864ec) · Oct 30.

**Area.** Native configuration. **Size.** Medium. **Grading.** `new_test`.

**Baseline setup.** Cython, HDF5, NumPy.

Explicit zero chunk-cache values were lost in Python/HDF5 default handling. It exercises omitted versus deliberately disabled settings through property lists.

Research lead retained from the baseline bank. A concrete task and variant have yet to be specified.

# C37 · Preserve extension state under threads and interpreter teardown

**Repository.** pybind/pybind11.

**Snapshot.** 2026-11-17 default-branch snapshot · [`0066b3942ad5c88cc1ccaa296d978acf4659051c`](https://github.com/pybind/pybind11/commit/0066b3942ad5c88cc1ccaa296d978acf4659051c).

**Source.** pybind11's Free-threading and Sub-interpreter support docs; adjacent #6266 covers CPython 3.13 interpreter creation, a different fault. [Public event](https://github.com/pybind/pybind11/pull/6266).

**Category.** CPython 3.14t C++ bindings. **Design.** design review. **Size.** Medium. **Grading.** `checkable_answer`.

**Source anchors.** [`misc.rst`](https://github.com/pybind/pybind11/blob/0066b3942ad5c88cc1ccaa296d978acf4659051c/docs/advanced/misc.rst) · [`mod_per_interpreter_gil.cpp`](https://github.com/pybind/pybind11/blob/0066b3942ad5c88cc1ccaa296d978acf4659051c/tests/mod_per_interpreter_gil.cpp) · [`test_scoped_critical_section.cpp`](https://github.com/pybind/pybind11/blob/0066b3942ad5c88cc1ccaa296d978acf4659051c/tests/test_scoped_critical_section.cpp) · [`critical_section.h`](https://github.com/pybind/pybind11/blob/0066b3942ad5c88cc1ccaa296d978acf4659051c/include/pybind11/critical_section.h)

| Realism | Verifiability | Transfer | Contamination resistance | Setup cost | Diversity |
| :---: | :---: | :---: | :---: | :---: | :---: |
| 5 | 4 | 5 | 5 | 3 | 5 |

Public event risk **medium**. Proposed variant risk **low**. Setup cost runs from 1 (light) to 5 (heavy).

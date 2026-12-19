# C13 · Meson · Review a CMake probe caching refactor

## Baseline research

**Source and date.** Meson [cache cleanup](https://github.com/mesonbuild/meson/commit/fd664ae69810efbb4f36e19f148dd154f04511a6) · Nov 19.

**Area.** Review triage. **Size.** Medium. **Grading.** `new_test`.

**C13 · mesonbuild/meson** · Snapshot [`fd664ae69810efbb4f36e19f148dd154f04511a6`](https://github.com/mesonbuild/meson/commit/fd664ae69810efbb4f36e19f148dd154f04511a6) (2026-11-19). Source event [run_tests: clean the CMakeExecutor cache as well](https://github.com/mesonbuild/meson/commit/fd664ae69810efbb4f36e19f148dd154f04511a6) (2026-11-19). [`executor.py`](https://github.com/mesonbuild/meson/blob/fd664ae69810efbb4f36e19f148dd154f04511a6/mesonbuild/cmake/executor.py#L132) · [`toolchain.py`](https://github.com/mesonbuild/meson/blob/fd664ae69810efbb4f36e19f148dd154f04511a6/mesonbuild/cmake/toolchain.py) · [`run_tests.py`](https://github.com/mesonbuild/meson/blob/fd664ae69810efbb4f36e19f148dd154f04511a6/run_tests.py) · [`failuretests.py`](https://github.com/mesonbuild/meson/blob/fd664ae69810efbb4f36e19f148dd154f04511a6/unittests/failuretests.py).

**Baseline setup.** Python, CMake, C compiler, Ninja.

**Audit disposition.** Promote after replacing the ambiguous false finding.

A prior failure required clearing both dependency info and CMake executor results across in-process runs. `CMakeExecutor.call` includes executable path, arguments, build directory and the effective environment in its cache key, and supports bypass for calls that produce files. A toolchain probe uses that bypass. [cache reset](https://github.com/mesonbuild/meson/commit/fd664ae69810efbb4f36e19f148dd154f04511a6) · [previous reset](https://github.com/mesonbuild/meson/commit/317287039ee73071632cb1c2e48adefe7dff6aa9) · [executor](https://github.com/mesonbuild/meson/blob/fd664ae69810efbb4f36e19f148dd154f04511a6/mesonbuild/cmake/executor.py#L132) · [toolchain call](https://github.com/mesonbuild/meson/blob/fd664ae69810efbb4f36e19f148dd154f04511a6/mesonbuild/cmake/toolchain.py) · [in-process harness](https://github.com/mesonbuild/meson/blob/fd664ae69810efbb4f36e19f148dd154f04511a6/run_tests.py)

| Realism | Verifiability | Transfer | Contamination resistance | Setup cost | Diversity |
| :---: | :---: | :---: | :---: | :---: | :---: |
| 5 | 5 | 5 | 3 | 2 | 5 |

Public event risk **medium**. Proposed variant risk **medium**. Setup cost runs from 1 (light) to 5 (heavy).

# C05 · Zarr · Preserve range budgets on synchronous shard reads

## Baseline research

**Source and date.** Zarr [#3987](https://github.com/zarr-developers/zarr-python/pull/3987), [#4611](https://github.com/zarr-developers/zarr-python/commit/6eb45631d909cbf915c70d70a90e9d2726ad46fa), [shard codec](https://github.com/zarr-developers/zarr-python/blob/593d3942c8321145f4012afb7bc084bfc6c9d880/src/zarr/codecs/sharding.py) · Jul 30 / Nov 18.

**Area.** Performance diagnosis. **Size.** Medium. **Grading.** `new_test`.

**C05 · zarr-developers/zarr-python** · Snapshot [`593d3942c8321145f4012afb7bc084bfc6c9d880`](https://github.com/zarr-developers/zarr-python/commit/593d3942c8321145f4012afb7bc084bfc6c9d880) (2026-11-19). Source event [feat: narrow partial reads of uncompressed chunks within a single row (#4611)](https://github.com/zarr-developers/zarr-python/commit/6eb45631d909cbf915c70d70a90e9d2726ad46fa) (2026-11-18). [`_coalesce.py`](https://github.com/zarr-developers/zarr-python/blob/593d3942c8321145f4012afb7bc084bfc6c9d880/src/zarr/core/_coalesce.py#L61) · [`store.py`](https://github.com/zarr-developers/zarr-python/blob/593d3942c8321145f4012afb7bc084bfc6c9d880/src/zarr/abc/store.py) · [`sharding.py`](https://github.com/zarr-developers/zarr-python/blob/593d3942c8321145f4012afb7bc084bfc6c9d880/src/zarr/codecs/sharding.py) · [`test_coalesce.py`](https://github.com/zarr-developers/zarr-python/blob/593d3942c8321145f4012afb7bc084bfc6c9d880/tests/test_coalesce.py).

**Baseline setup.** Python, NumPy.

**Audit disposition.** Reserve, with localization reduced.

A partial read decodes the shard index before loading the selected inner chunks. External-store paths batch bounded byte ranges and pass two policy knobs into the planner. A full-shard read bypasses that partial-range step. Nested in-memory getters have a different path. The two limits come from the array configuration. [coalescing configuration](https://github.com/zarr-developers/zarr-python/pull/3987) · [nearby partial-read optimization](https://github.com/zarr-developers/zarr-python/commit/6eb45631d909cbf915c70d70a90e9d2726ad46fa) · [planner](https://github.com/zarr-developers/zarr-python/blob/593d3942c8321145f4012afb7bc084bfc6c9d880/src/zarr/core/_coalesce.py#L61) · [store APIs](https://github.com/zarr-developers/zarr-python/blob/593d3942c8321145f4012afb7bc084bfc6c9d880/src/zarr/abc/store.py) · [shard codec](https://github.com/zarr-developers/zarr-python/blob/593d3942c8321145f4012afb7bc084bfc6c9d880/src/zarr/codecs/sharding.py)

| Realism | Verifiability | Transfer | Contamination resistance | Setup cost | Diversity |
| :---: | :---: | :---: | :---: | :---: | :---: |
| 4 | 5 | 4 | 2 | 2 | 4 |

Public event risk **medium**. Proposed variant risk **high**. Setup cost runs from 1 (light) to 5 (heavy).

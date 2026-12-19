# C15 · Dask Distributed · Specify freshness and coverage of scheduler identity

## Baseline research

**Source and date.** Dask Distributed [#9375](https://github.com/dask/distributed/commit/73db47bbafaf7e557b6db46807947c9eaa6252e3) · Nov 20.

**Area.** Runtime design. **Size.** Large. **Grading.** `checkable_answer`.

**C15 · dask/distributed** · Snapshot [`73db47bbafaf7e557b6db46807947c9eaa6252e3`](https://github.com/dask/distributed/commit/73db47bbafaf7e557b6db46807947c9eaa6252e3) (2026-11-20). Source event [Fix race condition in Client.scheduler_info (#9375)](https://github.com/dask/distributed/commit/73db47bbafaf7e557b6db46807947c9eaa6252e3) (2026-11-20). [`client.py`](https://github.com/dask/distributed/blob/73db47bbafaf7e557b6db46807947c9eaa6252e3/distributed/client.py#L1608) · [`scheduler.py`](https://github.com/dask/distributed/blob/73db47bbafaf7e557b6db46807947c9eaa6252e3/distributed/scheduler.py).

**Baseline setup.** Python, Dask/Tornado.

**Audit disposition.** Reserve freshness design.

Explicit sync queries return the refresh result from their call, while `scheduler_info` on an async client returns a cache. The periodic default asks for zero worker entries. `_wait_for_workers` can also publish identity values with full worker coverage. This means the actual cached worker list can depend on recent operations. [sync race fix](https://github.com/dask/distributed/commit/73db47bbafaf7e557b6db46807947c9eaa6252e3) · [client refresh, wait and getter](https://github.com/dask/distributed/blob/73db47bbafaf7e557b6db46807947c9eaa6252e3/distributed/client.py#L1608) · [server identity](https://github.com/dask/distributed/blob/73db47bbafaf7e557b6db46807947c9eaa6252e3/distributed/scheduler.py)

| Realism | Verifiability | Transfer | Contamination resistance | Setup cost | Diversity |
| :---: | :---: | :---: | :---: | :---: | :---: |
| 4 | 4 | 4 | 5 | 2 | 3 |

Public event risk **medium**. Proposed variant risk **low**. Setup cost runs from 1 (light) to 5 (heavy).

# C03 · AnyIO · Cancelled receivers must not hide a live waiter

## Baseline research

**Source and date.** AnyIO [#1443](https://github.com/agronholm/anyio/commit/576892e9f1ffd5417dec3bebfe9d8c3cbf5d47dc) · Oct 31.

**Area.** Async correctness. **Size.** Medium. **Grading.** `new_test`.

**C03 · agronholm/anyio** · Snapshot [`37ba52b9137d72764d3bcbd31842b58a1e1ea992`](https://github.com/agronholm/anyio/commit/37ba52b9137d72764d3bcbd31842b58a1e1ea992) (2026-11-20). Source event [Fixed certain pending tasks not woken up by the closing of memory object streams (#1443)](https://github.com/agronholm/anyio/commit/576892e9f1ffd5417dec3bebfe9d8c3cbf5d47dc) (2026-10-31). [`memory.py`](https://github.com/agronholm/anyio/blob/37ba52b9137d72764d3bcbd31842b58a1e1ea992/src/anyio/streams/memory.py#L160) · [`test_memory.py`](https://github.com/agronholm/anyio/blob/37ba52b9137d72764d3bcbd31842b58a1e1ea992/tests/streams/test_memory.py) · [`streams.rst`](https://github.com/agronholm/anyio/blob/37ba52b9137d72764d3bcbd31842b58a1e1ea992/docs/streams.rst).

**Baseline setup.** Python, asyncio/Trio.

**Audit disposition.** Reserve as a restore-control calibration.

Stream ends share ordered waiting queues and a buffer; a clone owns its close state and waiters. The synchronous fast path walks waiting receivers past tasks with pending cancellation, and falls back to buffering or `WouldBlock` only when appropriate. The public close fix wakes and withdraws per-end waiters. Existing tests include a cancelled receiver with no live queued successor. [close fix](https://github.com/agronholm/anyio/commit/576892e9f1ffd5417dec3bebfe9d8c3cbf5d47dc) · [implementation](https://github.com/agronholm/anyio/blob/37ba52b9137d72764d3bcbd31842b58a1e1ea992/src/anyio/streams/memory.py#L160) · [existing cancellation tests](https://github.com/agronholm/anyio/blob/37ba52b9137d72764d3bcbd31842b58a1e1ea992/tests/streams/test_memory.py) · [stream contract](https://github.com/agronholm/anyio/blob/37ba52b9137d72764d3bcbd31842b58a1e1ea992/docs/streams.rst)

| Realism | Verifiability | Transfer | Contamination resistance | Setup cost | Diversity |
| :---: | :---: | :---: | :---: | :---: | :---: |
| 5 | 5 | 4 | 2 | 1 | 4 |

Public event risk **medium**. Proposed variant risk **high**. Setup cost runs from 1 (light) to 5 (heavy).

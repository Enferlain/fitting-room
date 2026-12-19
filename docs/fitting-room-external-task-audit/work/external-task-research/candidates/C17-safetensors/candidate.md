# C17 · Safetensors · Trace a prefetch close across Python and Rust

## Baseline research

**Source and date.** Safetensors [#938](https://github.com/safetensors/safetensors/commit/d461032e28c871acc685ae44cb6466d70ee2130e), [#937](https://github.com/safetensors/safetensors/pull/937) · Nov 20.

**Area.** Native/ML investigation. **Size.** Large. **Grading.** `checkable_answer`.

**C17 · safetensors/safetensors** · Snapshot [`11319d360db5170565db914601fbf375762bf8eb`](https://github.com/safetensors/safetensors/commit/11319d360db5170565db914601fbf375762bf8eb) (2026-11-20). Source event [fix(prefetch): close a loader while another thread takes from it (#938)](https://github.com/safetensors/safetensors/commit/d461032e28c871acc685ae44cb6466d70ee2130e) (2026-11-20). [`lib.rs`](https://github.com/safetensors/safetensors/blob/11319d360db5170565db914601fbf375762bf8eb/bindings/python/src/lib.rs#L1093) · [`unix.rs`](https://github.com/safetensors/safetensors/blob/11319d360db5170565db914601fbf375762bf8eb/bindings/python/src/engine/unix.rs) · [`test_pread_backend.py`](https://github.com/safetensors/safetensors/blob/11319d360db5170565db914601fbf375762bf8eb/bindings/python/tests/test_pread_backend.py).

**Baseline setup.** Rust/Python source, CUDA for runtime.

**Audit disposition.** Reserve until GPU validation.

The public fix changed close and context exit to shared borrows on a frozen loader. `take` detaches while waiting. The background layer signals stop and waits for allocator and worker shutdown, and close releases unclaimed owners. The native take path returns a worker failure when closure coincides with a recorded error. Stream handout is a separate operation. [borrow fix](https://github.com/safetensors/safetensors/commit/d461032e28c871acc685ae44cb6466d70ee2130e) · [Python boundary](https://github.com/safetensors/safetensors/blob/11319d360db5170565db914601fbf375762bf8eb/bindings/python/src/lib.rs#L1093) · [native worker and sink](https://github.com/safetensors/safetensors/blob/11319d360db5170565db914601fbf375762bf8eb/bindings/python/src/engine/unix.rs) · [upstream tests](https://github.com/safetensors/safetensors/blob/11319d360db5170565db914601fbf375762bf8eb/bindings/python/tests/test_pread_backend.py) · [side-stream contract](https://github.com/safetensors/safetensors/pull/939)

| Realism | Verifiability | Transfer | Contamination resistance | Setup cost | Diversity |
| :---: | :---: | :---: | :---: | :---: | :---: |
| 5 | 3 | 5 | 4 | 5 | 4 |

Public event risk **high**. Proposed variant risk **medium**. Setup cost runs from 1 (light) to 5 (heavy).

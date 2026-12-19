# C02 · tinygrad · Explain a cold and warm CPU compile trace

## Baseline research

**Source and date.** tinygrad [compile pipeline](https://github.com/tinygrad/tinygrad/blob/1f8b729503a459ce5798045f5e323b81ff068068/tinygrad/engine/realize.py#L211), [buffer canonicalization](https://github.com/tinygrad/tinygrad/commit/3406fccf34814ed94cf1de78f341235a94316bbc) · Nov 20.

**Area.** Compiler investigation. **Size.** Large. **Grading.** `checkable_answer`.

**C02 · tinygrad/tinygrad** · Snapshot [`1f8b729503a459ce5798045f5e323b81ff068068`](https://github.com/tinygrad/tinygrad/commit/1f8b729503a459ce5798045f5e323b81ff068068) (2026-11-20). Source event [canonicalize ast buffers before instruction selection [pr] (#19463)][C02-event] (2026-11-20). [`realize.py`](https://github.com/tinygrad/tinygrad/blob/1f8b729503a459ce5798045f5e323b81ff068068/tinygrad/engine/realize.py#L211) · [`__init__.py`](https://github.com/tinygrad/tinygrad/blob/1f8b729503a459ce5798045f5e323b81ff068068/tinygrad/codegen/__init__.py) · [`worker.py`](https://github.com/tinygrad/tinygrad/blob/1f8b729503a459ce5798045f5e323b81ff068068/tinygrad/engine/worker.py) · [`test_schedule_cache.py`](https://github.com/tinygrad/tinygrad/blob/1f8b729503a459ce5798045f5e323b81ff068068/test/null/test_schedule_cache.py).

**Baseline setup.** Python, Clang or source-only.

**Audit disposition.** Promote as an empirically anchored investigation.

`Tensor.realize` exports and binds runtime values around `create_linear`. The structural scheduling cache is keyed on the exported function; `SCACHE >= 2` adds disk entries. `lower_and_compile` deduplicates uncached compile keys and selects the pool or serial path, then replaces bodies with compiled programs. `run_linear` iterates the resulting calls. Public code has changed rapidly around CPU buffer canonicalization. [compile and dispatch](https://github.com/tinygrad/tinygrad/blob/1f8b729503a459ce5798045f5e323b81ff068068/tinygrad/engine/realize.py#L211) · [scheduler/cache](https://github.com/tinygrad/tinygrad/blob/1f8b729503a459ce5798045f5e323b81ff068068/tinygrad/codegen/__init__.py) · [worker creation](https://github.com/tinygrad/tinygrad/blob/1f8b729503a459ce5798045f5e323b81ff068068/tinygrad/engine/worker.py) · [cache tests](https://github.com/tinygrad/tinygrad/blob/1f8b729503a459ce5798045f5e323b81ff068068/test/null/test_schedule_cache.py) · [JIT](https://github.com/tinygrad/tinygrad/blob/1f8b729503a459ce5798045f5e323b81ff068068/tinygrad/engine/jit.py) · [compiler choices](https://github.com/tinygrad/tinygrad/blob/1f8b729503a459ce5798045f5e323b81ff068068/tinygrad/runtime/support/compiler_cpu.py) · [nearby change](https://github.com/tinygrad/tinygrad/commit/3406fccf34814ed94cf1de78f341235a94316bbc)

| Realism | Verifiability | Transfer | Contamination resistance | Setup cost | Diversity |
| :---: | :---: | :---: | :---: | :---: | :---: |
| 5 | 5 | 5 | 5 | 2 | 5 |

Public event risk **medium**. Proposed variant risk **low**. Setup cost runs from 1 (light) to 5 (heavy).

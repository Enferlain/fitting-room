# C34 · dask-nanny

## Baseline research

**Source and date.** Dask Distributed [#9327](https://github.com/dask/distributed/commit/0f72f8f2a14c6c53472ce276ca2700c2ffddceef) · Jul 9.

**Area.** Process lifecycle. **Size.** Medium. **Grading.** `new_test`.

**Baseline setup.** Python, local subprocesses.

Worker startup exceptions could be lost when process exit was observed first. A sibling supervised startup flow could test parent/child outcome arbitration.

Research lead retained from the baseline bank. A concrete task and variant have yet to be specified.

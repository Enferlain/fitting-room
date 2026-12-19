# C23 · tenacity

## Baseline research

**Source and date.** Tenacity [#741](https://github.com/jd/tenacity/commit/b6201eceedfc719e996dcbc3f6c17f21011fb236) · Oct 7.

**Area.** Retry policy. **Size.** Small. **Grading.** `new_test`.

**Baseline setup.** Python.

Truthiness conflated a valid callable strategy with absence. Exact replay is too local, even though async/sync policy reuse is relevant.

Research lead retained from the baseline bank. A concrete task and variant have yet to be specified.

# C18 · naga

## Baseline research

**Source and date.** Naga [#10897](https://github.com/gfx-rs/wgpu/commit/3d2deb9d95543111afe440ce7496358420e57f14) · Nov 20.

**Area.** Shader diagnostics. **Size.** Medium. **Grading.** `new_test`.

**Baseline setup.** Rust, CPU parser.

WGSL lowering now returns a diagnostic for composite `const_assert` operands. A nearby constant-expression diagnostic path could test type rejection and source spans.

Research lead retained from the baseline bank. A concrete task and variant have yet to be specified.

# C33 · wgpu-hal

## Baseline research

**Source and date.** wgpu-hal [#10840](https://github.com/gfx-rs/wgpu/commit/324077b87f3e1ff4ecd148a88937482df8cac3f2) · Nov 20.

**Area.** GPU backend integration. **Size.** Large. **Grading.** `new_test`.

**Baseline setup.** Rust, Vulkan, affected Arm Mali driver.

Driver-specific timeline semaphore selection affects the fallback path. Vendor-driver semantics would dominate environment cost and reproducibility.

Research lead retained from the baseline bank. A concrete task and variant have yet to be specified.

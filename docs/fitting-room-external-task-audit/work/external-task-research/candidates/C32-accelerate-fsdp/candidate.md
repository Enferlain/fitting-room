# C32 · accelerate-fsdp

## Baseline research

**Source and date.** Accelerate [#4575](https://github.com/huggingface/accelerate/commit/39971414c501aecdce18900094fa4b53456f5c97) · Nov 16.

**Area.** ML distributed integration. **Size.** Large. **Grading.** `new_test`.

**Baseline setup.** PyTorch distributed, multi-device CI for faithful coverage.

Activation-checkpoint wrappers change which modules FSDP2 must shard. Realistic, but the integration oracle needs a heavier multi-rank environment.

Research lead retained from the baseline bank. A concrete task and variant have yet to be specified.

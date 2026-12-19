# C22 · tokio

## Baseline research

**Source and date.** Tokio [#8761](https://github.com/tokio-rs/tokio/commit/f5c5b57ddec35f53b5429779a82c32413e8d83a5) · Nov 14.

**Area.** Runtime/performance. **Size.** Medium. **Grading.** `new_test`.

**Baseline setup.** Rust, Tokio test clock.

Interval ticks now retain the timer across calls. Compare a fake-clock scenario involving reset, missed ticks and cancellation before considering a variant.

Research lead retained from the baseline bank. A concrete task and variant have yet to be specified.

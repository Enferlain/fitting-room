# C42 feasibility

**Canonical setup.** Rust 1.100 Linux CPU. Core check builds independently. Existing test harness has a native llvm-sys dependency; pin matching LLVM 23.1 for llvm-sys 231.0.2 or validate a standalone core-only fixture.

**Evidence.** Source confirms all enclosing-region checks and branch receiver/carried-operand interfaces. Stock cargo test reached llvm-sys and failed with no matching LLVM toolchain. Core cargo check -p pliron --lib succeeded without LLVM. Do not promote as verified until a nested-IR fixture runs.

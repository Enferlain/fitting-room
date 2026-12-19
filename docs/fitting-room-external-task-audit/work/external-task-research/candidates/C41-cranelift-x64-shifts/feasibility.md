# C41 feasibility

**Canonical setup.** Linux x86-64, Wasmtime pinned Rust and Cranelift filetest driver, with C/LLVM optional only for additional disassembly. No GPU.

**Evidence.** Source and existing filetests inspected at pin. Sparse checkout used for audit; the full workspace runner has not been built. Gate on dispatch/execution of both immediate and register filetests.

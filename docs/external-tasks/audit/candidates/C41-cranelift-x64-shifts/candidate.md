# C41 · Review x64 shift-count lowering for narrow CLIF integers

**Repository.** bytecodealliance/wasmtime.

**Snapshot.** 2026-11-20 default-branch snapshot · [`863288ea74390c452b5cd5ba683463928a5f17d7`](https://github.com/bytecodealliance/wasmtime/commit/863288ea74390c452b5cd5ba683463928a5f17d7).

**Source.** Current x64 ISLE rule, operand helper and runnable shift filetests; no historical fix replay.

**Category.** Rust compiler/code generation. **Design.** design review. **Size.** Medium. **Grading.** `checkable_answer`.

**Source anchors.** [`lower.isle`](https://github.com/bytecodealliance/wasmtime/blob/863288ea74390c452b5cd5ba683463928a5f17d7/cranelift/codegen/src/isa/x64/lower.isle) · [`inst.isle`](https://github.com/bytecodealliance/wasmtime/blob/863288ea74390c452b5cd5ba683463928a5f17d7/cranelift/codegen/src/isa/x64/inst.isle) · [`shifts.clif`](https://github.com/bytecodealliance/wasmtime/blob/863288ea74390c452b5cd5ba683463928a5f17d7/cranelift/filetests/filetests/runtests/shifts.clif) · [`README.md`](https://github.com/bytecodealliance/wasmtime/blob/863288ea74390c452b5cd5ba683463928a5f17d7/cranelift/filetests/README.md)

| Realism | Verifiability | Transfer | Contamination resistance | Setup cost | Diversity |
| :---: | :---: | :---: | :---: | :---: | :---: |
| 5 | 4 | 5 | 5 | 3 | 5 |

Public event risk **low**. Proposed variant risk **low**. Setup cost runs from 1 (light) to 5 (heavy).

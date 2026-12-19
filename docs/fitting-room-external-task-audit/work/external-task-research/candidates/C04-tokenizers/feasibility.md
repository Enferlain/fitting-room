# C04 feasibility

**Canonical setup.** Linux CPython 3.12, Rust 1.100.0, Maturin 1.16.0, locked Cargo dependencies, NumPy 2.5.5, and Torch 2.15.0+cpu for verification. The private case needs only a local vocabulary defined by the test. Keep the existing upstream fixture files staged if including upstream tests in the canonical slice.

**Baseline slice.** `maturin develop --locked`; selected tests in `test_encoding.py`, `test_encode.py` and `test_padding.py`, with upstream BERT/GPT-2 fixtures, NumPy and CPU Torch. Native editable wheel built; 15 passed. An offline WordLevel probe confirmed batch ordering, padding behavior, both scalar capsule ABIs and buffer independence after producer deletion. The proposed batch exporter has yet to be implemented.

**Audit observation.** Repeated the corrected WordLevel probe. Inherited left padding with a nonzero pad type ID yielded matching 2×6 rows and sensible masks. Explicit None yielded 3/6 lengths; fixed padding target four yielded 4/6. Empty batch yielded no rows and two inputs that encode to empty yielded two rows. Individual ID/type/mask exporters worked with legacy and v1.0 capsules, and mutation after producer deletion did not affect a separate NumPy import. All matrix behavior is a new contract. Headline requirement is explicit rank/shape rules, checked size and value alignment, row-major packing and per-import ownership. One public dependency wheel or effective Rust editable artifact must never give the model a separate candidate implementation.

[Probe log](../../evidence/c04.log). See [probe commands](../../evidence/README.md).

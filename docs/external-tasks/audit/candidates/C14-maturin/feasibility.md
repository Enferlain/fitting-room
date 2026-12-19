# C14 feasibility

**Canonical setup.** CPython 3.12 and the repository checkout for source-based grading. Pin uv and modern pip only if probing command-line examples. Full PGO adds a matched LLVM profile-data tool, Cargo and a second build. The docs task can grade configuration and command facts without imposing that cost.

**Baseline slice.** `cargo test --locked --no-default-features --lib test_pgo_command`. 2 passed. This covered configuration parsing; full profile generation was outside the baseline slice.

**Audit observation.** Retain the documentation slot in the bank. Existing guide and public change disclose the happy path. The controlled failure diagnostics add some value, but there is lower transfer than C36 or C44 for this round and full PGO setup is a disproportionate execution requirement.

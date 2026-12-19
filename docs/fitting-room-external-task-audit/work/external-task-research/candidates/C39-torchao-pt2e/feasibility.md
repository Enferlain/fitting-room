# C39 feasibility

**Canonical setup.** Linux CPython, compatible CPU PyTorch and source-matched TorchAO; stage the exact supporting dependencies. Optional backend kernel runtime is excluded from the core grade.

**Evidence.** Imported the pinned TorchAO source against CPU PyTorch 2.15.0 and ran the stock groupwise dynamic linear regression. One pytest case and its three subtests passed. The fresh two-branch task remains authoring work.

[Probe log](../../evidence/c39.log). See [probe commands](../../evidence/README.md).

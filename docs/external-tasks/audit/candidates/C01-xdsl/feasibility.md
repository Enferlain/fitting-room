# C01 feasibility

**Canonical setup.** Linux CPython 3.12, editable xDSL plus its Python test dependencies. The targeted pytest module runs without LLVM or an accelerator.

**Baseline slice.** `pytest -q tests/pattern_rewriter/test_pattern_rewriter.py`. 53 passed

**Audit observation.** The clean walker removed two queued descendant levels under both erase and replace. In parent-first one-pass mode it visited owner then sibling. With recursive mode it revisited surviving operations after the modification, and the replacement was visited only in recursive mode. Grade exclusion of descendants and a valid verified result. Use order assertions only where the walk mode promises them, and never require exactly one visit to each live operation under recursive mode. A multi-block owner is an untested extension.

[Probe log](../../evidence/c01.log). See [probe commands](../../evidence/README.md).

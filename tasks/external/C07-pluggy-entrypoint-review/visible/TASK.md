# Review the staged entry-point bookkeeping refactor

Review the supplied entry-point bookkeeping code in `src/pluggy/_manager.py`. Four reports were filed against it:

1. **R1:** A `PluginManager` subclass whose `register()` registers an entry point under a canonicalized name (and returns that canonical name) cannot reliably enumerate its distribution info via `list_plugin_distinfo()`.
2. **R2:** Unloading an ordinarily named plugin with no hook implementations leaves a stale distribution entry.
3. **R3:** A pre-blocked entry-point name still has its `load()` callback invoked during `load_setuptools_entrypoints()`.
4. **R4:** A `register()` override that declines registration by returning `None` still increments the return count of `load_setuptools_entrypoints()`.

Consider fake `importlib.metadata` distributions and `PluginManager.register()` overrides as supported callers for this review.

Tasks:
1. Classify each report (`R1`–`R4`) as `"confirmed"` or `"dismissed"`, and record the corresponding observable facts in `review.json` following `cases/review-format.json`.
2. Fix every confirmed defect in `src/pluggy/_manager.py` while keeping preserved entry-point eligibility and hook dispatch behavior unchanged.

Grading evaluates code behavior and `review.json` claims separately; both must pass for full reward.

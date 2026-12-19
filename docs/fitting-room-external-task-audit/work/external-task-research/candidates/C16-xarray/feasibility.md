# C16 feasibility

**Canonical setup.** Linux CPython 3.12, NumPy, pandas and Dask. Start with optional rolling accelerators disabled to measure the core semantics, then validate any optional enabled backend that the task claims to cover.

**Baseline slice.** `pytest -q xarray/tests/test_rolling.py -k 'argmin or argmax'`. 52 passed, 104 skipped in this runner

**Audit observation.** An even-window parity restoration is public-source reconstructible and short. Correct baseline semantics define index relative to a clipped window, not absolute position in the array. Use as a lower-difficulty calibration only, with an independent slice oracle and pinned optional accelerator choices.

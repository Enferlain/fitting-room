# C03 feasibility

**Canonical setup.** Linux CPython 3.12 with pytest and Trio. Enable AnyIO's test plugin. Cover both asyncio and Trio; supplementary loop implementations can remain outside the core grading slice.

**Baseline slice.** `pytest -q tests/streams/test_memory.py` with AnyIO and timeout plugins and Trio installed. 100 passed, 33 skipped in this runner

**Audit observation.** On clean source two receivers were cancelled before they resumed and two still-live cloned receivers were waiting. Both asyncio and Trio delivered x to receiver 2 and y to receiver 3 at capacities 0 and 1; buffer stayed empty. Trio at capacity 1 recorded completion order (3, then 2), so grade assignment and absence of unwanted buffering and never require completion log order. An application issue can include cancellation timing but need not mention queue cleanup or the one-head mechanism. Use a timeout as a test bound, not for ordering tasks.

[Probe log](../../evidence/c03.log). See [probe commands](../../evidence/README.md).

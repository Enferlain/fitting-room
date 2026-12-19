# C05 feasibility

**Canonical setup.** Linux CPython 3.12, NumPy, Numcodecs, pytest-asyncio and the checkout installed editable for generated version metadata. A CPU buffer and local or in-memory store suffice. Explicitly select a store and array read path whose sync support is exercised.

**Baseline slice.** `pytest -q tests/test_coalesce.py`; targeted `tests/test_codecs/test_sharding.py -k 'partial_shard_read or multiple_chunks_partial'`. 31 planner/store tests and 24 shard tests passed

**Audit observation.** The pinned synchronous codec passes configured gap and span limits into get_ranges_sync. The stock slice confirmed partial reads and coalescing independently in the first pass. An end-to-end selective store trace that independently varies each knob and verifies that a synchronous-capable store actually reached the sync branch is still a packaging gate. Test return bytes and request ranges independently. Preserve a whole-shard and async control; do not substitute a timing-based oracle.

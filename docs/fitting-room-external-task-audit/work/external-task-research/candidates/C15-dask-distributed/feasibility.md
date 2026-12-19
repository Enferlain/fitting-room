# C15 feasibility

**Canonical setup.** Linux CPython 3.12, pinned Dask and Tornado; in-process cluster or fake scheduler RPC with controlled futures. A design review can be shown against checked-out source and a small trace.

**Baseline slice.** `pytest -q distributed/tests/test_client.py -k 'test_scheduler_info or test_wait_for_workers_updates_info'` with its pytest plugins. 3 passed

**Audit observation.** Prior test slice ran and the architecture prompt has distinct asynchronous API value. It duplicates several state ownership themes from C06, C44 and C45. Promote only with a deterministic multi-writer timeline and explicit API compatibility rubric.

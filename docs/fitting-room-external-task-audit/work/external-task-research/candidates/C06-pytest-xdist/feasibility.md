# C06 feasibility

**Canonical setup.** Linux CPython 3.12, pytest, execnet, filelock, editable xdist with subprocess autoload. Two local workers or a mocked-controller timeline.

**Baseline slice.** `pytest -q testing/acceptance_test.py testing/test_remote.py -k 'worksteal or steal'` with installed plugin visible to subprocesses. 4 passed

**Audit observation.** Used the actual scheduler and WorkerInteractor.steal with a real lockable queue and mock transport. Controller pending A=[0,1,2,3], B=[4] yielded request [2,3]. With only 3 locally queued, the worker returned [], kept 3, and the scheduler could immediately request the same tail again; with [2,3] queued it returned both and B received them. When A completed 0 and died before the reply, item1 was reported as the crash item, B immediately received 2/3, and the outstanding request cleared. The resulting global pending queue was already drained by check_schedule. WorkerInteractor sends runtest_protocol_complete for scheduler ownership, a different event from an ordinary test report. Verify through DSession when authoring the process-level fixture.

[Probe log](../../evidence/c06.log). See [probe commands](../../evidence/README.md).

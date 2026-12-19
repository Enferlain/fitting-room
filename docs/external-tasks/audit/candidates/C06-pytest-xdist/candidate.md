# C06 · pytest-xdist · Trace a steal across worker prefetch and failure

## Baseline research

**Source and date.** pytest-xdist [#862](https://github.com/pytest-dev/pytest-xdist/pull/862), [scheduler](https://github.com/pytest-dev/pytest-xdist/blob/9243bc1c844e27e2e8141f6223b33f12d9d5d39e/src/xdist/scheduler/worksteal.py#L199) · Nov 17 snapshot.

**Area.** Runtime investigation. **Size.** Medium. **Grading.** `checkable_answer`.

**C06 · pytest-dev/pytest-xdist** · Snapshot [`9243bc1c844e27e2e8141f6223b33f12d9d5d39e`](https://github.com/pytest-dev/pytest-xdist/commit/9243bc1c844e27e2e8141f6223b33f12d9d5d39e) (2026-11-17). Source event [Keep loadgroup metadata separate from node IDs](https://github.com/pytest-dev/pytest-xdist/commit/ffa67feff7aafe4d2aefada6f9d356e9ea121278) (2026-09-22). [`worksteal.py`](https://github.com/pytest-dev/pytest-xdist/blob/9243bc1c844e27e2e8141f6223b33f12d9d5d39e/src/xdist/scheduler/worksteal.py#L199) · [`remote.py`](https://github.com/pytest-dev/pytest-xdist/blob/9243bc1c844e27e2e8141f6223b33f12d9d5d39e/src/xdist/remote.py) · [`dsession.py`](https://github.com/pytest-dev/pytest-xdist/blob/9243bc1c844e27e2e8141f6223b33f12d9d5d39e/src/xdist/dsession.py) · [`test_remote.py`](https://github.com/pytest-dev/pytest-xdist/blob/9243bc1c844e27e2e8141f6223b33f12d9d5d39e/testing/test_remote.py).

**Baseline setup.** Python, pytest, execnet.

**Audit disposition.** Promote the controlled three-branch timeline.

The worker advances `nextitem_index` from its queue before invoking the test protocol. It removes a requested set under the queue lock only when every requested item is still there. The controller updates ownership on the `unscheduled` response and clears a dead donor's outstanding request in `remove_node`. [scheduler introduction](https://github.com/pytest-dev/pytest-xdist/pull/862) · [current scheduler](https://github.com/pytest-dev/pytest-xdist/blob/9243bc1c844e27e2e8141f6223b33f12d9d5d39e/src/xdist/scheduler/worksteal.py#L199) · [worker](https://github.com/pytest-dev/pytest-xdist/blob/9243bc1c844e27e2e8141f6223b33f12d9d5d39e/src/xdist/remote.py) · [controller events](https://github.com/pytest-dev/pytest-xdist/blob/9243bc1c844e27e2e8141f6223b33f12d9d5d39e/src/xdist/dsession.py) · [worker tests](https://github.com/pytest-dev/pytest-xdist/blob/9243bc1c844e27e2e8141f6223b33f12d9d5d39e/testing/test_remote.py)

| Realism | Verifiability | Transfer | Contamination resistance | Setup cost | Diversity |
| :---: | :---: | :---: | :---: | :---: | :---: |
| 5 | 5 | 5 | 5 | 2 | 4 |

Public event risk **medium**. Proposed variant risk **low**. Setup cost runs from 1 (light) to 5 (heavy).

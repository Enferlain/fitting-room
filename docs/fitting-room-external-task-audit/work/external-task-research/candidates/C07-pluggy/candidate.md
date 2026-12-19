# C07 · Pluggy · Review entry-point metadata changes

## Baseline research

**Source and date.** Pluggy [entry-point fix](https://github.com/pytest-dev/pluggy/commit/4d6b10d28b7af1b0a64e19cd2a709d519f2e06f4) · Oct 21.

**Area.** Review triage. **Size.** Medium. **Grading.** `new_test`.

**C07 · pytest-dev/pluggy** · Snapshot [`93de545c3a31880feaf0f6bb8870b30d602cf681`](https://github.com/pytest-dev/pluggy/commit/93de545c3a31880feaf0f6bb8870b30d602cf681) (2026-11-19). Source event [Fix declined entry point distribution tracking](https://github.com/pytest-dev/pluggy/commit/4d6b10d28b7af1b0a64e19cd2a709d519f2e06f4) (2026-10-21). [`_manager.py`](https://github.com/pytest-dev/pluggy/blob/93de545c3a31880feaf0f6bb8870b30d602cf681/src/pluggy/_manager.py#L502) · [`test_pluginmanager.py`](https://github.com/pytest-dev/pluggy/blob/93de545c3a31880feaf0f6bb8870b30d602cf681/testing/test_pluginmanager.py).

**Baseline setup.** Python, pytest.

**Audit disposition.** Keep as a mixed-review reserve.

`load_setuptools_entrypoints` skips filtered/blocked names, then uses the actual return of `register` to name the distribution entry and increment the count. `unregister` handles plugins with or without hook callers and removes distribution metadata by registered name. The public fix focused on declined registrations. [public fix](https://github.com/pytest-dev/pluggy/commit/4d6b10d28b7af1b0a64e19cd2a709d519f2e06f4) · [manager implementation](https://github.com/pytest-dev/pluggy/blob/93de545c3a31880feaf0f6bb8870b30d602cf681/src/pluggy/_manager.py#L502) · [existing manager tests](https://github.com/pytest-dev/pluggy/blob/93de545c3a31880feaf0f6bb8870b30d602cf681/testing/test_pluginmanager.py)

| Realism | Verifiability | Transfer | Contamination resistance | Setup cost | Diversity |
| :---: | :---: | :---: | :---: | :---: | :---: |
| 5 | 5 | 4 | 3 | 1 | 4 |

Public event risk **high**. Proposed variant risk **medium**. Setup cost runs from 1 (light) to 5 (heavy).

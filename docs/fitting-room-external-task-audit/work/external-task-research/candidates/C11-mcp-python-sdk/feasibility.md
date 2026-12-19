# C11 feasibility

**Canonical setup.** Linux CPython 3.12, the pinned SDK plus its matching local `mcp-types` workspace package and Pydantic. Use in-memory tool execution. No network or credentials.

**Baseline slice.** `pytest -q tests/server/mcpserver/test_func_metadata.py` using the local SDK and mcp-types on the import path. 65 passed

**Audit observation.** The current code's TODO and adjacent public fixes give a direct path to the mapping metadata branch. The case remains a useful compatibility reference; C44 and C45 add more agent runtime coverage. Reopen only if the contract includes a distinct shape and runtime contract that a TODO-driven change cannot solve.

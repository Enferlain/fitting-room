# C10 feasibility

**Canonical setup.** Linux CPython 3.12, pytest, local grammar strings. Use Lark's built-in LALR lexer and parse API; no optional external parser is required.

**Baseline slice.** `pytest -q tests/test_parser.py tests/test_trees.py -k 'interactive_parser or transformer'`. 22 passed, 35 skipped

**Audit observation.** The symptom wording can be fair, but the proposed shared line-counter alias is repaired by restoring the exact pinned lexer copy and lies close to the public interactive copy fix. The existing LALR copy path and original cited tests are adequate as a calibration reference. Keep C10 in the bank. Spend authoring time on novel native and compiler state boundaries.

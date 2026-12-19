# C44 · Trace tool retry accounting across repeated runs

**Repository.** pydantic/pydantic-ai.

**Snapshot.** 2026-11-20 default-branch snapshot · [`ebcaf6586c12885ea19f4e63cbe306e7527d00e1`](https://github.com/pydantic/pydantic-ai/commit/ebcaf6586c12885ea19f4e63cbe306e7527d00e1).

**Source.** ToolManager.for_run_step and official tool timeout and retry documentation; use fake provider only.

**Category.** Agent tool lifecycle and state. **Design.** investigation. **Size.** Medium. **Grading.** `checkable_answer`.

**Source anchors.** [`tool_manager.py`](https://github.com/pydantic/pydantic-ai/blob/ebcaf6586c12885ea19f4e63cbe306e7527d00e1/pydantic_ai_slim/pydantic_ai/tool_manager.py) · [`__init__.py`](https://github.com/pydantic/pydantic-ai/blob/ebcaf6586c12885ea19f4e63cbe306e7527d00e1/pydantic_ai_slim/pydantic_ai/agent/__init__.py) · [`tools-advanced.md`](https://github.com/pydantic/pydantic-ai/blob/ebcaf6586c12885ea19f4e63cbe306e7527d00e1/docs/tools-advanced.md)

| Realism | Verifiability | Transfer | Contamination resistance | Setup cost | Diversity |
| :---: | :---: | :---: | :---: | :---: | :---: |
| 5 | 5 | 5 | 5 | 2 | 5 |

Public event risk **medium**. Proposed variant risk **low**. Setup cost runs from 1 (light) to 5 (heavy).

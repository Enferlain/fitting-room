# C48 · Account for one-call approval decisions across pause and resume

**Repository.** openai/openai-agents-python.

**Snapshot.** 2026-11-20 default-branch snapshot · [`6c4e4a29cd08eef454db6980d74da6afc8939d24`](https://github.com/openai/openai-agents-python/commit/6c4e4a29cd08eef454db6980d74da6afc8939d24).

**Source.** Public human-in-the-loop documentation, RunState decision APIs and approval serialization in the clean SDK.

**Category.** Agent permissions, provenance and trial state. **Design.** investigation / design review. **Size.** Medium. **Grading.** `checkable_answer`.

**Source anchors.** [`human_in_the_loop.md`](https://github.com/openai/openai-agents-python/blob/6c4e4a29cd08eef454db6980d74da6afc8939d24/docs/human_in_the_loop.md) · [`run_state.py`](https://github.com/openai/openai-agents-python/blob/6c4e4a29cd08eef454db6980d74da6afc8939d24/src/agents/run_state.py) · [`run_context.py`](https://github.com/openai/openai-agents-python/blob/6c4e4a29cd08eef454db6980d74da6afc8939d24/src/agents/run_context.py) · [`test_run_state.py`](https://github.com/openai/openai-agents-python/blob/6c4e4a29cd08eef454db6980d74da6afc8939d24/tests/test_run_state.py)

| Realism | Verifiability | Transfer | Contamination resistance | Setup cost | Diversity |
| :---: | :---: | :---: | :---: | :---: | :---: |
| 5 | 5 | 5 | 5 | 2 | 5 |

Public event risk **medium**. Proposed variant risk **low**. Setup cost runs from 1 (light) to 5 (heavy).

# C45 · Distinguish latest-state recovery from historical replay

**Repository.** langchain-ai/langgraph.

**Snapshot.** 2026-11-20 default-branch snapshot · [`01d7b9e17b3dcf803cf0df6593930534f194d546`](https://github.com/langchain-ai/langgraph/commit/01d7b9e17b3dcf803cf0df6593930534f194d546).

**Source.** Current Pregel state loop and in-memory saver; #9634 optimized which pending writes are examined. [Public event](https://github.com/langchain-ai/langgraph/pull/9634).

**Category.** Durable agent state and provenance. **Design.** investigation. **Size.** Medium. **Grading.** `checkable_answer`.

**Source anchors.** [`_loop.py`](https://github.com/langchain-ai/langgraph/blob/01d7b9e17b3dcf803cf0df6593930534f194d546/libs/langgraph/langgraph/pregel/_loop.py) · [`__init__.py`](https://github.com/langchain-ai/langgraph/blob/01d7b9e17b3dcf803cf0df6593930534f194d546/libs/checkpoint/langgraph/checkpoint/memory/__init__.py) · [`test_time_travel.py`](https://github.com/langchain-ai/langgraph/blob/01d7b9e17b3dcf803cf0df6593930534f194d546/libs/langgraph/tests/test_time_travel.py) · [`test_pregel.py`](https://github.com/langchain-ai/langgraph/blob/01d7b9e17b3dcf803cf0df6593930534f194d546/libs/langgraph/tests/test_pregel.py)

| Realism | Verifiability | Transfer | Contamination resistance | Setup cost | Diversity |
| :---: | :---: | :---: | :---: | :---: | :---: |
| 5 | 5 | 5 | 5 | 2 | 5 |

Public event risk **medium**. Proposed variant risk **low**. Setup cost runs from 1 (light) to 5 (heavy).

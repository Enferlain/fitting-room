# C38 · Inspect sequence-state rollback, migration and destination ownership

**Repository.** ggml-org/llama.cpp.

**Snapshot.** 2026-11-20 default-branch snapshot · [`374d90a9fc3b3122473e0879041cff2eeb3d568f`](https://github.com/ggml-org/llama.cpp/commit/374d90a9fc3b3122473e0879041cff2eeb3d568f).

**Source.** Public sequence-state C API and existing llama-context state tests; no exact task patch.

**Category.** ML runtime state and offloading. **Design.** investigation. **Size.** Medium–large. **Grading.** `checkable_answer`.

**Source anchors.** [`llama.h`](https://github.com/ggml-org/llama.cpp/blob/374d90a9fc3b3122473e0879041cff2eeb3d568f/include/llama.h) · [`llama-context.cpp`](https://github.com/ggml-org/llama.cpp/blob/374d90a9fc3b3122473e0879041cff2eeb3d568f/src/llama-context.cpp) · [`cases-kv.cpp`](https://github.com/ggml-org/llama.cpp/blob/374d90a9fc3b3122473e0879041cff2eeb3d568f/tests/llama-context/cases-kv.cpp) · [`cases-rs.cpp`](https://github.com/ggml-org/llama.cpp/blob/374d90a9fc3b3122473e0879041cff2eeb3d568f/tests/llama-context/cases-rs.cpp) · [`CMakeLists.txt`](https://github.com/ggml-org/llama.cpp/blob/374d90a9fc3b3122473e0879041cff2eeb3d568f/tests/CMakeLists.txt)

| Realism | Verifiability | Transfer | Contamination resistance | Setup cost | Diversity |
| :---: | :---: | :---: | :---: | :---: | :---: |
| 5 | 4 | 5 | 5 | 3 | 5 |

Public event risk **medium**. Proposed variant risk **low**. Setup cost runs from 1 (light) to 5 (heavy).

# C46 · Specify trial-local sandbox setup and teardown ownership

**Repository.** anthropic-experimental/sandbox-runtime.

**Snapshot.** 2026-11-12 v0.0.83 snapshot · [`0bbebed0aa9a8e628dc4df8bc30293550a1988eb`](https://github.com/anthropic-experimental/sandbox-runtime/commit/0bbebed0aa9a8e628dc4df8bc30293550a1988eb).

**Source.** Existing initialize/reset lifecycle and injected Windows SDK fixtures. Task uses harmless fake resources and no real authorization changes. [Public event](https://github.com/anthropics/sandbox-runtime/pull/820).

**Category.** Agent sandbox lifecycle and configuration provenance. **Design.** design review. **Size.** Medium–large. **Grading.** `checkable_answer`.

**Source anchors.** [`sandbox-manager.ts`](https://github.com/anthropic-experimental/sandbox-runtime/blob/0bbebed0aa9a8e628dc4df8bc30293550a1988eb/src/sandbox/sandbox-manager.ts) · [`configurable-proxy-ports.test.ts`](https://github.com/anthropic-experimental/sandbox-runtime/blob/0bbebed0aa9a8e628dc4df8bc30293550a1988eb/test/configurable-proxy-ports.test.ts) · [`winsrt.test.ts`](https://github.com/anthropic-experimental/sandbox-runtime/blob/0bbebed0aa9a8e628dc4df8bc30293550a1988eb/test/sandbox/winsrt.test.ts) · [`package.json`](https://github.com/anthropic-experimental/sandbox-runtime/blob/0bbebed0aa9a8e628dc4df8bc30293550a1988eb/package.json)

| Realism | Verifiability | Transfer | Contamination resistance | Setup cost | Diversity |
| :---: | :---: | :---: | :---: | :---: | :---: |
| 5 | 4 | 5 | 5 | 3 | 5 |

Public event risk **medium**. Proposed variant risk **low**. Setup cost runs from 1 (light) to 5 (heavy).

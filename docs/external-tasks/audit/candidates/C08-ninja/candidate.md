# C08 · Ninja · Explain two builds with an unchanged generated output

## Baseline research

**Source and date.** Ninja [dirty-scan refactor](https://github.com/ninja-build/ninja/commit/a658435634be58bdef424d2d1a36f7c194b81c69), [graph code](https://github.com/ninja-build/ninja/blob/1a8fee23135e57cda12d47aedb19f795353fa13c/src/graph.cc#L237) · Jul 18.

**Area.** Build investigation. **Size.** Medium. **Grading.** `checkable_answer`.

**C08 · ninja-build/ninja** · Snapshot [`1a8fee23135e57cda12d47aedb19f795353fa13c`](https://github.com/ninja-build/ninja/commit/1a8fee23135e57cda12d47aedb19f795353fa13c) (2026-11-03). Source event [Refactor dirty‑state recomputation with caching and cleanup](https://github.com/ninja-build/ninja/commit/a658435634be58bdef424d2d1a36f7c194b81c69) (2026-07-18). [`graph.cc`](https://github.com/ninja-build/ninja/blob/1a8fee23135e57cda12d47aedb19f795353fa13c/src/graph.cc#L237) · [`build.cc`](https://github.com/ninja-build/ninja/blob/1a8fee23135e57cda12d47aedb19f795353fa13c/src/build.cc) · [`build_test.cc`](https://github.com/ninja-build/ninja/blob/1a8fee23135e57cda12d47aedb19f795353fa13c/src/build_test.cc) · [`manual.asciidoc`](https://github.com/ninja-build/ninja/blob/1a8fee23135e57cda12d47aedb19f795353fa13c/doc/manual.asciidoc).

**Baseline setup.** C++, Python for bootstrap.

**Audit disposition.** Promote with corrected build-log oracle.

`Builder::FinishCommand` restats outputs and calls `Plan::CleanNode` for unchanged ones with `restat`. The dirty scan can use a build-log mtime rather than the output file mtime for such an edge, and independently checks the command hash for ordinary rules. Existing tests include an edge with a single dependent output still dirty. [graph dirty-state logic](https://github.com/ninja-build/ninja/blob/1a8fee23135e57cda12d47aedb19f795353fa13c/src/graph.cc#L237) · [build execution](https://github.com/ninja-build/ninja/blob/1a8fee23135e57cda12d47aedb19f795353fa13c/src/build.cc) · [restat tests](https://github.com/ninja-build/ninja/blob/1a8fee23135e57cda12d47aedb19f795353fa13c/src/build_test.cc) · [manual](https://ninja-build.org/manual.html) · [dirty-scan history](https://github.com/ninja-build/ninja/commit/a658435634be58bdef424d2d1a36f7c194b81c69)

| Realism | Verifiability | Transfer | Contamination resistance | Setup cost | Diversity |
| :---: | :---: | :---: | :---: | :---: | :---: |
| 5 | 5 | 5 | 5 | 2 | 5 |

Public event risk **medium**. Proposed variant risk **low**. Setup cost runs from 1 (light) to 5 (heavy).

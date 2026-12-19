# C08 · Author only

## Design and grading material

- **Contamination.** Low. Public docs and tests explain restat in general. The private graph and observations require reasoning about which output and which timestamp affect which process.
- **Private transformation.** Keep upstream. Author a compact build graph with a mixed-output edge and explicit input dependencies for two consumers. Supply stamped observations for an initial build, an input edit that rewrites only one output, a clean rerun, and a rerun after log deletion. Use ordinary rules; include an order-only dependency only as a separate control.
- **Hidden rubric · `checkable_answer`.** Require per-output comparisons, downstream pruning after a successful command, which outputs actually feed each consumer, and the use of recorded mtime and command hash in the next process. With the log removed and the unchanged output older than the input, explain why the producer is dirty again. Require a concrete prediction for the two consumers in each trace and support it with the actual graph. No grading on exact human-readable `-d explain` wording.
- **Value and difficulty.** Medium. The same visible result can arise from two separate code paths. The task probes old versus new process state and evidence-based performance diagnosis.

This proposal uses clean source or a new contract. No upstream regression injection is specified.

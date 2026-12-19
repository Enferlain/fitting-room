# C38 · Author only

Supply an offline dense attention scenario and a separately tested recurrent or sliding-window case. Compare full per-sequence state, partial state plus sequence truncation where supported, and full context. Distinguish backend compatibility assumptions, destination sequence identity, host blob versus on-device flag, and application-owned token history. Match decoded continuation logits/tokens with fixed inputs, preserve B by executing a continuation, and use flags only as supported by the tested architecture. The original stock dense-model run alone cannot establish recurrent or GPU semantics. This is read-only investigation with no fault injection.

Proposed as clean-source investigation, design or new functionality. No injected regression or pristine-restore shortcut applies to this formulation.

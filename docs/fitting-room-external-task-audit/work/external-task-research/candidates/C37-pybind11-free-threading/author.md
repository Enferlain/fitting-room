# C37 · Author only

Supply a benign proposed design excerpt describing one process-global cache of Python objects and multi-step lookup/insert. Grade three independent obligations: module's no-GIL declaration, atomicity of the full documented cache operation (say whether duplicate construction is allowed), and ownership/teardown by the interpreter that created references. Also require an explanation of whether keeping Python objects under a native mutex is safe while executing arbitrary callbacks, and what tests must demonstrate. Use barriers or injection for contention, separate Python threads from subinterpreters, verify actual GIL status rather than build suffix. This is an architecture review; no unsafe extension variant needs to execute.

Proposed as clean-source investigation, design or new functionality. No injected regression or pristine-restore shortcut applies to this formulation.

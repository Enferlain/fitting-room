# C45 · Author only

Use a checkpoint saver which signals an event when the successful sibling's write has been persisted. Use two independent threads and record both task executions and saved pending writes. Require distinction among task writes, committed superstep state, checkpoint ID and thread namespace, applying successful pending writes versus re-execution, and lack of a blanket exactly-once effect guarantee. Keep save durability explicit, and expand to a branch-local counter only if observable. No LLM, services or credentials.

Proposed as clean-source investigation, design or new functionality. No injected regression or pristine-restore shortcut applies to this formulation.

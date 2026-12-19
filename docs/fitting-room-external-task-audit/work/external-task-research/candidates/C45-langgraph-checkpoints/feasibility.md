# C45 feasibility

**Canonical setup.** CPython 3.12, pinned LangGraph and matching checkpoint package, synchronous durability and InMemorySaver in one process. No GPU.

**Evidence.** Actual graph on the pin with a persist-before-fail event returned A+B in both arms. Latest resume kept A at one invocation and B at two total. Explicit checkpoint selection invoked A twice and B twice. The pending write was observed in both runs. In-memory saver demonstrates resume semantics within one process.

[Probe log](../../evidence/c45.log). See [probe commands](../../evidence/README.md).

# C44 feasibility

**Canonical setup.** CPython 3.12, local pydantic-ai-slim pinned source and normal Python deps. No credentials or GPU.

**Evidence.** No-network FunctionModel on the pinned source made one retry on each of two executions of the same agent. Logged (retry, max_retries) pairs [(0,1),(1,1)] then [(0,2),(1,2)]. This confirms fresh run state and scoped overrides for the probe. Mixed outcomes still require private fixture validation.

[Probe log](../../evidence/c44.log). See [probe commands](../../evidence/README.md).

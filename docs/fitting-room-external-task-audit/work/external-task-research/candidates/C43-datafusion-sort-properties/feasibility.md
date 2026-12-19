# C43 feasibility

**Canonical setup.** Linux Rust, pinned tz/Arrow dependencies, local in-memory sorted records or tiny Parquet, SQL logic test or standalone CLI. No GPU; full Rust builds are substantial.

**Evidence.** Inspected exact change and its kernel/ordering rationale plus upstream transition SQL. Case additional branch has not run here. Gate on explicit translated values and query plans from the pinned build.

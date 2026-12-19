# C08 feasibility

**Canonical setup.** Linux, GCC/G++, CPython for bootstrap, pinned Ninja checkout, local filesystem with reliable mtimes. Build from source and use the built binary. Use a fake disk or explicit observed mtime ordering when packaging.

**Baseline slice.** Bootstrapped Ninja from source, built `ninja_test` with GoogleTest v1.17.0, ran `ninja_test --gtest_filter='*Restat*'`. 13 passed

**Audit observation.** Ran the source-built Ninja binary with restat and one stable header plus one changing manifest. Initial build ran all three edges. After the input edit the generator and manifest consumer ran while header consumer was pruned; retained log followed by a fresh process produced no work. When the entire build log was removed, generator and both consumers ran, despite the generator preserving both output files in that last run. Consumers independently lacked command records and were dirty. Do not grade only the producer's recorded timestamp or assume a repeat of the edit-arm schedule. Archive -d explain and command trace; authoritative observations are edge selection and mtime relations, not message strings.

[Probe log](../../evidence/c08.log). See [probe commands](../../evidence/README.md).

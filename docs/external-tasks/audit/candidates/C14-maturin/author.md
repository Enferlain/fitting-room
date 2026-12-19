# C14 · Author only

## Design and grading material

- **Contamination.** Medium. The configuration guide provides a ready-made happy path. The private failure transcripts require checking exact status handling, environment lifetime and uv invocation against source.
- **Private transformation.** Give a fresh fixture with a named training group, a source checkout already on modern Maturin, and two transcripts: absent group and nonzero dependency-group install. Ask for a guide change plus one audit explanation. Require guidance for a user expecting dependency versions from an existing uv lockfile, including that the implementation uses `uv export` without `--locked` and how to check lock freshness independently. Preserve scope to docs.
- **Hidden rubric · `checkable_answer`.** Parse the submitted TOML example. Check that `pgo-command`, group declaration and group selection agree; identify default and absent-group behavior, total order of instrumented wheel installation and training, uv export/install versus pip group install, the pip version floor from the warning, and the distinction between launch failure and a subprocess nonzero status. Require source lines for lockfile claims. A warning can precede a later training failure, and missing groups can silently skip dependency-group installation.
- **Value and difficulty.** Medium. Copying the config guide gives only the happy path. The task exercises operational documentation that follows implementation through a real migration and its failure branches.

This proposal uses clean source or a new contract. No upstream regression injection is specified.

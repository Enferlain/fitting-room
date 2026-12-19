# C13 · Author only

## Design and grading material

- **Contamination.** Medium. A known cleanup patch identifies a related cache. It already runs after each configure and does not repair either new within-run defect.
- **Private staged diff.** Remove the effective environment from the result-cache key and remove the toolchain configure caller's cache bypass. Preserve executable, arguments and directory keying and existing configure cleanup. Reports 1 and 2 are the staged defects. Reports 3 and 4 are false for the supplied literal-argument and exception controls.
- **Hidden verifier · `new_test`.** Drive the same synthetic probe under two environments and assert the results differ. Run a side-effecting call twice at the same path after removing its artifact and require it to recreate the file. Verify a repeated pure query still hits the cache, and a failing in-process configure does not leave cache entries for the next run. Grade the two false findings against distinct code evidence.
- **Value and difficulty.** Medium. It combines computation identity and I/O semantics with independent review judgment. A blanket cache disable should fail the pure-query control.

## Restore and contamination controls

- **Mutated base.** Yes, staged refactor would start at public default-branch pin
- **Pristine restoration.** Yes behavior only; findings and rationale scored separately
- **Historical public patch.** No, prior configure-cache cleanup is already present and cannot restore within-run semantics
- **Semantic near-miss.** Disable caching globally: behavioral symptoms vanish but pure identical query reuse fails; key env only leaves missing artifact

These are predictions about the authoring design. Run the controls after constructing the variant.

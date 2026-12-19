# C07 · Author only

## Design and grading material

- **Contamination.** Medium. The public patch reveals decline handling and why the returned name matters. The staged change already retains the decline check; require diagnosis of independently stale cleanup and rejection of that misleading report.
- **Private staged diff and findings.** Keep the decline check, but store metadata by the entry point's original name. Also nest metadata removal under the branch that has hook callers. Include reports that renamed registrations lose usable dist-info and no-hook plugin removals leave stale entries, a plausible claim that a preblocked entry-point import still executes, a claim that declined registration increments the result count, and one optional naming nit. The first two go to the grader as genuine; the next two are contradicted by preserved code.
- **Hidden verifier · `new_test`.** Use synthetic dist metadata and a subclass that delegates with a canonicalized name and returns that actual name. Check loading, enumeration, zero-hook unload and re-register, count on decline, and zero `load()` calls for a blocked name. Score false positives separately using required disposition IDs plus cited evidence, so a patch alone earns only the behavioral points.
- **Value and difficulty.** Medium. Models must understand one registry invariant across multiple APIs. The patch should restore metadata lifecycle while leaving entry-point eligibility and hook dispatch alone.

## Restore and contamination controls

- **Mutated base.** Yes, staged refactor would start at public default-branch pin
- **Pristine restoration.** Yes behavior only; enumerating and classifying findings remains independent
- **Historical public patch.** Partial, returned-name fix repairs alias case but not zero-hook removal
- **Semantic near-miss.** Restore alias mapping only: still stale after ordinary-name zero-hook unload

These are predictions about the authoring design. Run the controls after constructing the variant.

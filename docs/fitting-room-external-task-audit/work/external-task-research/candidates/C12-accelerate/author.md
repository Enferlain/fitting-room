# C12 · Author only

## Design and grading material

- **Contamination.** Low. Context-manager patterns and removable handles are standard and useful. The private API contract and rollback case still require reading both registration and checkpoint entry points.
- **Private transformation.** Add a fresh scoped pairing API, for example `accelerator.checkpoint_hooks(save_hook, load_hook)`. Both callbacks are required; use the same callback contracts as persistent APIs. Put the scope on the `Accelerator` instance. The case is an evaluator that reads a temporary lightweight checkpoint format, then continues ordinary training in the same process.
- **Hidden verifier · `new_test`.** Use a small linear model and local checkpoint directories. Verify actual save and load invoke the right callbacks in registration order. Assert nested scope exit removes only its own pair, an exception in the scope restores the original hooks, and a forced failure installing the second handle removes the first. Preserve the original raised exception and leave persistent handles valid. Changing registrations from inside a currently executing hook is outside this API contract.
- **Value and difficulty.** Medium. The modification is an API and state-lifecycle change. A sound solution reuses existing registrations, bounds ownership to the context, and cleans up partially completed setup.

This proposal uses clean source or a new contract. No upstream regression injection is specified.

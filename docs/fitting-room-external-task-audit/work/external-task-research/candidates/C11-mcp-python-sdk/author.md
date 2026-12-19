# C11 · Author only

## Design and grading material

- **Contamination.** Medium. The current TODO and public typed-map patch can point directly to the generic branch. Require bare-map and explicit result cases plus wire-shape tests to retain diagnostic depth.
- **Private transformation.** Request top-level metadata preservation for bare and typed string-map forms. Keep the current object representation and explicit `CallToolResult` behavior. Supply one ordinary return-value case and one explicitly structured result case so a change limited to JSON Schema generation is insufficient.
- **Hidden verifier · `new_test`.** Register live tools with local fixtures. Check that a mapping-level size constraint appears in advertised schema, valid output is a direct object, and too-small or too-large output fails validation. Check bare `dict`, `dict[str, T]`, and `typing.Dict[str, T]`; additionally exercise annotated `CallToolResult` and a wrapped non-string-keyed mapping plus the explicit opt-out. Choose a supported mapping-level constraint rather than Pydantic-specific unsupported metadata.
- **Value and difficulty.** Medium. The documented TODO lowers localization difficulty. The task still requires preserving compatibility across return annotation normalization, schema, validation and serialization. Keep its weight below C04 or C01.

This proposal uses clean source or a new contract. No upstream regression injection is specified.

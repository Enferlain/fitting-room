# C10 · Author only

## Design and grading material

- **Contamination.** Medium. The public parser-copy patch localizes the area. It already exists in the starting state. Its literal replay leaves the new lower-layer line-counter alias intact.
- **Private transformation.** Preserve the upstream wrapper/state fix. Make a freshly constructed lexer state share its source state's mutable line counter, as if a cleanup treated the counter as source metadata. Give the task a partially advanced contextual lexer using multiline input; the previous patch leaves this lower-layer alias in place.
- **Hidden verifier · `new_test`.** Advance two independently created branches in alternate order after a common prefix. Assert each resumes with the correct token sequence and positional metadata, including an error after a newline. Include the `as_immutable`/mutable conversion boundary as a control for copying, and check that the normal default copy retains parser values. Avoid asserting that arbitrary custom state must deep-copy unless the public contract promises it.
- **Value and difficulty.** Small. The repair is short. The work is identifying which mutable object remained shared despite distinct wrapper, parser-state and lexer-thread objects. This makes a useful lower-bound calibration task.

## Restore and contamination controls

- **Mutated base.** Yes, pin of public default branch in baseline
- **Pristine restoration.** Yes, restores cursor isolation
- **Historical public patch.** No, copying wrapper or LexerThread alone leaves lower-level line-counter alias
- **Semantic near-miss.** Clone thread and state objects but share mutable counter: still wrong after alternating resumes

These are predictions about the authoring design. Run the controls after constructing the variant.

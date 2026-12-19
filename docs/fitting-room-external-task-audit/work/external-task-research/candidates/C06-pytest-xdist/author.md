# C06 · Author only

## Design and grading material

- **Contamination.** Low. The docs describe work stealing and minimum queue depth. Grade exact event order and how each of two private timelines changes ownership, details for which recalling the introduction is insufficient.
- **Private transformation.** Use the unmodified snapshot. Give a timeline making controller pending indices differ from queue contents. After the receiver becomes idle, let the donor prefetch one requested index before it processes the command. Include a separate branch in which it dies after an acknowledged completion but before replying to a new steal. Specify event order and queue contents where it matters.
- **Hidden rubric · `checkable_answer`.** Require distinction among current, prefetched, locally stealable and controller-assigned indices; all-or-none removal and an empty acknowledgement; controller ownership change only on reply; tail selection, the minimum pending threshold and only one outstanding request. In the crash branch, the first remaining pending index is reported as the crash item, the remaining indices are returned to global pending, and the outstanding request clears. Credit students who state that the controller's inferred crash item depends on observed completion events.
- **Value and difficulty.** Medium. It grades a protocol trace across a scheduler and a worker process. A strong answer follows the actual event handlers and shows which tests can be executed, moved or reported as crashed on each branch.

This proposal uses clean source or a new contract. No upstream regression injection is specified.

# C30 · meson-coredata

## Baseline research

**Source and date.** Meson [CoreData serialization](https://github.com/mesonbuild/meson/commit/28bfd5378353bcd42a17b51261e562968d999161) · Nov 14.

**Area.** Migration design. **Size.** Medium. **Grading.** `checkable_answer`.

**Baseline setup.** Python, compiler and Ninja.

Persisted compiler state substitutes an environment reference during serialization and restores it on load. Trace which state must be fresh after reload.

Research lead retained from the baseline bank. A concrete task and variant have yet to be specified.

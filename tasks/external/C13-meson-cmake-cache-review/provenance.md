# C13 · Meson CMake cache review

External task from the 2026-11-20 audit, authored in batch 01 on 2026-11-21 and
validated there under Bubblewrap with CPython 3.12.14, CMake 4.4.5, Ninja 1.13.2
and GCC 14.2.0 (no-op 0/10 review, oracle 5/5, alternative passes, near miss fails
behavior, pristine restore passes behavior with review 0/10, historical cleanup
patch fails both). The snapshot is Meson at `fd664ae6` plus the staged refactor of
`mesonbuild/cmake/{executor,toolchain}.py` and the review cases, with digests
identical to the batch-01 staging record. CMake and Ninja now come from their PyPI
wheels (official CMake 4.4.5; Kitware's Ninja 1.13.2 build) instead of the upstream
archives; Ninja is used only by the upstream smoke.

Grading needs both scores (`scores.json`): the behavior check runs the maintainer's
own probe fixture with a held-out CMake script and fresh literal values, and the
review check compares `review.json` claim by claim. A pristine restore of the two
staged files passes behavior but not review, so this task measures diagnosis.

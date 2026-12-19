<!-- external task C13; the statement is visible/TASK.md in the trial -->
# Review an in-process CMake probe refactor

Meson is reviewing a staged refactor to CMake probe caching. Fix the confirmed defects and leave identical pure queries reusable. Reproduce the supplied cases with `python cases/probe.py`. Submit `review.json` as specified in `cases/review-format.json`.

1. Two otherwise identical queries can share a result across different effective environments when CMake reads the environment.
2. A repeated toolchain configure can report success after its generated marker file was removed, leaving that file absent.
3. Calls in the same build directory and environment can share a result across the supplied two different literal `-DPROBE_MODE` arguments even though the script reads the value.
4. When `mesonmain.run` raises during an in-process configure, the CMake result cache is left untouched.

Decide each report on the staged code and its supplied case. Identify the evidence for each decision. Preserve the pure-query cache.

The repository is in your working directory. Write `review.json` there.

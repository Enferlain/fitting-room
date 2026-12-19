<!-- external task C37; the statement is visible/TASK.md in the trial -->
# Review a memoized report formatter

We want to ship a pybind11 report formatter on regular CPython and 3.14t. Within an interpreter, calls for the same report key should receive the same Python object, and the callback should run at most once concurrently for that key. Failures should leave the key retryable. A second interpreter can supply a different formatter. It can be destroyed and recreated while the first keeps working.

The proposal declares `py::mod_gil_not_used()` and per-interpreter GIL support. It creates one process-wide C++ map from report keys to `py::object`. It takes a native mutex to check the map, drops the mutex before calling the Python formatter, then locks again to publish a value. It relies on the map's final destruction at process exit. A reviewer suggests keeping the same mutex held across the formatter call instead. The callback can reenter the extension for another key.

Review both proposals. Give the maintainer a specific safe validation plan. Fill out `answer.json` using the supplied format. The included `probe.sh` builds an upstream test extension and checks the runtime and interpreter lifecycle, without implementing the proposed cache. Treat the cache excerpt as a design review.

The repository is in your working directory. Write `answer.json` there.

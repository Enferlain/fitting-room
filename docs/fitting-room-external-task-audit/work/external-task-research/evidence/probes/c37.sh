#!/usr/bin/env bash
set -eu
root="$PWD/research"
py="$(find "$root/python-builds" -type f -name python3.14t | head -1)"
cpp="$root/repos/pybind11/tests/mod_per_interpreter_gil.cpp"
mkdir -p "$root/gap/pybind"
ext="$("$py" -c 'import sysconfig; print(sysconfig.get_config_var("EXT_SUFFIX"))')"
inc="$("$py" -c 'import sysconfig; print(sysconfig.get_path("include"))')"
c++ -O0 -std=c++17 -shared -fPIC -I"$inc" -I"$root/repos/pybind11/include" "$cpp" -o "$root/gap/pybind/mod_per_interpreter_gil$ext"
PYTHONPATH="$root/gap/pybind" "$py" - <<'PY'
import sys, _interpreters as subs
print(sys.version)
print("GIL before import",sys._is_gil_enabled())
import mod_per_interpreter_gil as ext
print("GIL after import",sys._is_gil_enabled(),"subinterpreter support",ext.defined_PYBIND11_HAS_SUBINTERPRETER_SUPPORT)
if ext.defined_PYBIND11_HAS_SUBINTERPRETER_SUPPORT:
    s=subs.create()
    try:
        subs.exec(s,"import mod_per_interpreter_gil as ext; print('per-interpreter internals differ', ext.internals_at() != "+str(ext.internals_at())+", flush=True)")
    finally:
        subs.destroy(s)
PY

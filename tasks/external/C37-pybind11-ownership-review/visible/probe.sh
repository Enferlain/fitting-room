#!/usr/bin/env bash
set -euo pipefail
for mode in gil free; do
    python=$(find "/toolchain/$mode/bin" -type f -name 'python3.14*' ! -name '*-config' | head -n1)
    inc=$("$python" -c 'import sysconfig; print(sysconfig.get_path("include"))')
    suffix=$("$python" -c 'import sysconfig; print(sysconfig.get_config_var("EXT_SUFFIX"))')
    build=$(mktemp -d)
    c++ -O0 -std=c++17 -shared -fPIC -I"$inc" -Iinclude tests/mod_per_interpreter_gil.cpp \
        -o "$build/mod_per_interpreter_gil$suffix"
    PYTHONPATH="$build" "$python" probe.py "$mode"
done

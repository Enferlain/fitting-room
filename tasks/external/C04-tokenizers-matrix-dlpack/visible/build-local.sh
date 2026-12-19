#!/usr/bin/env bash
set -euo pipefail
product=${1:-/tmp/tokenizers-import}
export CARGO_BUILD_JOBS=4
export CARGO_PROFILE_DEV_DEBUG=0
export CARGO_INCREMENTAL=0
export PYO3_PYTHON="$(command -v python)"
export CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-/tmp/tokenizers-target}"
cargo build --locked --offline --manifest-path bindings/python/Cargo.toml
mkdir -p "$product"
cp -r bindings/python/python/tokenizers "$product/"
cp "$CARGO_TARGET_DIR/debug/libtokenizers.so" "$product/tokenizers/tokenizers.abi3.so"
echo "PYTHONPATH=$product"

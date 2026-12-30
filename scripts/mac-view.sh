#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
export DYLD_LIBRARY_PATH="$(uv run --frozen python -c 'import sys; print(sys.base_prefix)')/lib${DYLD_LIBRARY_PATH:+:$DYLD_LIBRARY_PATH}"
exec uv run --frozen mjpython scripts/view.py "$@"

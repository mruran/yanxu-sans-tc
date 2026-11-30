#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
export PATH="$PWD/.venv/bin:$PATH"
./workflow/fetch.sh
exec python workflow/stage3.py "$@"

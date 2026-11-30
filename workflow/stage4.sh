#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
exec .venv/bin/python workflow/stage4.py "$@"

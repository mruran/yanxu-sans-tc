#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
export PATH="$PWD/.venv/bin:$PATH"
./workflow/fetch.sh
python workflow/inspect_fonts.py inputs baseline
python workflow/validate.py validators inputs baseline
python workflow/validate.py browser inputs baseline --channel "${1:-chrome}"
python workflow/check_evidence.py inputs baseline

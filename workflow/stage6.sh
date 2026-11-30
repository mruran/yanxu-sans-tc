#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
py=.venv/bin/python
mkdir -p stage6/.work
if [ ! -d stage6/.work/python/PIL ]; then
  uv pip install --offline --python "$py" --target stage6/.work/python pillow==13.0.0
fi
for step in build shape verify metadata atlas extras marks proofs report; do
  "$py" "workflow/stage6/$step.py"
done

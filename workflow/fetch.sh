#!/bin/sh
set -eu
ref=00274ad1962268eb06743ba956e051d1345a0688
if [ ! -d inputs/.git ]; then git init -q inputs; fi
if ! git -C inputs cat-file -e "$ref^{commit}" 2>/dev/null; then
  git -C inputs -c http.lowSpeedLimit=1024 -c http.lowSpeedTime=60 fetch --depth=1 https://github.com/chiron-fonts/zev-hei-tc.git "$ref"
fi
git -C inputs checkout --quiet --detach "$ref"
test "$(git -C inputs rev-parse HEAD:LICENSE.md)" = 2d1c972d2367704633c7f0b675bcf8dd58e01669
test -z "$(git -C inputs status --porcelain --untracked-files=all)"

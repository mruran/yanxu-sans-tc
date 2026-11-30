#!/bin/sh
set -eu
cache=stage5/.tools
mkdir -p "$cache"
if [ ! -f "$cache/epubcheck-5.4.0/epubcheck.jar" ]; then
  curl -fL --max-time 180 --retry 2 -o "$cache/checker.zip" https://github.com/w3c/epubcheck/releases/download/v5.4.0/epubcheck-5.4.0.zip
  echo "33350c61038e71dfb3d45a76aed04bf5481e6d5500cb780f6e98db8bbd15a28c  $cache/checker.zip" | shasum -a 256 -c -
  unzip -qo "$cache/checker.zip" -d "$cache"
fi
if ! java -version >/dev/null 2>&1 && [ ! -d "$cache/runtime/jdk4py" ]; then
  uv pip install --python .venv/bin/python --target "$cache/runtime" jdk4py==25.0.5.1
fi

#!/usr/bin/env sh
set -eu
cd "$(dirname "$0")/.."
PYTHON="${PYTHON:-python}"
"$PYTHON" start.py --check
"$PYTHON" -m compileall -q backend start.py
"$PYTHON" -m pytest -q tests
node --check frontend/app.js
node --experimental-strip-types --test frontend-next/tests/*native.test.mjs tests/*native.test.cjs

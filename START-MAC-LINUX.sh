#!/usr/bin/env sh
set -eu
cd "$(dirname "$0")"
if [ ! -x .venv/bin/python ]; then sh scripts/setup.sh; fi
.venv/bin/python start.py --check
exec .venv/bin/python start.py

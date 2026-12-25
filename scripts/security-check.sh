#!/usr/bin/env sh
# Optional tooling, not installed by default. Run with reviewed dependencies.
set -eu
cd "$(dirname "$0")/.."
python -m bandit -r backend
python -m pip_audit -r requirements.txt
# npm audit needs registry access and installed dependencies/lockfile.
(cd frontend-next && npm audit)

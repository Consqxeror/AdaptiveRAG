#!/usr/bin/env sh
set -eu
cd "$(dirname "$0")/../frontend-next"
node --version
npm --version
if [ -f package-lock.json ]; then npm ci; else npm install; fi
npm run typecheck
npm run lint
npm run test
npm run build

#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT/frontend"
npm install
npm run build
cd "$ROOT"
python -m compileall backend
python -m pytest
echo "Build complete."
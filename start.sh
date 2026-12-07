#!/usr/bin/env sh
# Mac/Linux launcher: builds the games the first time, then opens your browser.
set -e
cd "$(dirname "$0")"
if [ ! -f frontend/dist/index.html ]; then
  (cd frontend && npm install --no-fund --no-audit && npm run build)
fi
uv run --project backend playroom

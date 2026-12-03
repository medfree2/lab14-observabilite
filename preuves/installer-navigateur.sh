#!/usr/bin/env bash
# Chromium est installé uniquement sur le runner de tests, jamais dans les images API.
set -euo pipefail
BROWSER_DIRECTORY="${RUNNER_TEMP:-/tmp}/lab-browser"
npm install --prefix "$BROWSER_DIRECTORY" --no-save --ignore-scripts --no-audit --no-fund playwright@1.65.2
"$BROWSER_DIRECTORY/node_modules/.bin/playwright" install --with-deps chromium
if [[ -n "${GITHUB_ENV:-}" ]]; then
  echo "NODE_PATH=$BROWSER_DIRECTORY/node_modules" >> "$GITHUB_ENV"
fi

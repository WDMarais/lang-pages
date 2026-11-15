#!/usr/bin/env bash
# Developer-machine setup — installs the lint toolchain and activates the
# committed git hooks. This is NOT the server: production provisioning lives in
# scripts/setup.sh (nginx/certbot). Nothing here runs on the VPS.
#
# Run once after cloning:  bash scripts/dev-setup.sh
set -euo pipefail

cd "$(dirname "$0")/.."

echo "==> ESLint (npm devDependencies)"
npm install

echo "==> ruff"
if command -v ruff >/dev/null 2>&1; then
  echo "    ruff already on PATH — skipping"
elif command -v uv >/dev/null 2>&1; then
  uv tool install ruff
elif command -v pipx >/dev/null 2>&1; then
  pipx install ruff
else
  pip install --user ruff
fi

echo "==> git hooks"
git config core.hooksPath scripts/hooks

echo "==> merge driver for build outputs (.gitattributes: merge=generated)"
git config merge.generated.name "build output: keep ours, rebuild after"
git config merge.generated.driver true
if [[ -d addons/.git ]]; then
  git -C addons config merge.generated.name "build output: keep ours, rebuild after"
  git -C addons config merge.generated.driver true
fi
echo "==> merge driver for shared JSON sources (.gitattributes: merge=keyed)"
git config merge.keyed.name "JSON sources: merge by record"
git config merge.keyed.driver "python3 scripts/merge-json.py %O %A %B %P"

echo ""
echo "done — pre-commit lint active:"
echo "  JS:     eslint (braces-always)   ·  npm run lint / lint:fix"
echo "  Python: ruff check               ·  ruff check --fix ."

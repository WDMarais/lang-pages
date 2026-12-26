#!/usr/bin/env bash
# Apply current repo state to a provisioned lang-pages box.
# Lightweight counterpart to setup.sh — skips apt/git-clone, assumes those ran once.
#
#   git pull --ff-only && bash scripts/apply-repo.sh

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
source "$REPO_ROOT/scripts/site.conf"   # DOMAIN, EMAIL

echo "==> nginx config"
bash "$REPO_ROOT/scripts/render-nginx.sh" | sudo tee "/etc/nginx/sites-available/$DOMAIN" > /dev/null
sudo ln -sf "/etc/nginx/sites-available/$DOMAIN" "/etc/nginx/sites-enabled/$DOMAIN"
# The box serves this one site: drop every other enabled vhost — the default, and the
# previous name's after a rename (it would still claim that server_name).
sudo find /etc/nginx/sites-enabled -mindepth 1 ! -name "$DOMAIN" -delete

echo "==> TLS (certbot re-applies to current config; no-op if cert still valid)"
# One certificate (named after DOMAIN) covering DOMAIN + every OLD_DOMAINS name;
# --expand grows/shrinks the existing one when that list changes.
CERT_ARGS=(-d "$DOMAIN")
for d in ${OLD_DOMAINS:-}; do CERT_ARGS+=(-d "$d"); done
sudo certbot --nginx --cert-name "$DOMAIN" "${CERT_ARGS[@]}" --expand \
    --non-interactive --agree-tos -m "$EMAIL"

echo "==> permissions"
sudo chmod -R o+rX "$REPO_ROOT"

echo "==> review log service (/api/)"
sudo cp "$REPO_ROOT/scripts/lang-pages-srs-log.service" /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable lang-pages-srs-log
sudo systemctl restart lang-pages-srs-log

echo "==> reload nginx"
sudo nginx -t
sudo systemctl reload nginx

echo ""
echo "done -- verify: python3 scripts/check-deploy.py"

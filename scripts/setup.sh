#!/usr/bin/env bash
# One-time provisioning for a fresh Ubuntu box.
# Run as ubuntu (passwordless sudo assumed, as on EC2 default AMIs).
# Requires a DNS A record for $DOMAIN (scripts/site.conf) → this instance's IP before running.
#
# After this runs, two things manage the server automatically:
#   - certbot.timer (systemd): renews TLS certs before expiry — installed by certbot, no action needed
#   - deploy updates: bash scripts/deploy.sh from the authoring machine (pull + audio rsync);
#     git pull --ff-only && bash scripts/apply-repo.sh here when nginx.conf changed

set -euo pipefail

REPO_URL="https://github.com/WDMarais/lang-pages.git"
REPO_DIR="/var/www/lang-pages"
# The clone doesn't exist yet on a fresh box, so read the config from beside this script.
source "$(cd "$(dirname "$0")" && pwd)/site.conf"   # DOMAIN, EMAIL

echo "==> packages"
sudo apt-get update -qq
# apache2-utils supplies `htpasswd` for the /author/ Basic-Auth credential file;
# gettext-base supplies `envsubst` for render-nginx.sh (preinstalled on Ubuntu anyway).
sudo apt-get install -y nginx certbot python3-certbot-nginx git apache2-utils gettext-base

echo "==> repo"
if [[ ! -d "$REPO_DIR/.git" ]]; then
    sudo git clone "$REPO_URL" "$REPO_DIR"
fi
sudo chown -R ubuntu:ubuntu "$REPO_DIR"
sudo chmod -R o+rX "$REPO_DIR"

echo "==> nginx"
bash "$REPO_DIR/scripts/render-nginx.sh" | sudo tee "/etc/nginx/sites-available/$DOMAIN" > /dev/null
sudo ln -sf "/etc/nginx/sites-available/$DOMAIN" "/etc/nginx/sites-enabled/$DOMAIN"
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t && sudo systemctl enable --now nginx

echo "==> TLS (certbot installs certbot.timer for automatic renewal)"
CERT_ARGS=(-d "$DOMAIN")
for d in ${OLD_DOMAINS:-}; do CERT_ARGS+=(-d "$d"); done   # one cert for all names
sudo certbot --nginx --cert-name "$DOMAIN" "${CERT_ARGS[@]}" --non-interactive --agree-tos -m "$EMAIL"
sudo systemctl reload nginx

echo ""
echo "done -- https://$DOMAIN/ should be live"
echo "audio banks aren't in git: run bash scripts/deploy.sh from the authoring machine now"
echo "deploy future updates: bash scripts/deploy.sh (authoring machine)"
echo "author-tool logins (one per contributor): sudo bash scripts/setup-author-auth.sh <name>"

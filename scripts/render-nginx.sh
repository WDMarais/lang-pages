#!/usr/bin/env bash
# Print the box's nginx site config: scripts/nginx.conf with ${DOMAIN} filled in from
# scripts/site.conf — plus, when OLD_DOMAINS is set, scripts/nginx-legacy.conf (the
# former names: redirect + the localStorage migrate page). setup.sh / apply-repo.sh
# pipe it into sites-available; run it anywhere to see exactly what the box will get.
#
#   bash scripts/render-nginx.sh
#
# envsubst is given an explicit variable list, so nginx's own $uri / $host /
# $request_uri pass through untouched.
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
source "$HERE/site.conf"
OLD_DOMAINS="${OLD_DOMAINS:-}"

export DOMAIN OLD_DOMAINS
envsubst '${DOMAIN} ${OLD_DOMAINS}' < "$HERE/nginx.conf"
if [[ -n "$OLD_DOMAINS" ]]; then
    envsubst '${DOMAIN} ${OLD_DOMAINS}' < "$HERE/nginx-legacy.conf"
fi

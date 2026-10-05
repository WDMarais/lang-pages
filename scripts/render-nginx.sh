#!/usr/bin/env bash
# Print the box's nginx site config: scripts/nginx.conf with ${DOMAIN} filled in from
# scripts/site.conf. setup.sh / apply-repo.sh pipe it into sites-available; run it
# anywhere to see exactly what the box will get.
#
#   bash scripts/render-nginx.sh
#
# envsubst is given an explicit variable list, so nginx's own $uri / $host /
# $request_uri pass through untouched.
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
source "$HERE/site.conf"

DOMAIN="$DOMAIN" envsubst '${DOMAIN}' < "$HERE/nginx.conf"

#!/usr/bin/env bash
# Deploy to the box: pull both checkouts, then rsync the audio banks and images.
#
# The site audio banks (audio/{cn,jp,kana,sent}/*.mp3) are gen-audio's local cache,
# gitignored — git carries only each bank's manifest.json. So a pull alone leaves the
# box without new clips; this ships them from the local disk. Pull runs FIRST: the
# manifests come from git, and rsync never touches them (a hand-synced manifest would
# block the next --ff-only pull).
#
#   bash scripts/deploy.sh              # pull + rsync
#   DRY_RUN=1 bash scripts/deploy.sh    # show what rsync would change; pulls nothing
#
# Push first — the box pulls origin, not this checkout. Verify afterwards with
# python3 scripts/check-deploy.py.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
source "$ROOT/scripts/site.conf"
HOST="${HOST:-ubuntu@$DOMAIN}"
KEY="${KEY:-$HOME/.ssh/wdmarais-dev.pem}"
DEST=/var/www/lang-pages
SSH="ssh -i $KEY"

# --delete: a clip gen-audio --prune dropped locally goes from the box too. The filter
# confines rsync (and so --delete) to the clips: manifests and anything else stay git's.
RSYNC=(rsync -rtz --delete -e "$SSH" --include='*/' --include='*.mp3' --exclude='*')

# One rsync step, summarised as files sent / deleted. A failed rsync (a dropped
# connection mid-upload) stops the deploy with its exit code, after saying how far it
# got: rsync is resumable, so a re-run sends only what is still missing.
sync() {
  local label=$1 log rc=0 sent deleted
  shift
  log=$(mktemp)
  "$@" --out-format='%i %n' > "$log" || rc=$?
  sent=$(grep -c '^[<>]f' "$log" || true)   # <f pushed to the box, >f a local copy
  deleted=$(grep -c '^\*deleting' "$log" || true)
  rm -f "$log"
  if (( rc )); then
    echo "==> $label: FAILED (rsync exit $rc) after $sent sent, $deleted deleted -- re-run bash scripts/deploy.sh to resume" >&2
    return "$rc"
  fi
  echo "==> $label: $sent sent, $deleted deleted"
}

if [[ -n "${DRY_RUN:-}" ]]; then
  "${RSYNC[@]}" --dry-run --itemize-changes "$ROOT/audio/" "$HOST:$DEST/audio/"
  rsync -rtz --delete -e "$SSH" --dry-run --itemize-changes \
    "$ROOT/shared/referents/" "$HOST:$DEST/shared/referents/"
  exit 0
fi

$SSH "$HOST" "cd $DEST && git pull -q --ff-only && git -C addons pull -q --ff-only"
sync "audio banks" "${RSYNC[@]}" "$ROOT/audio/" "$HOST:$DEST/audio/"

# Draft gallery images (draft/kangxi/img/): same story as the audio banks — git-ignored,
# regenerated locally by data/kangxi-import.py, so they ship from this disk. Plain
# --delete is safe here: the directory holds nothing but the import's output.
if [[ -d "$ROOT/draft/kangxi/img" ]]; then
  $SSH "$HOST" "mkdir -p $DEST/draft/kangxi/img"
  sync "draft gallery" rsync -rtz --delete -e "$SSH" "$ROOT/draft/kangxi/img/" "$HOST:$DEST/draft/kangxi/img/"
fi

# Referent images (shared/referents/): git-ignored, written by the referents-from-*
# folds; data/referents.json (tracked) lists them. After the pull, so the pull that
# stopped tracking them can't delete what this ships. The directory holds only images.
$SSH "$HOST" "mkdir -p $DEST/shared/referents"
sync "referent images" rsync -rtz --delete -e "$SSH" "$ROOT/shared/referents/" "$HOST:$DEST/shared/referents/"

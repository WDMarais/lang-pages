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
#
# Every step goes over one shared SSH connection (ControlMaster), so a deploy does
# one handshake instead of one per step; an rsync that drops retries itself (it
# resumes); and a Windows toast (scripts/notify.sh) says how it ended.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
source "$ROOT/scripts/site.conf"
HOST="${HOST:-ubuntu@$DOMAIN}"
KEY="${KEY:-$HOME/.ssh/wdmarais-dev.pem}"
DEST=/var/www/lang-pages
# One master connection for every step, closed (and its socket removed) on exit.
CTL=$(mktemp -d)
SSH="ssh -i $KEY -o ConnectTimeout=20 -o ControlMaster=auto -o ControlPath=$CTL/%C -o ControlPersist=120"
SUMMARY=()
finish() {
  local rc=$?
  $SSH -O exit "$HOST" 2> /dev/null || true
  rm -rf "$CTL"
  [[ -n "${DRY_RUN:-}" ]] && return
  if (( rc )); then
    bash "$ROOT/scripts/notify.sh" "lang-pages deploy FAILED" "exit $rc; ${SUMMARY[*]:-nothing synced} -- re-run to resume"
  else
    bash "$ROOT/scripts/notify.sh" "lang-pages deploy done" "${SUMMARY[*]:-ok}"
  fi
}
trap finish EXIT

# --delete: a clip gen-audio --prune dropped locally goes from the box too. The filter
# confines rsync (and so --delete) to the clips: manifests and anything else stay git's.
RSYNC=(rsync -rtz --delete -e "$SSH" --include='*/' --include='*.mp3' --exclude='*')

# One rsync step, summarised as files sent / deleted. A failed rsync (a dropped
# connection mid-upload) is retried up to 3 times, 10s then 20s apart: rsync resumes,
# so each try sends only what is still missing. If all 3 fail, the deploy stops with
# its exit code, after saying how far it got.
sync() {
  local label=$1 log rc try sent=0 deleted=0
  shift
  log=$(mktemp)
  for try in 1 2 3; do
    rc=0
    "$@" --out-format='%i %n' > "$log" || rc=$?
    sent=$(( sent + $(grep -c '^[<>]f' "$log" || true) ))   # <f pushed to the box, >f a local copy
    deleted=$(( deleted + $(grep -c '^\*deleting' "$log" || true) ))
    (( rc )) || break
    if (( try < 3 )); then
      echo "==> $label: rsync exit $rc, retrying in $(( try * 10 ))s" >&2
      sleep $(( try * 10 ))
    fi
  done
  rm -f "$log"
  if (( rc )); then
    echo "==> $label: FAILED (rsync exit $rc) after $sent sent, $deleted deleted -- re-run bash scripts/deploy.sh to resume" >&2
    SUMMARY+=("$label: failed")
    return "$rc"
  fi
  echo "==> $label: $sent sent, $deleted deleted"
  SUMMARY+=("$label $sent/$deleted")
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
  sync "draft gallery" rsync -rtz --delete --mkpath -e "$SSH" "$ROOT/draft/kangxi/img/" "$HOST:$DEST/draft/kangxi/img/"
fi

# Referent images (shared/referents/): git-ignored, written by the referents-from-*
# folds; data/referents.json (tracked) lists them. After the pull, so the pull that
# stopped tracking them can't delete what this ships. The directory holds only images.
sync "referent images" rsync -rtz --delete --mkpath -e "$SSH" "$ROOT/shared/referents/" "$HOST:$DEST/shared/referents/"

# Third copy of the referent images (OneDrive or similar), if this machine has one set
# up. A failed backup is reported but doesn't fail a deploy that already landed.
if out=$(bash "$ROOT/scripts/backup-referents.sh" 2>&1); then
  echo "$out"
  [[ "$out" == *"not configured"* ]] || SUMMARY+=("backup ${out#*: }")
else
  echo "$out" >&2
  SUMMARY+=("backup: FAILED")
fi

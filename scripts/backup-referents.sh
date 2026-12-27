#!/usr/bin/env bash
# Third copy of shared/referents/ (the laptop and the box are the other two).
#
# The folder is not in git, and some of its sources are already gone (a Flickr check
# on 2026-12-27 found 10 of 528 dead), so for those our copy is the only one. This
# copies it to a folder a sync client backs up off-site, e.g. OneDrive seen from WSL.
#
#   bash scripts/backup-referents.sh            # copy what is new or changed
#   bash scripts/backup-referents.sh --dry-run  # show what it would copy
#
# Where to: LP_REFERENTS_BACKUP, from the environment or from ~/.lang-pages/.env
# (a machine-local path, so it is not in the repo), e.g.
#   LP_REFERENTS_BACKUP=/mnt/c/Users/<you>/OneDrive/lang-pages-backup/referents
# Unset: says so and exits 0, so deploy.sh can call it on any machine.
#
# Additive on purpose (no --delete): an image dropped or overwritten here stays in the
# backup, so a bad fold or an rm can't propagate. OneDrive's version history covers
# files it changes. data/referents.json is copied alongside, so the backup knows what
# each file is and where it came from.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DEST="${LP_REFERENTS_BACKUP:-}"
if [[ -z "$DEST" && -f "$HOME/.lang-pages/.env" ]]; then
  DEST=$(sed -n 's/^LP_REFERENTS_BACKUP=//p' "$HOME/.lang-pages/.env" | tail -1 | tr -d "\"'")
fi
if [[ -z "$DEST" ]]; then
  echo "==> referent backup: not configured (set LP_REFERENTS_BACKUP in ~/.lang-pages/.env)"
  exit 0
fi
# The parent must exist (e.g. the OneDrive folder): a typo shouldn't create a stray tree.
if [[ ! -d "$(dirname "$DEST")" ]]; then
  echo "==> referent backup: $(dirname "$DEST") does not exist" >&2
  exit 1
fi
mkdir -p "$DEST"

# -rt, not -a: owners and permissions mean nothing on a Windows drive. --modify-window
# tolerates the drive's coarser timestamps, so unchanged files aren't copied again.
log=$(mktemp)
trap 'rm -f "$log"' EXIT
rsync -rt --modify-window=2 --out-format='%i %n' "$@" \
  "$ROOT/shared/referents/" "$ROOT/data/referents.json" "$DEST/" > "$log"
sent=$(grep -c '^>f' "$log" || true)
echo "==> referent backup: $sent copied -> $DEST"

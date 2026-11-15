#!/usr/bin/env bash
# Parallel sessions: one git worktree per session, ready to build and serve.
#
#   bash scripts/worktree.sh new <name> [port]   # worktree + branch <name>, assets linked
#   bash scripts/worktree.sh list
#   bash scripts/worktree.sh rm <name>           # remove it (the branch stays unless merged)
#
# A worktree lives at .claude/worktrees/<name> (gitignored) on branch <name>, cut from
# main. The addons repo gets a matching worktree and branch inside it, since a build
# rewrites addons/*/web/deck.json.
#
# What git doesn't carry is linked from the main checkout, so a worktree builds and
# serves the same site:
#   shared/referents/  draft/kangxi/img/  data/.cache/  node_modules/  .venv/   symlinked
#   audio/*/*.mp3                                                               hard-linked
# The symlinked folders are shared: a photo fetched in a worktree lands in the main
# checkout's shared/referents/, which is where deploy sends it from. Sessions work on
# different referents, so they don't collide. The audio banks are hard links rather
# than a symlink, because their folders also hold tracked manifests; gen-audio
# writes new files and prunes by unlinking, so the main copies are never changed.
#
# Merge back with scripts/integrate.sh <name>, from the main checkout.
set -euo pipefail

MAIN="$(git -C "$(dirname "$0")/.." rev-parse --show-toplevel)"
# from inside a worktree, show-toplevel is the worktree: the main checkout is the
# first entry of `git worktree list`
MAIN="$(git -C "$MAIN" worktree list --porcelain | awk 'NR==1{print $2}')"
WT_DIR="$MAIN/.claude/worktrees"

usage() { sed -n '2,8p' "$0" | sed 's/^# \{0,1\}//'; exit 2; }

# a port no server listens on and no other worktree was given (its .port file), so
# worktrees made before their servers start still get one each
free_port() {
  local p=${1:-8766}
  while (exec 3<>"/dev/tcp/127.0.0.1/$p") 2>/dev/null || grep -qxF "$p" "$WT_DIR"/*.port 2>/dev/null; do p=$((p + 1)); done
  echo "$p"
}

cmd_new() {
  local name=${1:?name}; local port=${2:-}
  [[ "$name" =~ ^[a-z0-9][a-z0-9._-]*$ ]] || { echo "name: lowercase kebab-case, e.g. motion-family" >&2; exit 2; }
  local wt="$WT_DIR/$name"
  [[ -e "$wt" ]] && { echo "$wt already exists" >&2; exit 1; }

  git -C "$MAIN" worktree add -q -b "$name" "$wt" main
  if [[ -d "$MAIN/addons/.git" ]]; then
    git -C "$MAIN/addons" worktree add -q -b "$name" "$wt/addons" main
  fi

  # .gitignore's `dir/` patterns match folders, not the symlinks standing in for them,
  # so ignore the links too (info/exclude is shared by every worktree)
  local exclude; exclude="$(git -C "$MAIN" rev-parse --path-format=absolute --git-common-dir)/info/exclude"
  mkdir -p "$(dirname "$exclude")"
  for d in shared/referents draft/kangxi/img data/.cache node_modules .venv; do
    grep -qxF "/$d" "$exclude" 2>/dev/null || echo "/$d" >> "$exclude"
  done

  for d in shared/referents draft/kangxi/img data/.cache node_modules .venv; do
    [[ -e "$MAIN/$d" ]] || continue
    mkdir -p "$(dirname "$wt/$d")"
    ln -s "$MAIN/$d" "$wt/$d"
  done
  for bank in "$MAIN"/audio/*/; do
    b=$(basename "$bank")
    find "$bank" -maxdepth 1 -name '*.mp3' -exec cp -l -t "$wt/audio/$b/" {} +
  done

  port=${port:-$(free_port 8766)}
  echo "$port" > "$WT_DIR/$name.port"
  cat <<EOF
worktree  $wt
branch    $name (core$( [[ -d "$wt/addons" ]] && echo " + addons"))
serve     cd $wt && python3 scripts/dev-server.py $port   →  http://localhost:$port/
merge     bash scripts/integrate.sh $name   (from $MAIN)
EOF
}

cmd_list() {
  git -C "$MAIN" worktree list
}

cmd_rm() {
  local name=${1:?name}; local wt="$WT_DIR/$name"
  [[ -d "$wt" ]] || { echo "no worktree $wt" >&2; exit 1; }
  if [[ -d "$wt/addons" ]]; then
    git -C "$MAIN/addons" worktree remove "$wt/addons"
    git -C "$MAIN/addons" branch -d "$name" 2>/dev/null || echo "addons branch $name kept (not merged)"
  fi
  # the links are untracked, so remove them first or `worktree remove` refuses
  for d in shared/referents draft/kangxi/img data/.cache node_modules .venv; do
    [[ -L "$wt/$d" ]] && rm "$wt/$d"
  done
  find "$wt/audio" -maxdepth 2 -name '*.mp3' -delete
  git -C "$MAIN" worktree remove "$wt"
  rm -f "$WT_DIR/$name.port"
  git -C "$MAIN" branch -d "$name" 2>/dev/null || echo "branch $name kept (not merged into main)"
}

case "${1:-}" in
  new) shift; cmd_new "$@" ;;
  list) cmd_list ;;
  rm) shift; cmd_rm "$@" ;;
  *) usage ;;
esac

#!/usr/bin/env bash
# Merge a parallel session's branch into main, rebuilding what the build generates.
#
#   bash scripts/integrate.sh <branch> [--no-audio]   # merge, rebuild, gate; stop before committing
#   bash scripts/integrate.sh --commit <branch>       # ... then commit the merge (core + addons)
#
# Run it from the main checkout, on main, with a clean tree. Generated files
# (.gitattributes: merge=generated) never conflict: git keeps main's copy and this
# script rebuilds them from the merged sources, so they come out as if one session had
# done all the work. The shared JSON sources (merge=keyed: sentences, referents, words,
# the draft notes and gallery) merge record by record, so two branches' additions don't
# conflict. A conflict anywhere else is a real one: the script stops and names
# the files; resolve them, `git add` them, and re-run (the merge stays open meanwhile).
#
# The build runs with audio by default (the audio manifests are generated too; a
# branch that added words needs new clips). --no-audio skips it, and the manifests then
# stay as main had them.
#
# Pushing and deploying stay separate steps, the user's call as always. An agent that
# commits sets INTEGRATE_TRAILER (e.g. its Co-Authored-By line) to sign the merge.
set -euo pipefail

commit=0; audio=1; branch=""
for a in "$@"; do
  case "$a" in
    --commit) commit=1 ;;
    --no-audio) audio=0 ;;
    -*) echo "unknown flag $a" >&2; exit 2 ;;
    *) branch=$a ;;
  esac
done
[[ -n "$branch" ]] || { sed -n '2,5p' "$0" | sed 's/^# \{0,1\}//'; exit 2; }

ROOT="$(git -C "$(dirname "$0")/.." rev-parse --show-toplevel)"
cd "$ROOT"
[[ "$(git worktree list --porcelain | awk 'NR==1{print $2}')" == "$ROOT" ]] || { echo "run this from the main checkout, not a worktree" >&2; exit 1; }
[[ "$(git branch --show-current)" == main ]] || { echo "not on main" >&2; exit 1; }
for drv in generated keyed; do
  git config "merge.$drv.driver" >/dev/null || { echo "merge driver $drv missing: run bash scripts/dev-setup.sh (or see .gitattributes)" >&2; exit 1; }
done

has_addons=0
[[ -d addons/.git ]] && git -C addons rev-parse -q --verify "refs/heads/$branch" >/dev/null && has_addons=1

merging() { git -C "$1" rev-parse -q --verify MERGE_HEAD >/dev/null; }

start_merge() {   # $1 = repo dir
  local dir=$1
  if merging "$dir"; then
    [[ "$(git -C "$dir" rev-parse MERGE_HEAD)" == "$(git -C "$dir" rev-parse "$branch")" ]] \
      || { echo "$dir: a different merge is in progress" >&2; exit 1; }
    return 0   # resuming after hand-resolved conflicts
  fi
  [[ -z "$(git -C "$dir" status --porcelain --untracked-files=no)" ]] || { echo "$dir: tree not clean" >&2; exit 1; }
  git -C "$dir" merge --no-ff --no-commit "$branch" >/dev/null 2>&1 || true
}

start_merge .
[[ $has_addons == 1 ]] && start_merge addons

conflicts=$( { git diff --name-only --diff-filter=U; [[ $has_addons == 1 ]] && git -C addons diff --name-only --diff-filter=U | sed 's|^|addons/|'; } || true)
if [[ -n "$conflicts" ]]; then
  echo "real conflicts (not generated files) — resolve, git add, then re-run:" >&2
  echo "$conflicts" | sed 's/^/  /' >&2
  exit 1
fi
merging . || { echo "nothing to merge: main already has $branch"; exit 0; }

# The clips' SVGs are generated into shared/referents/ (shared by every worktree) and
# their entries into data/referents.json: a plan with changes means a branch forgot
# `clips.py --apply`, or two branches' entries need re-syncing.
plan=$(python3 data/clips.py)
if grep -q '^  ' <<<"$plan"; then
  echo "note: data/clips.py planned referents.json changes after the merge; applying them:"
  grep '^  ' <<<"$plan"
  python3 data/clips.py --apply >/dev/null
fi

build_args=(); [[ $audio == 0 ]] && build_args+=(--no-audio)
python3 data/build.py "${build_args[@]}" | tail -n 3
python3 data/check-source.py >/dev/null || { echo "gate failed after the merge — fix before committing" >&2; exit 1; }

echo ""
echo "merged $branch (uncommitted):"
git status --short | sed 's/^/  /'
if git status --porcelain | grep -q '^??'; then
  echo "  (?? = untracked: a build output new on this merge is not staged by --commit; add it by hand)"
fi
[[ $has_addons == 1 ]] && git -C addons status --short --untracked-files=no | sed 's/^/  addons\//'

if [[ $commit == 1 ]]; then
  # stage only what the merge or the rebuild touched, tracked paths only
  git add -u
  git commit -q -m "Merge branch '$branch'" ${INTEGRATE_TRAILER:+-m "$INTEGRATE_TRAILER"} && echo "committed $(git log --oneline -1)"
  if [[ $has_addons == 1 ]] && merging addons; then
    git -C addons add -u
    git -C addons commit -q -m "Merge branch '$branch'" ${INTEGRATE_TRAILER:+-m "$INTEGRATE_TRAILER"} && echo "addons committed $(git -C addons log --oneline -1)"
  fi
else
  echo ""
  echo "review, then: bash scripts/integrate.sh --commit $branch"
fi

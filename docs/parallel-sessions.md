# Parallel sessions: setup checklist

Several Claude sessions work on **one project at once**, each on its own branch and git
worktree. One session in the main checkout is the integrator: it merges the branches,
and the user pushes and deploys once for the lot. lang-pages is the reference
implementation (first run: 2026-11-17, five branches, no real conflicts; the board item
`lang-pages-kangxi/parallel-run-1.md` has the log). This page is the checklist for
setting it up here again or in another project.

## When it pays

- The work splits into **scopes that write separate records**: different radicals,
  different exam papers, different subjects. If two sessions would edit the same
  function or the same record, it doesn't split; do it in one session.
- There is enough of it to repay the setup: a brief, merge drivers, an integrator.
- For an evening with goals spread across several projects, one session per project is
  still the simpler choice.

## Checklist

### 1. Worktrees: `scripts/worktree.sh`

- [ ] `new <name>`: a worktree at `.claude/worktrees/<name>` (gitignored) on a branch
      `<name>` cut from main, plus a matching worktree in any nested repo that a build
      writes into (here `addons/`).
- [ ] Link what git doesn't carry, so the worktree builds and serves the same site:
      large asset folders, caches, `node_modules/`, `.venv/`. Symlink folders that hold
      no tracked files. Hard-link files in folders that also hold tracked ones (here the
      audio banks beside their manifests).
- [ ] A free port per worktree for its own dev server, recorded in
      `.claude/worktrees/<name>.port`. The main checkout keeps its usual port.
- [ ] `list` and `rm <name>`. `rm` removes the worktree, deleting the branch only if
      it is merged.

### 2. Merge drivers: `.gitattributes` + `scripts/dev-setup.sh`

- [ ] **Generated files** (committed build outputs): `merge=generated`, with the driver
      set to `true`, so git keeps main's copy and never conflicts. The integrator
      rebuilds them afterwards. Keep the list in step with what the build writes.
- [ ] **Shared sources that every session adds records to** (JSON lists of sentences,
      referents, gallery entries): `merge=keyed`, a driver that merges by record key
      (`scripts/merge-json.py`: objects key by key, arrays by `id` / `file` / `num`).
      Only the same value changed two different ways conflicts.
- [ ] Everything else merges as normal; a conflict there is a real one.
- [ ] `dev-setup.sh` sets both drivers in local git config (they are not versioned).

### 3. Generated output that is *not* in git

- [ ] Find every generated file that lands in a **shared, symlinked** folder (here clip
      SVGs in `shared/referents/`). Two worktrees building the same key overwrite each
      other there. Rule: a session never redraws a built-in key; it adds its own key
      (`morning/sunrise`, not `morning`). Better still, have the check flag it.

### 4. Integrator: `scripts/integrate.sh <branch>`

- [ ] Run from the main checkout on a clean main: merge, rebuild the generated files,
      run the project's check, stop **before** committing. Show the user what landed.
- [ ] `--commit <branch>` commits the merge (core and nested repos), signed with
      `INTEGRATE_TRAILER`.
- [ ] Then stop that worktree's dev server, `worktree.sh rm <name>`, and log it on the
      board. One push and one deploy at the end, on the user's say-so.
- [ ] Merge one branch at a time; each has to be committed before the next can merge.
- [ ] Check what a session hands over before acting on it. In run 1 the photos session
      put duplicate photos down to URL normalising; the real cause was the importer
      naming images by a byte hash.

### 5. Review page: `scripts/review.py` + `tools/review/`

- [ ] It finds the worktrees itself (`git worktree list --porcelain`) and diffs each
      branch against its merge-base with main, so the user never hunts for what
      changed.
- [ ] **The project-specific part:** one diff function per kind of record (here Kangxi
      cards, draft gallery, notes, sentences), keyed by whatever the user reviews by (a
      radical number; in an exam project, a paper and question number).
- [ ] Sessions add the questions with `review.py ask <key> "<q>" -o <option> …`; the
      user picks on the page; the session reads `review.py picks`, applies the picks,
      commits, and logs "ready" on the board.
- [ ] Have it running **before** the sessions start (run 1 built it halfway through).

### 6. Session brief: `docs/session-brief.md`

- [ ] A scope table: session → the items it owns → the files it may write.
- [ ] Where things go (own family file, own records), and the rule for a helper several
      scopes want: it stays in the session's own file, and the integrator moves it to
      shared code afterwards.
- [ ] Rules: commit on its own branch only, staged by explicit path; no push, deploy or
      merge; its own dev server and port; the check passes before each commit.
- [ ] Done when: every item is committed or has a note saying why not; the tree is
      clean; the questions are on the review page; the last message is short.

### 7. Board

- [ ] One item for the run (the plan, the scopes, the landmines), plus a card per unit
      of work. Sessions set `claimed`, add log notes, and tick a card when its work is
      committed; they don't change `state`.

## Porting to another project

The pieces carry over except the review page's diff functions:

| piece | what changes |
|---|---|
| `worktree.sh` | the list of linked folders, the nested repos |
| `.gitattributes`, `dev-setup.sh` | the generated and keyed file lists |
| `merge-json.py` | the record key fields, if they aren't `id` / `file` / `num` |
| `integrate.sh` | the build command and the check |
| `review.py` | one diff per record kind, and the review key |
| `session-brief.md` | the scope table and where-things-go |

For an exam-content project (e.g. problem-instantiation-tool), the natural scopes are
subject × year: math papers in one session, physics and chemistry in another. The risk
is a shared generator or schema both want to change. Settle that in the brief before
starting: one session owns it, or changes go in through the integrator.

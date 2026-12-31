# lang-pages — agent guide

Knowledge-graph language-learning substrate. Read `docs/authoring.md` for the full
batch-ingest runbook and `docs/content-graph-schema.md` for the data model; this file
is the short list of things that are easy to get wrong.

## Source of truth & the build

- **Authored source:** `data/symbols/<glyph>.json` (one per glyph) and `data/words.json`
  (words). *Everything else is GENERATED* — `data/{nodes,edges,bindings}.json`,
  the `characters/` `kangxi/` `strokes/` card decks, and the `audio/` banks.
- **A glyph's parts are its authored `composes` field** — the glyph-level source of
  truth, read straight from the symbol by `build-graph.py`. There is no separate
  decomposition step (and no `decomposition.json`). MMAH is only an *authoring aid*:
  `python3 data/fetch-decomp.py <glyph>` suggests parts to paste into `composes`;
  the human value is authoritative and refines it (合 ← 𠆢 一 口, 広 ← 广 厶).
- **After ANY edit under `data/symbols/` or to `data/words.json`, run
  `python3 data/build.py`** (graph → pages → phonetics → audio (+prune) → check-source).
  `--no-audio` skips edge-tts.
- **The gate is `data/check-source.py`** (build.py runs it last). It must report
  `0 error(s)` before you commit — it validates `composes` (single glyphs, no
  self-loop), dangling parts, and authoring slips that the round-trip proof would
  otherwise pass straight through.

## Adding a frontier glyph vs. a word

- **New glyph:** write `data/symbols/<glyph>.json` (fill `composes` — `python3 data/fetch-decomp.py <glyph>`
  suggests parts), then `python3 shared/hanzi-data/fetch.py <glyph>` for `animated:true`
  stroke data (or `shared/hanzi-data/assemble.py` to lift + place parts for glyphs the
  CDN lacks, e.g. JP shinjitai), then `python3 data/build.py`.
- **Word reusing existing glyphs:** append to `data/words.json`, then `python3 data/build.py`.
- **A batch of words (PD/WK lists):** `python3 data/add-words.py batch.txt --tag pandanese:N`
  (one `surface reading gloss [=slug]` per line; `--jp` for kana readings). It only plans,
  showing rejoin/mint and near referents; review, add `=slug` where a rejoin fits, then
  re-run with `--apply` to write words + tags and build. Glyph cards and radical/character
  tags still go by hand.
  Before minting a `denotes` referent, hunt for an existing one to rejoin (see graph-api below).

## Adding a page

- **Every page gets an entry in `data/pages.json`** (private ones under /class/ /wk/ /pd/
  go in `addons/lessons/web/pages.json` instead, never the public list) and the tag
  `<script src="/shared/nav.js" defer></script>` in its head. The top bar, breadcrumb,
  group pages and landing page are all built from that list; `data/check-pages.py` (a
  build step) fails on a page with no entry. English is hidden by default site-wide
  (`body.hide-en`): put English in `.en` elements, with Chinese beside it.

## Git

- **Stage explicit paths only — never `git add -A`.** Commit generated outputs *together
  with* the source that produced them (deploy is build-free).
- **Audio bank clips are NOT in git** (`audio/{cn,jp,kana,sent}/*.mp3` is gitignored —
  gen-audio's local cache); commit only the banks' `manifest.json`. They ship via
  **`bash scripts/deploy.sh`** (box pull + audio rsync) — the deploy command, not a bare
  `git pull`. Lesson-dir audio (`xi-zhuang/audio/` …) stays tracked.
- **Referent images are NOT in git either** (`shared/referents/` is gitignored); commit
  `data/referents.json`, which lists them. deploy.sh rsyncs the folder;
  `python3 data/referent-dupes.py` checks the folder against the list. How pictures get in
  (pick pages, clips, folds): `docs/referent-pipeline.md`. A new pick page is a
  `draft/<name>/pick.json` + shell, never a copy of the script.
- **`addons/` is a second repo** (private `WDMarais/lang-pages-addons`, gitignored here).
  A build rewrites its `*/web/deck.json` — check `git -C addons status` too, and commit
  there alongside the core commit. Deploy pulls both checkouts.
- **Commits and pushes are the user's explicit call, every time.** Force-push only when
  asked, and prefer `--force-with-lease`.

## Local tooling

- **Dev server already runs on :8765** — don't start a duplicate.
- **Parallel sessions:** `bash scripts/worktree.sh new <name>` makes a worktree on branch
  `<name>` (core + addons) with the gitignored assets linked and a free port for its
  own dev server. Merge back from the main checkout with `bash scripts/integrate.sh <name>`:
  build outputs (`.gitattributes` `merge=generated`) never conflict; it rebuilds them and
  runs the gate, and commits only with `--commit`. Needs the merge driver from
  `scripts/dev-setup.sh`. Setup checklist (and porting it): `docs/parallel-sessions.md`.
- **graph-api** (GraphQL over the graph, for rejoin-hunting): `npm --prefix graph-api run seed`
  then `npm --prefix graph-api run start` (:4000). Query `referents(near:"…"){ id label denotedBy{ id glyph } }`
  to find an existing referent before minting. It's a *lagging* projection rebuilt from the
  committed JSON — re-seed after each build. Config in `~/.lang-pages/.env`
  (DB `lang_pages_graph`, psql peer auth). NB: the `postgres` MCP tool points at a *different*
  (Odoo) database, not this one.

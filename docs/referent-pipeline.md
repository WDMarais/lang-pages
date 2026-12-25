# Referent pictures: how an image gets onto a page

The maintainer's runbook for referent images: where they live, the ways in, and what to
run after. What makes a *good* image is in [anchoring.md](anchoring.md) and
[referent-sourcing-brief.md](referent-sourcing-brief.md); this file is the plumbing.

## The store

- **`data/referents.json`** (tracked) is the list: referent slug → `{label, images: [...]}`.
  Each image is `{file, credit, license, source}`, plus optional `caption: {cn, jp, en}`,
  `sentence` ids (data/sentences.json), `bg` (a clip's tile colour) and `lead`.
  - `images[0]` is the picture that stands alone for the referent (graph node, 义 bay).
  - A key with `"page": "<name>"` is page-only (`ctx-*`, `tale-*`, dishes for one lesson):
    build-graph makes no `r:` node for it.
  - Category keys carry `category` / `isa` (see [category-referents.md](category-referents.md), `/kinds/`).
- **`shared/referents/<file>`** holds the bytes: photos as WebP, short edge ≤ 800px
  (`data/imaging.py`), drawn clips as SVG. **Not in git**. `bash scripts/deploy.sh` rsyncs the
  folder, and `python3 data/referent-dupes.py` checks the folder against the list.
- Files are `<slug>-NN.webp` for photos and `<slug>-clip[-variant].svg` for clips.

Licences: PD, CC0, CC BY and CC BY-SA only. Every fetch goes through the guard in
`data/fetch-referent.py`, which refuses anything else and records credit, licence and source.
Commons needs a contact in the User-Agent: pass `WIKIMEDIA_CONTACT=…` inline per command,
never saved in the repo. Requests are serial and spaced (`--delay`, about 2s).

## Which way in

| Situation | Route |
|---|---|
| A page's handful of items (a lesson, a topic page) | **A. Commons pick page** |
| No honest photo, an abstract idea, a contrast pair | **B. Drawn clip** |
| One referent, one known Commons file | **C. Single fetch** |
| The Kangxi 214, item by item with tiers and notes | **D. Draft gallery** |
| A contributor's bulk pack | **E. QC pack** |
| A screen word (暂停, 点赞): the icon is the thing | **F. Deck icon** |

### A. Commons pick page (`shared/pick.js`)

For a set of items on one page. Done for /chong/ and /class/bao-fang/.

1. **Search list.** `data/<name>-photos.json` maps each key to its Commons queries
   (`Category:…` works well, and so do queries in the target language):
   ```json
   {"_note": "what this is for", "_exclude": [], "mapo-tofu": ["Category:Mapo doufu", "麻婆豆腐"]}
   ```
   Use the referent slug as the key where one exists (hunt with graph-api first), or a
   page-only key otherwise.
2. **Search.** Nothing is downloaded yet; this only lists free-licensed hits with thumbnails:
   ```
   WIKIMEDIA_CONTACT=… python3 data/commons-search.py data/<name>-photos.json data/.cache/<name>/candidates.json -n 10 --delay 3
   ```
   `--only key1 key2` redoes some keys and keeps the rest. A thin key needs broader queries.
3. **Pick page.** `draft/<name>/pick.json` lists the items in groups:
   ```json
   {"groups": [{"zh": "菜", "en": "dishes", "items": [["mapo-tofu", "麻婆豆腐", "mapo tofu"]]}]}
   ```
   and `draft/<name>/pick.html` is a copy of `draft/chong/pick.html` with its title,
   heading and `<body data-pick="<name>">` changed. Nothing else is per page.
4. **Pick.** Open http://localhost:8765/draft/<name>/pick.html. Tap a photo to take it,
   ★ for the lead, "none fit" plus a note to search again. Picks save themselves to
   `~/.lang-pages/inbox/<name>-picks.json` (dev server route `POST /draft/<name>/picks`)
   and to the browser.
5. **Fold.** The lead is fetched first, so on a new key it becomes `images[0]`:
   ```
   python3 data/fold-picks.py ~/.lang-pages/inbox/<name>-picks.json --page <name>          # plan
   WIKIMEDIA_CONTACT=… python3 data/fold-picks.py ~/.lang-pages/inbox/<name>-picks.json --page <name> --apply
   ```
   Re-running skips files already on the key. Keys that aren't graph referents get `"page"`.
6. **Use and check.** See [After any fold](#after-any-fold).

`/draft/jie-mian/` predates this page. It has its own `pick.js` (one photo per sentence plus
ok / redo / skip on drawn pictures) and saves through the same route.

### B. Drawn clip (`data/clips.py`)

House-style flat SVG, credited "lang-pages", CC0. Use it for what no photo shows honestly
(吵 vs 安静, 最低消费, room sizes), for contrast pairs, and for an anchor that must not carry
English text. Clips are Python in `data/clips.py`, grouped into families in
`data/clip-families/*.py` (`restaurant.py`, `scenes.py`, `motion.py`, `oneoff.py`), which
share helpers such as `person()`, `seat()` and `text()`. A family adds
`CLIPS["<slug>/<variant>"]` and `CAPTIONS` (`{cn, jp, en}`).
```
python3 data/clips.py            # write the SVGs, show the referents.json changes
python3 data/clips.py --apply    # … and write data/referents.json
```

### C. Single fetch (`data/fetch-referent.py`)

One referent at a time, by search or by an exact file:
```
WIKIMEDIA_CONTACT=… python3 data/fetch-referent.py <slug> "<search query>" [-n N]
WIKIMEDIA_CONTACT=… python3 data/fetch-referent.py menu "File:Some menu.jpg" --title --caption "菜单|メニュー|a menu"
```

### D. Draft gallery (`shared/gallery.js`, Kangxi and the atoms decks)

For the Kangxi 214: candidates already downloaded, each sorted into a tier (keep /
sentence / pool / drop) with a ★ lead, captions per language and private notes, at
/draft/kangxi/<n>/ (edit mode: ✎ or E). The same script serves /draft/atoms/{ru,ar}/,
which are local only (not licence-checked).
```
python3 data/kangxi-import.py --apply            # the pack + Commons top-ups → draft/kangxi/gallery.json
python3 data/draft-notes.py show                 # the inbox save vs draft/kangxi/notes.json
python3 data/draft-notes.py merge                # … written into notes.json
python3 data/fold.py 25 131 186 [--apply]        # keeps → referents.json, ★ first, then build
```
Top up a thin radical with `data/commons-candidates.py <n> "<query>"`. Its hits land in
the pool. `data/qc-sheet.py` prints contact sheets for the `candidate-tiering` skill.

### E. QC pack (contributor batches)

Contributors use the `/author/` imagery linker ([referent-sourcing-brief.md](referent-sourcing-brief.md))
and export a submission JSON; non-technical ones can write `data/referents-inbox.toml`
instead (`data/referents-from-toml.py`).
```
python3 data/qc-pack.py add SUBMISSION.json --fetch     # into the pack (data/.cache/qc/)
python3 data/qc-viewer.py                               # one HTML page: keep / reject, export
python3 data/referents-from-qc.py qc-decisions.json [--apply]
```
`data/commons-submission.py` turns our own Commons finds into a submission, so they go
through the same viewer.

### F. Deck icon (`scripts/icon-park.mjs`)

For a word whose referent is something on a screen, the icon is what you see, so it is
the picture. Not a referent image: it lives with the deck. Give the deck item an `icon`
(an IconPark name; search `node_modules/@icon-park/svg/icons.json`, which has Chinese titles
and tags), run `node scripts/icon-park.mjs` (renders into `shared/icons/park/`, committed,
Apache-2.0, LICENSE alongside), then `python3 data/build-word-deck.py`. The icon leads the
card's photos. Review sheet: /draft/jie-mian/icons.html. Leave brand marks out (no
`weixin-*`): 小程序 has no generic icon, so it has none.

## After any fold

1. `python3 data/build.py` (`--no-audio` is fine). The gate must show `0 error(s)`.
2. `python3 data/referent-dupes.py`: the same bytes under two keys is reported, and is
   fine when deliberate (a dinner box with both dishes on it).
3. **Captions.** A photo's sentence (literal about the picture, each language its own) goes
   in with `data/captions.py BATCH [--apply]`.
4. **On the page**, refer to the file by path (`/shared/referents/<file>`, root-absolute
   so a page under /class/ works too). A page that shows Commons photos lists their credits:
   /class/bao-fang/ builds its list from `/data/referents.json`, every used file that has a
   `source` (clips have none, so they're left out).
5. Commit `data/referents.json` (and `data/nodes.json`, which the build rewrites). The
   images go out with `bash scripts/deploy.sh`.

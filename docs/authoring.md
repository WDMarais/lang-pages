# Authoring & Batch-Ingest Runbook

How content gets into lang-pages: what you hand-author, which scripts project it
into the graph and the pages, and in what order. Companion to
[content-graph-schema.md](content-graph-schema.md) (the *shape* of the data);
this doc is the *process*.

> Status: **validated by one real ingest (2026-07-08)** — the 止/川/子/人口/丆 batch
> was run end to end and the steps corrected against what actually happened. All
> **⟨verify-on-ingest⟩** markers are now resolved. See *Known debt* at the bottom.

---

## The stance

`data/symbols/<glyph>.json` is the **single source of truth**. Everything else —
the page card files, the content graph, the audio — is a **projection** of it, and
is *generated* (but kept committed, so deploy stays build-free — except the audio
banks' clips, a gitignored local cache that `scripts/deploy.sh` rsyncs). You never
hand-edit a generated file; you edit a symbol (or a curated side-input) and re-run
the projection.

```
                                     ┌─▶ build-graph.py ─▶ data/{nodes,bindings,edges}.json   (+ round-trip proof)
 data/symbols/*.json  ──────────────┤
   (+ _spine.json order)            └─▶ build-pages.py ─▶ strokes/  characters/  kangxi/  kinds/  *.json
                                                            │
 side-inputs (hand-curated):                                └─ pages render these + shared/*.js
   data/words.json              (word tier: 七つ ← 七)
   data/composition-roles.json  (edge roles: 打 ← 丁 phonetic)   ─▶ consumed by build-graph
   data/kangxi.json             (214-radical reference spine)    ─▶ consumed by build-pages
   data/referents.json          (referent → images; `isa` kinds) ─▶ consumed by build-graph + build-pages
                                 (a kind: `isa: ["box"]` + plain-text `word` → /kinds/box/)

 fetched (do NOT hand-edit):
   shared/referents/*           ◀─ fetch-referent.py, referents-from-qc.py   (not in git: deploy.sh rsyncs)
   audio/{cn,jp,kana}/*.mp3     ◀─ gen-audio.py       (edge-tts; content-keyed banks)
```

---

## The symbol file (source of truth)

`data/symbols/<glyph>.json` — one per glyph. Shape (from `大`, a Kangxi radical):

| field | req | notes |
|---|---|---|
| `glyph` | ✓ | the character; also the filename — **the** symbol identity |
| `cp` | ✓ | codepoint, `"U+5927"` |
| `class` | ✓ | `stroke` \| `comp` \| `char` — drives page membership |
| `kangxi` | – | Kangxi radical number (present → shows on `/kangxi/`) |
| `form` | ✓ | `{ "animated": bool, "image": str }` — `animated` = has stroke-order animation (a `shared/hanzi-data/<glyph>.json`, native *or* lifted) |
| `composes` | – | the glyph's parts — **the source of truth** for `composes` edges, read straight by `build-graph.py` (合 ← 𠆢 一 口). A part with no symbol becomes a frontier node. Omit for atomic glyphs. `python3 data/fetch-decomp.py <glyph>` suggests parts from MMAH to seed it. |
| `readings` | ✓ | `{ cn: {...}, jp: {...} }`, each `{ name, reading, gloss, extra?, appearsIn? }` |
| `readings.*.appearsIn` | – | `{ char, reading, gloss }` — the "example" link; becomes a reverse `composes` edge |
| `form_only` | – | CN-first stub (glyph + reading + strokes, no JP yet). Shows only on `/kangxi/`. |

**Course tags (WK/PD) are not in the symbol file.** Each course is an **add-on**,
`addons/<name>/`, found by `data/addons.py` (contract in its docstring: `ORDER`,
`PROGRAM`, `TIERS`, `overlay()`, optional `check()`). The core imports no add-on by
name: `addons/` is its own **private repo** (`WDMarais/lang-pages-addons`), cloned
into the core checkout and gitignored by it. Without it the core builds the same public
site. A build that changes a deck (or an overlay edit) is committed **in that repo**,
next to whatever core commit caused it; deploy pulls both checkouts.
**The public pages and graph never carry course fields**, add-ons present or not:
`to_card` overlays tiers only when handed them. nginx 404s `/addons/`.
An add-on that sets `DECK` gets a level-grouped deck (its glyph cards + each level's
vocab, its own tier fields only) written there by `build-pages`; its `web/index.html`
renders it through `cards3.js`, adding its column from `web/column.js` via
`registerColumn` (icons + meaning/mnemonic coding: `shared/course.{js,css}`). Those pages
are served at `/wk/` and `/pd/` behind the owner-only login (`/etc/nginx/.htpasswd-private`,
separate from `/author/`'s) — local preview: `/addons/wanikani/web/` on the dev server.

- **WaniKani is derived, not authored.** `addons/wanikani/manifest.json` is WK's own
  subject list (pulled by `python3 addons/wanikani/fetch.py --refresh`); `addon.overlay`
  tags every glyph/word whose characters match a WK radical/kanji/vocab, at WK's
  per-role level. **Don't hand-tag a WK ingest** — if WK teaches it, the tag appears.
  `addons/wanikani/links.json` holds only our judgments: which glyph a WK item stands for when
  the characters differ (`"八": {"radical": "ハ"}`, `"与": {"radical": "#beggar"}` for an
  image-only radical), and a radical's `kind` override, `icon`, `altglyph`. `kind`
  defaults to `meaning` iff the radical's WK name equals its kanji's WK meaning.
- **Pandanese is authored** in `addons/pandanese/tags.json` (PD has no API). Overlay shape:

```jsonc
{ "program": "pandanese",
  "glyphs": { "八": [ { "lang": "cn", "role": "radical", "name": "eight", "kind": "meaning", "level": 1 } ] },
  "words":  { "全力@cn": { "kind": "vocab", "level": 5 } } }   // key = surface@audience
```

Entries omit `source` (the file says it); `symbols_io.load_symbols` / `load_words`
merge them back, so every consumer still sees `sym["programs"]` / `word["program"]`.
`check-source` rejects a `programs`/`program` field left in a symbol or word, a PD
overlay key that names no glyph or word, a WK link to a missing glyph or WK item, and
any symbol/word text (an `extra` note, say) matching an add-on's `MENTIONS` pattern —
a course's name for a glyph goes in its overlay, never in the public prose.
Each add-on's `TIERS` rows say how its entries flatten onto its own deck's cards
(`symbols_io.PROGRAM_TIERS` is just their concatenation, for the gate). Current tiers:

| source | role | lang | card field | fields |
|---|---|---|---|---|
| wanikani | radical | jp | `wk` | name, level, kind (`meaning`\|`mnemonic`), glyph→altglyph, icon |
| wanikani | kanji | jp | `kanji` | name, readings, on, kun, level |
| pandanese | radical | cn | `pd` | name, level, kind, icon |
| pandanese | character | cn | `pdc` | name, kind, level |

Adding a new tier (e.g. WK vocab) is **one row** in the add-on's `TIERS`, plus its
rendering in that add-on's `web/column.js`.

**Editorial order** lives in `data/symbols/_spine.json` (`{"order": [...]}`). Files
missing from the spine are appended sorted (nothing is silently dropped), but add
new glyphs to the spine to control where they land.

---

## Batch ingest — the steps

Batches arrive as a **terse, shotgun prompt**, not as files — a mixed list with
inline hints and deliberate uncertainty. That underspecification is expected; part
of the exercise is finding where a terse prompt is sufficient and where it needs
tightening, so keep this example realistic rather than idealized. A representative
batch:

> *"Ingest this batch: 止 (stop; radical — meaning or mnemonic?); 川 (river; confirm
> the reading); 子 (child; readings shi/su only); 人口 (population — a word); 丆 (leaf);
> also add an I-beam image for the existing 工 card."*

So the real first move is **route + resolve**, before any file is written:

- **Triage first** → `python3 data/triage.py <items…>` (or pipe a pasted list on
  stdin). Read-only: per glyph it prints CARD / FRONTIER / NEW, existing program tags,
  composes (or the MMAH suggestion, with each part's status), referent, words using it
  and stroke-data availability (local, else a hanzi-writer CDN probe); per word it
  shows existing entries and each glyph's status. Useful when a program UI only shows
  a few items at a time: triage each page as it's pasted, ingest every ~20.
- **Route** each item to its bucket — a *glyph* card (`symbols/`), a *word*
  (`words.json`, e.g. 人口), a *referent/asset* task (工's image), or an *edit to an
  existing* glyph (工 — and check whether 川/子 are already carded). One prompt
  routinely spans all four.
- **Resolve** the underspecified bits — decide the radical's `kind: meaning|mnemonic`,
  confirm the ?-marked reading (川), honour constraints (子 readings-subset) — and
  **surface the assumptions back** ("took 止 as meaning; 川 already carded, patched
  the JP layer only"). Fill in what's *readily in reach* from the glyph itself (子's
  kun こ alongside the batch's シ・ス; 止's on/kun) but **omit** metadata that needs a
  course lookup (WK `level`) rather than fabricate it — the registry skips an absent
  `level` cleanly, so an under-filled program is honest, not broken.
- **Derive** the mechanical fields the prompt omits — `cp`, `kangxi` number,
  `composes` (`python3 data/fetch-decomp.py <glyph>` suggests parts from MMAH).

Then, per routed item:

1. **Write the symbol files.** One `data/symbols/<glyph>.json` per glyph (schema
   above). Add each new glyph to `data/symbols/_spine.json` in editorial position.
   - **Stroke data for `animated:true` glyphs.** The animation loads
     `shared/hanzi-data/<glyph>.json`; if it isn't already committed, fetch it:
     `python3 shared/hanzi-data/fetch.py <glyph>`. For a component NOT in the base
     dataset (丆, katakana-shaped parts), *lift* its strokes out of a character that
     contains it — and that source char is usually also its `appearsIn`, so one
     char gives you both: `python3 shared/hanzi-data/fetch.py --lift 午:0,1 --as 𠂉`.
     A component with no available source stays `animated:false` (a valid stub) until a
     char using it is carded.
   - **JP readings for a new character** come from KANJIDIC2, not from you: run
     `python3 data/fetch-kanjidic.py` (it re-extracts every char into
     `data/kanjidic.json`; the gate warns about a char with no entry). Those 音/訓 are
     what `/jp/` shows; the symbol's own `jp.reading` stays the one reading the card voices.

2. **Curate side-inputs as needed:**
   - new **words** → `data/words.json`, via **`python3 data/add-words.py`**: one
     `surface reading gloss [=slug]` line per word (or `太太(tai4tai wife)`; tone-numbered
     pinyin is converted). It plans by default: rejoin vs mint per word, with near
     referents (same sense, a later sense's slug, same surface in the other language,
     shared gloss words) so a better rejoin can be named with `=slug` and re-run.
     `--tag pandanese:7` adds the course tag, `--jp` takes kana readings, `--apply`
     writes and builds. Existing words are skipped and only gain a missing tag.
   - **PD tags** (tiers, word `program`) → `addons/pandanese/tags.json`, never the
     symbol or word file. **WK tags need nothing** — they derive from the manifest; only
     a mismatched character, image-only radical, or radical `kind`/`icon` goes in
     `addons/wanikani/links.json`
   - **component roles** (semantic/phonetic/form) → `data/composition-roles.json`
     (keyed `char → comp → role`; incremental — untyped is fine)
   - new Kangxi radicals must exist in `data/kangxi.json`'s 214 spine (usually already there)

3. **Author `composes`** (in the symbol file, step 1). This IS the edge source —
   list the glyph's immediate parts. `python3 data/fetch-decomp.py <glyph>` prints
   MMAH's suggestion to seed it; the authored value is authoritative and overrides
   MMAH's floor cases — parts it truncates to `？` (八 ← 丿 ㇏), glyphs not in the
   dataset (丆 ← 一 丿, JP shinjitai 広 ← 广 厶), or a pedagogically better split
   (合 ← 𠆢 一 口 vs MMAH's 亼 口). A part with no symbol becomes a frontier node.

4. **Fetch referent images** (optional, multipass) →
   `python3 data/fetch-referent.py <slug> "<query>" -n N`
   Needs `export WIKIMEDIA_CONTACT="you@example.com"`. Registers into
   `data/referents.json`, images into `shared/referents/`.

5. **Build the graph** → `python3 data/build-graph.py`
   Emits `data/{nodes,bindings,edges}.json`. Must print `round-trip … ✓` for every
   page and zero `⚠ composition-roles` warnings.

6. **Build the pages** → `python3 data/build-pages.py`
   Emits `strokes/strokes.json`, `characters/characters.json`, `kangxi/kangxi.json`.
   Emit/parse assertions guard validity.

7. **Generate audio** → `python3 data/gen-audio.py all` (or a specific module)
   Needs `uv tool install edge-tts`. `--dry-run` to preview. `data/build.py` runs it
   with `--prune`, deleting bank clips no card references any more (lesson dirs are
   never pruned). `build.py` also runs `build-phonetics.py` first, which regenerates
   the /zhuyin/ syllable bank (`zhuyin/data.json`). Sourced from the symbol
   set (load_symbols → to_card), not page files. All glyph audio is **content-keyed by
   sound** in site-level banks — `/audio/cn/<pinyin+tone>.mp3` (+ multi-syllable stroke
   names like `shugou`) and `/audio/jp/<romaji>.mp3` — voiced once and shared by every
   glyph that reads it. build-pages stamps `cnAudioKey`/`jpAudioKey` on each card and
   cards3.js resolves the bank path (`cnSrc`/`jpSrc`); there are no per-page audio
   buckets. Keys come from one place: `symbols_io.card_audio_keys` (CN `phonetics.cn_key`,
   JP `phonetics_jp.kana_key`).

8. **Sanity-check locally** → serve the root (`python3 -m http.server`) and open the
   affected pages + `/graph/`.

9. **Commit** the symbol files, side-inputs, *and* the regenerated outputs together
   (generated files are committed so deploy is build-free). Audio bank clips are the
   exception — commit their `manifest.json`, not the `.mp3`s; `scripts/deploy.sh`
   ships those.

**Ordering (resolved by an ingest run).** Every step is strictly downstream of the
symbols — `build-graph` reads `load_symbols()` directly (parts included, via each
symbol's `composes`), not the page files build-pages writes — so the order is linear
with no back-edge: symbols → graph → pages → phonetics → audio. Each step is idempotent
(deterministic output over the same inputs), so a **partial batch plus a re-run is
safe**: prefer shipping 70% now and taking another pass over blocking on 100%.

---

## Mechanical helpers & guarantees

These are the self-checks that make a batch safe to trust:

- **Round-trip proof** (`build-graph.py`) — regenerates each source card from the
  graph and asserts structural equality. Proves cards are a faithful projection.
- **Emit/parse assertions** (`build-pages.py`) — the hand-formatted card files are
  re-parsed and compared to the projection before writing.
- **Role-overlay validation** (`build-graph.py`) — warns on unknown role values and
  on `composition-roles.json` entries that hit no real edge (typo catch).
- **`PROGRAM_TIERS`** (`symbols_io.py`) — one registry drives card-flatten,
  graph-nest, and page-emit for every course tier.
- **`fetch-decomp.py`** — MMAH decomposition *suggester* (authoring aid, not a build
  step): prints parts to seed a new glyph's `composes`. The authored `composes` is the
  source of truth, so it overrides MMAH's stroke-floor blind spots (八 ← 丿 ㇏).
- **`fetch-kanjidic.py`** — extracts our characters' on/kun from KANJIDIC2 (EDRDG,
  CC BY-SA 4.0; full file cached in `data/.cache/`) into the committed
  `data/kanjidic.json`, which build-graph stamps onto JP bindings as `yomi`.
- **`fetch-refs.py`** — reference lenses for analysis passes: extracts our glyphs'
  entries from 說文解字 (Wikisource), Wiktionary (kaikki.org), Unihan, and GF 0011-2009's
  201 modern radicals into the committed `data/refs/*.json` (raw downloads cached in
  `data/.cache/refs/`). Nothing builds from them; **`refs-report.py`** lines our Kangxi
  meanings up against them for a human to judge. Check a sense against these before
  trusting recall or a traditional English label (豸 is not "badger").
- **`triage.py`** — read-only batch triage: where each pasted item already stands
  (card/frontier/new glyph, existing word) before anything is written.
- **`add-words.py`** — the word half of an ingest: plan, rejoin-hunt, write the words
  and their course tags, build. Glyph cards and glyph tags stay by hand (step 1).

---

## Rules of thumb

- **Never hand-edit a generated file**: `data/{nodes,bindings,edges}.json`,
  `strokes/strokes.json`, `characters/characters.json`, `kangxi/kangxi.json`.
  Edit a symbol or a curated side-input and re-run.
- **Functional roles** go in `composition-roles.json` (curated, WHAT each part does);
  **structural parts** are the symbol's authored `composes` (WHICH parts) — separate
  concerns, separate places, overlaid onto the same edges by `build-graph`.
- **Page membership is a rule, not a stored field** — see the `on_*` predicates in
  `symbols_io.py`. A glyph can project onto multiple pages (大 is both a character and
  a Kangxi radical).

---

## Known debt / consolidation candidates

Surfaced while tracing; not yet fixed. Ranked roughly by bite:

1. **~~`fetch-decomp` reads retired `radicals/radicals.json`~~ — FIXED.**
   `needed_glyphs()` now reads `load_symbols()` directly, so the script no longer
   crashes on run, the step-3/6 circularity is gone, and the stale decomposition
   (55 → 227 glyphs) is restored. Still open: `gen-audio.py`'s `radicals` job reads
   the *same* retired file (its audio bucket) — folds into candidate #2.
2. **~~`source` / audio bucket vs page mismatch~~ — audio halves FIXED.** gen-audio's
   `radicals` job crashed on the retired `radicals/radicals.json`; it now projects the
   non-stroke glyph set from the symbols (like fetch-decomp) into `radicals/audio/`.
   `/characters/` was silent (no `audioBase`, empty `audio/`); both it and `/kangxi/`
   now share `radicals/audio/` via a page-level `data-audio-base` in cards3.js.
   Revealed a real gap: ~364 `form_only` Kangxi-radical clips that never existed (the
   crash masked them) — run `gen-audio radicals` to fill. Residual: `radicals/` is now
   a deliberate shared asset bucket whose name is historical, and build-graph still
   tags nodes `source: radicals|strokes` — a naming pass for another day.
3. **No orchestration.** A batch is 5 manual script runs in a specific order. A
   `data/build.py` (or Makefile) chaining decomp → graph → pages → audio would make a
   batch one command and encode the ordering.
4. **Landing page is hand-maintained** (`index.html`). The module grid is fully
   hardcoded and mixes real substrate pages (strokes/kangxi/characters), standalone
   decks (yan-se, xi-zhuang — a *separate* content system, not symbol-projected), and
   dev/demo pages (`/ui/…`). Candidate: a small module manifest both the landing page
   and README derive from.
5. **`composes` field on symbols is vestigial** — sparsely authored and not the edge
   source. Either make it authoritative (feed the graph) or drop it.
6. **~~Card scaffolder~~ — DONE.** `python3 data/scaffold.py <glyph>… [--fetch]`
   writes a stub with `cp`, `kangxi` #, `class` and `form.animated` derived (and `--fetch`
   pulls HanziWriter data), leaving a literal `TODO` on every judgment field —
   readings, glosses, program `kind`. It deliberately does **not** guess content: a
   stub that invents a reading is worse than no stub. Run it, fill the TODOs, then
   take the normal path from step 3. Still hand-work: `class` defaults to `char`
   (carrying a Kangxi number doesn't settle it — 口 is a char, 亠 is a comp), and
   the `_spine.json` editorial position.
7. **Referent (shared) vs glyph-specific images.** `referents.json` is meaning-homed
   — one asset per gloss, shared by every glyph that denotes it. The test for where an
   image lives is NOT shape-vs-meaning but **generalization**: *would it make sense on
   a different glyph with the same gloss?* A fire photo serves any glyph meaning "fire"
   (火/灯/炎) → referent-homed. An I-beam fits 工 on both shape *and* concept, but only
   工 — it wouldn't serve 劳/工作 → glyph-homed (a mnemonic slot, see #8), else it
   leaks to every work-glyph. Pictographs (火, 山, 木) are the easy case where origin,
   shape, and meaning coincide; shape re-readings like 工's I-beam are the trap — apt,
   but glyph-specific. Decide and document the split before it gets conflated.
8. **No first-class "substantive mnemonic" slot.** Today "mnemonic" means only the
   WK/PD `program.kind: mnemonic` cue — program-scoped, negatively-valenced (a
   *warning* that a course's radical name is shape-only and doesn't transfer to the
   real meaning; red/dashed + line-icon). There's no glyph-homed, program-independent
   slot for a *positive*, curated aid that resonates substantively with form+meaning
   without being the definitional referent (I-beam↔工). `form.image` exists but is
   unused (0 cards). Candidate: a glyph-level `mnemonic` block (image and/or note) —
   the de-proprietized generalization of the WK/PD idea, marked **non-definitional**
   like `kind: mnemonic` already is (transfers recall, not semantic authority).
   Distinct from the referent (#7, shared + definitional) and the program cue
   (proprietary); optionally graded by substantiveness (I-beam vs arbitrary shock).

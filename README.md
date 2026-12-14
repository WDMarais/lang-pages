# 中文学习 · lang-pages

A self-study Chinese reference and study substrate — a static, build-less site
that models the writing system as a clean, reusable content graph and projects it
into several browseable learning modules.

The primary target is **Mandarin / simplified Chinese**. Han script is modeled as
one neutral graph, with per-language *bindings* layered on top; Japanese appears
only as a secondary comparison layer on the foundational character cards.

## Goals

Four goals it serves at once — two outcomes, two about the craft:

- **Study aid.** Content is shaped to feed spaced-repetition study, not just to be read.
- **A clean content graph as the core artifact.** The structured, reusable data layer
  is a first-class goal in itself, not merely scaffolding for the pages. Views are
  disposable; the graph is not.
- **Faithful rendering.** High-quality stroke-order animation and audio — *leased*
  from existing projects (HanziWriter / Make-Me-a-Hanzi stroke data, edge-tts voices)
  rather than rebuilt. Own the curated structure; borrow the rendering-grade assets.
- **Practical payoff.** Foundational character work sits alongside situational,
  domain-specific vocabulary (colours, tailoring, scenes) aimed at real use.

## Modules

Foundational:

- **笔画 · strokes/** — the basic strokes, Chinese and Japanese side by side, with
  stroke-order animation and audio.
- **部首 · kangxi/** — the 214 Kangxi radicals, each with free-licensed photos of
  what it stands for and its own page (/kangxi/<n>/), plus a small annex of non-Kangxi components.
- **单字 · characters/** — standalone and composite characters, same comparison card.
- **字形图 · graph/** — a current-glyph-centered local-graph view over the data
  layer (a compact tier ladder + a radial ego graph). The browse/lookup consumer
  of the content graph.

Situational vocabulary:

- **颜色 · yan-se/** — colour swatches with the 浅/深 modifier pattern.
- **西装定制 · xi-zhuang/** — fabric-market vocabulary (choosing fabric, measurement,
  alterations).
- **场景 · ui/scene-*.html** — shape × size × colour pickers that assemble compound
  descriptive phrases.

Reference:

- **组件库 · ui/** — design tokens, vocab cards, and interactive components.

## Data model

The canonical layer is a small content graph under `data/`:

- `nodes.json` — glyph / referent / frontier nodes (neutral Han script + meanings).
- `edges.json` — `composes` (part → whole) and `denotes` (glyph → meaning) edges.
- `bindings.json` — per-language surface data (`@cn`, `@jp`): name, readings, gloss,
  `appearsIn`, and (JP) the KANJIDIC2 on/kun `yomi`.

All of it is **generated** from the authored source — one file per glyph in
`data/symbols/` plus `data/words.json`. The card files (`kangxi/kangxi.json`,
`characters/characters.json`, `strokes/strokes.json`) are projections of the same
symbols; `data/build-graph.py` round-trips the graph back to them to prove the two
stay in sync. This graph is designed to be
consumed directly by external SRS/graph tooling, not just this site's UI.

## Rendering

Shared, dependency-light front end under `shared/`:

- `base.js` — page chrome, audio playback, and a small escaping `html`` `` tagged
  template (the whole templating layer; escapes interpolated data by default).
- `cards3.js` / `cards3.css` — the 中文 · 日本語 comparison-card renderer, with a
  `registerColumn` hook for extra columns.
- `hanzi-data/` — self-hosted per-character stroke data (outlines + medians);
  `vendor/hanzi-writer.min.js` animates it via clip-path + `stroke-dashoffset`.

## Data tooling (`data/`)

- `build.py` — the one-command build: graph → pages → phonetics → audio →
  `check-source.py` (the gate). Run it after any edit to the authored source.
- `fetch-decomp.py` — suggests a glyph's parts from a locally cached
  Make-Me-a-Hanzi dictionary (an authoring aid; the authored `composes` wins).
- `fetch-kanjidic.py` — extracts our characters' JP on/kun readings from KANJIDIC2.
- `fetch-refs.py` / `refs-report.py` — reference sources (說文解字, Wiktionary, Unihan,
  GF 0011-2009) for checking senses; read by people, not by the build.
- `shared/hanzi-data/fetch.py` — lifts stroke data into `shared/hanzi-data/`.
- Referent pictures (Commons search → pick page → fold into `referents.json`, drawn
  clips, the Kangxi gallery, contributor packs): see
  [docs/referent-pipeline.md](docs/referent-pipeline.md).

The full runbook is `docs/authoring.md`.

## Private course add-ons

Course material (WaniKani, Pandanese) is kept out of the public site entirely. Each
course is an optional add-on under `addons/<name>/` that the build discovers; its
tags reach only its own deck, served behind an owner-only login at `/wk/` and
`/pd/`. Without the add-ons the core builds the same public site.

## Running

Pure static — serve the directory and open it:

```sh
python3 -m http.server 8000
```

Then visit `http://localhost:8000/`.

## License & provenance

- Site code: **MIT** (see `LICENSE`).
- Stroke data (`shared/hanzi-data/*.json`): **Arphic Public License**, derived from
  the Arphic PL UKai font via Make-Me-a-Hanzi. The APL notice travels with the data
  and its copyleft covers the glyph data only — see `shared/hanzi-data/LICENSE.md`.
- HanziWriter (`shared/vendor/hanzi-writer.min.js`): **MIT**.
- JP on/kun readings (`data/kanjidic.json`): extracted from **KANJIDIC2**, © EDRDG,
  **CC BY-SA 4.0**.
- Reference extracts (`data/refs/`): 說文解字 (public domain; Wikisource transcription
  CC BY-SA 4.0), Wiktionary via kaikki.org (**CC BY-SA 4.0**), Unicode Unihan (Unicode
  License v3), GF 0011-2009 radical list via Wikipedia (CC BY-SA 4.0). Each file's
  `_note` carries its attribution.

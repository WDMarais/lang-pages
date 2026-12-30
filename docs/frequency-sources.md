# Frequency sources

How corpus frequencies get into the site, which ones we use, and why. Registry:
`data/freq-sources.json` (authored). Script: `data/fetch-freq.py`. Output:
`data/freq/<id>.json` (generated, committed).

## Principles

1. **Frequency is a lens, not the order.** A frequency list describes one corpus. It
   does not decide what to teach next. Teaching order blends frequency with concreteness,
   component structure and lesson need (concreteness before frequency: giraffe before
   report).
   On /glyph/ a frequency source becomes a *sort* or a *filter*. Stroke order stays the
   default.
2. **Every source says what it measures.** A corpus has a register. Film subtitles
   measure mass-audience talk. News measures news. Each registry entry records
   `corpus`, `why` we include it and its `bias`, so a reader can tell which question
   a rank answers. Two sources side by side say more than either alone. A character
   much more frequent in explanatory text than in subtitles is explanatory vocabulary
   that everyday talk underuses.
3. **Our preferred register is explanatory, idiomatic and culture-specific.** That
   means encyclopedia and Feynman-lecture prose, traditional literature chosen for
   clarity, and the language of this culture's own practices (tea, etiquette,
   culture-specific psychology and assumptions). It does not mean mass-audience
   dialogue. The "cashier problem" has three parts. A list tuned to the most common
   exchanges (cashier, waiter, laundry, app navigation, traffic) teaches:
   - **the least interesting language;**
   - **the most overloaded language.** These exchanges exist almost identically in every
     language. Their words carry many jobs, are easiest to confuse with the same slot
     in another language, and are easiest to forget;
   - **the language you're most primed to handle in your native language anyway.** In
     those situations the learner reaches for their L1, or the other person switches
     to it.

   Language specific to this culture has no ready L1 counterpart to collapse into. That
   makes it more memorable and more distinguishable, and it is the part you only get by
   learning *this* language rather than a gloss on Western everyday life. No ready-made
   list of that register exists yet. `junda-informative` is the nearest. A count over
   Chinese Wikipedia, or over curated texts, is planned (see below). A *contrast* lens
   (how much more frequent a character is there than in `subtlex-ch`) finds it better
   than any single list.
4. **Ranks are over the whole list.** A rank means "n-th most frequent in that
   corpus", whatever our graph happens to contain. Per-million (`pm`) is kept where
   the source has counts, so sources of different sizes compare.
5. **Ship a projection, not the list.** The download is cached whole under
   `data/.cache/freq/<id>/` (gitignored). Only the keys our graph has are committed,
   with attribution. Some lists (Jun Da) allow only research and teaching use, so we
   never redistribute them.
6. **Licence evidence is recorded with its certainty.** `licence.status` is the short
   answer. `licence.evidence` says where it comes from, and flags it when the source is
   second-hand. `licence.checked` is the date. Re-check before any commercial use.
7. **Declare shape, don't write code.** A new list in a known layout needs only a
   registry entry. A `shape` names a `format` (a parser) plus its details: encoding,
   zip member, delimiter, header lines, key/count columns. A new parser is needed only
   for a genuinely new layout.
8. **Language-neutral by construction.** Each source has a `lang` (`cn`, `jp`, …) and a
   `unit` (`char` or `word`). Projection maps our keys onto the source's surfaces. A
   Japanese source looks a glyph up by its Japanese form when the JP binding has one
   (节 → 節, recorded as `as`). Word-unit sources project onto word nodes of their
   language. A new language needs nodes or bindings for its surfaces, not a new
   pipeline.

## Registry fields

| field | meaning |
|---|---|
| `id` | file name under `data/freq/` and cache dir name |
| `label` | short display name |
| `lang`, `unit` | `cn`/`jp`/…; `char` or `word` |
| `corpus` | what was counted, size, era |
| `why` | why we include it |
| `bias` | the register it over- and under-represents |
| `url` | download URL, or `local:<repo path>` for a file another fetcher caches |
| `home` | the page that describes it (for licence re-checks) |
| `shape` | `{format, …}` — see parsers in `fetch-freq.py` (`delimited`, `unihan-field`, `kanjidic-rank`) |
| `licence` | `{status, evidence, checked}` |
| `attribution` | the credit line to show wherever a rank is shown |

`unavailable` lists sources we looked for and could not get, so nobody repeats the hunt
blind.

## Output

`data/freq/<id>.json`: `{source: meta, size, keys: {our key: {rank, pm?, as?}}}`, keys
sorted by rank.

## Running it

    python3 data/fetch-freq.py              # every source (cached after the first fetch)
    python3 data/fetch-freq.py subtlex-ch   # one source
    python3 data/fetch-freq.py --refresh X  # re-download X

Re-run after adding glyphs or words. It is not a `build.py` step, because the build must
work without network or cache. Commit `data/freq/*.json` with the glyphs that changed.

## Sources (2026-11-08)

| id | register | licence (short) |
|---|---|---|
| `subtlex-ch` | film/TV subtitles: spoken, mass-audience | free with attribution (second-hand) |
| `junda-modern` | written modern Chinese, mixed | research/teaching only |
| `junda-informative` | written non-fiction | research/teaching only |
| `hanyu-pinlu` | 1980s general (via Unihan) | open (Unicode) |
| `kanjidic-news` | Japanese newspapers, rank only | CC BY-SA 4.0 |

Looked for, not available: BCC (the BLCU corpus) per-genre lists, which included a
technology list. The download URL is dead (2026-11-08) and no licence was found.

## Planned: an explanatory-register corpus of our own

- **Chinese Wikipedia** (CC BY-SA): count characters and words from a dump. A quality
  filter is the featured and good-article tiers (特色/优良条目). Our own counts are
  our own data.
- **The 2017 senior-high curriculum's 72 classical texts for recitation**
  (古诗文背诵推荐篇目). They are public domain and on Wikisource, and would give a
  classical-literature register.
- Gaokao papers and 人教版 textbooks are copyrighted. Official *lists* drawn from them
  (the tiers of 通用规范汉字表, the 2013 standard character list, are in Unihan
  `kTGH`) are usable as bands, not as ranks.

Each would be a new registry entry plus, for a corpus we count ourselves, a counting
step that writes a `delimited` file the registry then points at with `local:`.

## Level lists

A level list says which band a character or word belongs to (HSK 3.0 level 1-6, 7-9).
It is not a frequency, so it has its own registry and script on the same pattern:
`data/level-sources.json` (authored), `python3 data/fetch-levels.py` (cache under
`data/.cache/levels/`), output `data/levels/<id>.json` (committed). Each output keeps
only our graph's keys with their lowest level, plus per-level `have` / `lack` counts:
how much of each level our graph already covers, not the list itself.

Two HSK 3.0 versions are declared (checked 2026-12-30). The 2025-11 exam syllabus is the
primary yardstick (characters per level 246 / 125 / 284 / 441 / 431 / 413, 1,148 for
7-9). The 2021 national standard GF 0025-2021 (300 per level for 1-6, 1,200 for 7-9)
is the cross-check. Licence notes are on each entry. Use: the hanzi course's level
bands (board: hanzi-srs-product); within a band, frequency picks each level's
characters and concreteness orders them.

# Content graph schema (draft)

> Status: **draft / proposal**. Defines the *data layer* — the canonical content
> graph that lang-pages renders and srs-tool schedules. No SRS cadence is wired
> here; this is the fact model only.
>
> Design stance: **bootstrap, don't boil the ocean.** Build a simple, explicit,
> easily-mechanizable core now (form + composition + per-language bindings);
> grow V2 off the concrete artifacts this produces. The richer "model meaning
> itself" ideas are recorded under *Future exploration* and deliberately NOT
> formalized in code yet.

## Three layers

```
DATA LAYER          canonical content graph — nodes + typed edges (the facts)
   │  projects to
   ├──▶ lang-pages   a render/authoring VIEW (the pages; radicals.json is a projection)
   └──▶ srs-tool     a CONSUMER — schedules concepts, owns review state, keyed by id
```

srs-tool scores **concepts (competencies), not cards**; surface content (glyph,
audio, image) stays here. See memory `srs-tool-data-model`.

## Substrate + bindings

The Han script is **language-neutral**: a glyph's shape, strokes, and composition
(木 = 一丨丿㇏; 林 = 木+木) are facts about the writing system, not about Chinese
or Japanese. Language-particular stuff (readings, meaning drift, usage) is a thin
**binding** layer on top.

```
GLYPH NODE        neutral form (shape, strokes, composition)
   ▲  binds
   ├── CN binding   readings + gloss
   └── JP binding   readings + gloss
```

→ CN and JP are authored **independently**, sharing the script structure.
Courses (WaniKani, Pandanese) are **not** part of this graph: they are private
add-ons that overlay their tags onto the cards of their own gated pages (see
§ Course add-ons below). Where the *form itself* forks (学/學, 国/國) there are separate glyph nodes joined
by a `variant-of` edge, and each binding attaches to the variant it uses.

## Physical source of truth: `data/symbols/<glyph>.json`

The substrate is authored as **one file per glyph** — bare form + composition,
adopted wholesale from Unicode + Make-Me-a-Hanzi (custom only at the edges).
Native CN/JP readings are a fixed two-key `readings` map (the binding). `kangxi`
tags radical-hood; `_spine.json` holds the editorial order. A symbol file carries
**no course tags** — `check-source.py` errors on a `programs` field.

```
data/symbols/*.json ──┬─ build-pages.py ─▶ kangxi.json · strokes.json · characters.json
                      └─ build-graph.py ─▶ nodes · bindings · edges  (round-trip proven)
```

Nothing about a glyph's *page* is stored on the atom — membership is a rule
(`symbols_io.on_kangxi` / `on_characters` / `on_strokes`), so 泉/線 (composite
chars, not Kangxi) surface on `/characters/` without being re-filed. The card files stay committed
(build-free deploy) but are generated; edit the symbols, never the cards.

## Edges vs facets

Most "associated concepts" are **neighbouring nodes (edges)**, not **facets**:
strokes / components / examples are *other nodes*; only the scored competencies
are facets. Keeping them apart is what stops the schema exploding.

## Node

```jsonc
// glyph node — neutral form, what lang-pages renders
{
  "id": "g:木",
  "kind": "glyph",
  "glyph": "木",
  "tier": "char",                 // stroke | component | char | word
  "media": { "animated": true, "image": "" },
  "tags": ["nature", "kangxi:75"]
}
```

## Binding (per language)

```jsonc
{ "id": "b:木@cn", "glyph_id": "g:木", "lang": "cn", "name": "木",
  "readings": ["mù"], "gloss": "tree; wood",
  "appearsIn": { "glyph": "林", "reading": "lín", "gloss": "woods; forest" } }

{ "id": "b:木@jp", "glyph_id": "g:木", "lang": "jp", "name": "木",
  "readings": ["き"], "gloss": "tree; wood",
  "yomi": { "on": ["ボク","モク"], "kun": ["き","こ-"] },   // from KANJIDIC2
  "yomiAudioKeys": { "on": ["boku","moku"], "kun": ["ki","ko"] } }
```

`readings` is the binding's own (authored) reading. The JP binding's `yomi` is the
full 音/訓 set for a character, stamped by build-graph from `data/kanjidic.json`
(KANJIDIC2, CC BY-SA 4.0 — `data/fetch-kanjidic.py`), with `yomiAudioKeys` parallel
to it: each reading's `audio/jp/` clip (`phonetics_jp.yomi_key` — okurigana dot and
affix hyphen dropped), `null` where a reading can't be said alone (カッ). It isn't in
`to_card`, so it plays no part in the round-trip. Neither does `form` — `{"glyph":"両","animated":false}`
on 两's JP binding — stamped when the JP name is a different single ideograph (两 → 両,
个 → 個), so /jp/ draws the kanji as Japanese writes it; `animated` says whether its
stroke data is self-hosted in `shared/hanzi-data/`.

## Course add-ons (private, outside the graph)

WaniKani and Pandanese tags are **not** on nodes, bindings or the public cards.
Each course is an add-on under `addons/<name>/` (contract in `data/addons.py`):
its `overlay()` maps glyphs/words to the course's items, and its `TIERS` rows say
which card field each tier fills. Only the add-on's own deck build hands those
tiers to `to_card(sym, a.TIERS)`; the public pages and graph call `to_card(sym)`
and get none. The decks are served only behind the owner-only login at `/wk/`
and `/pd/`. Authoring detail: `docs/authoring.md`.

What such a card carries (WK deck, 八):

```jsonc
"wk":    { "name": "Fins",  "kind": "mnemonic", "level": 1, "glyph": "ハ", "icon": "fins" },  // radical item
"kanji": { "name": "Eight", "readings": ["ハチ"], "on": true, "kun": ["や","よう"], "level": 1 } // kanji item
```

`kind` = `meaning | mnemonic` (does the course's name transfer as the real
meaning, or is it a shape-only hook). WK ships radical and kanji as **separate
items**, never merged, so 八's mnemonic radical name and its real kanji meaning
coexist; the `/wk/` page stacks both in one column. Pandanese fills `pd` / `pdc`
the same way on the CN side.

## Facets (= schedulable concepts)

Bounded, and split by where they live:

| level         | facets               | concept id form     |
|---------------|----------------------|---------------------|
| script (node) | `recognize`, `produce` | `木/recognize`     |
| binding       | `read`, `mean`       | `木@jp/read`        |

`produce` is scored against the HanziWriter median data (stroke order); `read`
against the binding's `readings`; `mean` against its `gloss`. CN/JP reading & meaning
split for free because they're binding-level. Tier tunes which facets exist
(strokes/components: `recognize` only; chars: all four).

`type_id` for every facet of a glyph = a **singleton type** `t:木` — the bridge to
srs-tool's type-based slots (see Projection).

## Edges (built now)

```jsonc
{ "from": "g:一", "to": "g:木", "kind": "composes" }                     // part → whole, ACYCLIC
{ "from": "g:扌", "to": "g:打", "kind": "composes", "role": "semantic" } // typed: 义符
{ "from": "g:丁", "to": "g:打", "kind": "composes", "role": "phonetic" } // typed: 声符
{ "from": "g:木", "to": "g:林", "kind": "composes" }                     // 木's example (reverse traversal)
{ "from": "g:學", "to": "g:学", "kind": "variant-of" }                   // form fork
{ "from": "g:木", "to": "r:tree", "kind": "denotes" }                    // → bare referent LABEL stub
{ "from": "r:crate", "to": "r:box", "kind": "isa" }                      // kind → category (referent↔referent)
```

- **`composes`** — the resolution ladder; acyclic (a part is always "smaller"). Maps
  to srs-tool composite slots. Reverse traversal gives a glyph's examples.
  - **`role`** *(optional)* — the part's FUNCTIONAL role in this specific whole:
    `semantic` (义符, contributes meaning that still fits the modern sense: 烟 ← 火),
    `semantic:orig` (义符 whose meaning fitted only the ORIGINAL sense: 预 ← 頁 head,
    荐 ← 艸 a straw mat, now "recommend"), `phonetic` (声符, contributes sound), or
    `form` (记号, shape-only residue incl. stroke-level parts, and parts that only look
    like a meaningful one: 馬 ← 灬 legs). Absent = not yet typed. Pages show a part's
    picture beside a character only on a `semantic` edge; `semantic:orig` shows the old
    meaning as a note, without the picture. Per-EDGE, not per-node (丁 is phonetic in 打 but can be semantic elsewhere).
    Lets the SRS scheduler propagate credit by channel; `form` transfers nothing.
    Source of truth is the hand-curated `data/composition-roles.json` overlay
    (WHAT each part does — kept separate from the symbol's `composes`, WHICH parts);
    `build-graph.py` joins it onto the composition edges and validates the vocabulary
    + that each entry hits a real edge.
  - **Which card names a stroke-shaped part.** Several strokes exist twice in Unicode:
    once in the CJK Strokes block (`㇐` U+31D0 "horizontal stroke") and once as a CJK
    ideograph (`一` U+4E00 "one"). **`composes` names the card a learner already knows** —
    so 与 is `["一","㇉","一"]`, not `["㇐","㇉","㇐"]`. A stroke-block card is used only
    where the shape has no ideograph (`㇆ ㇇ ㇀ ㇏ ㇉ ㇕ ㇈ ㇤`); it is otherwise a reference
    entry on `/strokes/`, which is why `㇐` has zero uses. **This is a default, not a
    verdict** — re-authoring the entry *is* the override, so a character whose 一 is
    purely a horizontal mark may be refined to `㇐` whenever someone looks. The
    refinement always runs shape-ward; nothing should convert in bulk.
    - **Name a stroke by BOTH its Unicode name and its NamesList annotation, never by
      eye or by a distance metric.** Three look-alike hooks were conflated here until
      2026-09-26. `㇈` HZWG 横折弯钩 is annotated "2nd stroke of 九" and is also 几's.
      `㇠` HXWG 横斜弯钩 is "1st stroke of 乙", and is the stroke 乙 *is*. `㇤` HXG 横斜钩
      is "1st stroke of 飞" and is also 气's last. The cards had treated `乙` as `㇈`,
      so 九/几/飞 named `乙`; they now name `㇈`/`㇈`/`㇤`. `㇤` is a Unicode 16 (2024)
      addition: Python 3.12's `unicodedata` doesn't know it, so read NamesList.txt,
      not a range scan. Font coverage for it is still thin, but the animated view
      renders from stroke data.
    - Two rules keep the duplicate pairs straight, and they are NOT the same rule:
      - same shape **+ same referent** → they are twins; fold with `variants`
        (`丨`/`㇑` would be this). See docs on variant folding.
      - same shape **+ different referent** → two cards, linked by `composes`.
        `一`/`㇐` is this: one denotes *one*, the other denotes *a horizontal stroke*.
        They are a word and the mark you write it with, not twins — which is why the
        gate's variant invariant correctly refuses to fold them.
    - So the lexical radicals carry a **floor link** — `一` ← `㇐`, `乙` ← `㇠` — and a walk
      down from any character reaches the stroke deck even while the intermediate entry
      still names the word.
    - **Reviewed 2026-09-25** (is the 一 here the numeral, or just a horizontal?):
      二 三 十 百 千 王 五. The answer turned out **not** to belong in `composes` at all.
      Swapping the "just a horizontal" cases to `㇐` would only be consistent if all ~50
      of `一`'s other users swapped too — the bulk conversion this spec rules out — so
      the finding is recorded in `composition-roles.json` instead, which exists to say
      WHAT a part does: `二`←`一` and `三`←`一` are **semantic** (each stroke is a tally
      of one), `百`←`一` likewise (the oracle-bone device that writes 二百 with a second
      horizontal), with `百`←`白` **phonetic** (bái → bǎi); `十 千 王 五` are **form**.
      The part named in `composes` stays `一` in every case. `㇐` remains reserved for
      shapes with no ideograph, plus the floor link.
      - `五` was the one real edit: it held MMAH's `["二"]`, a truncation of ⿻二㐅 that
        named two of four strokes — the same partial-decomposition defect as 与's old
        `["一"]`. Now `["一","丨","㇕","一"]`, the strokes as drawn (横竖横折横); the
        古文 ⿻二㐅 reading is noted in the card's `extra` rather than authored, since
        the modern middle is 丨＋㇕, not a crossing.
- **`variant-of`** — links divergent forms of the same character.
- **`denotes`** — glyph/word → referent. For now the referent is just `{ "id":"r:tree",
  "label":"tree" }`, a plain handle, and the `/glyph/` 所指 row renders that label as a
  placeholder. **Direction:** the referent is meant to be anchored by *sense-data* — an
  image, a sound, a motion — not the label, which is only a gloss handle ("a picture and
  sound of an elephant IS the referent; 'a large grey animal' is a description of one").
  The sense-data overlay is `data/referents.json`; a composite referent (orchestra =
  players + instruments + emergent sound) decomposes the same way the glyph graph does,
  one layer up. (Graded/property + composite referents → Future exploration.)
  - **When may two glyphs share a referent?** The id is minted mechanically from the
    CN gloss's first sense (`referent_slug`: parentheticals dropped, leading "to "
    dropped), so *the gloss is the only lever* — splitting a collision means fixing a
    gloss, never hand-editing an id. `data/kangxi.json` carries the same slug for the
    214 radicals and the gate cross-checks the two, so a radical's gloss and referent
    can't drift apart. The test is **"is one image/sense-datum true of both?"**:
    - **Yes, because they are the same writing unit in two forms** — allograph, radical
      form, script fork. Sharing is correct and permanent: 人/亻, 手/扌, 艸/艹, 辵/辶,
      示/礻, ⺼/肉, 卜/ト, ム/厶, ナ/𠂇, 襾/覀, 冫/氷, 气/気, 飛/飞, 邑/阝.
    - **Yes, though they are distinct characters** — near-synonyms a single picture
      anchors: 头/首, 体/身, 不/无, 从/由, 言/话, 会/可, 样/相, 使/用, 与/及/和, 村/里,
      市 (with 邑/阝). Sharing is tolerable — the referent is a rejoin anchor, not the
      scheduling key, which is per-glyph — but these are exactly the pairs a learner
      must tell apart, so each carries a `confusable` edge with `basis: "semantic"`
      (`data/authored.json`, `cf:10`–`cf:20`; the 邑 member stands in for 阝): a note
      on which one to reach for, and one grounding example per member.
    - **No — the label is false of one of them.** Split, by re-glossing the offender.
      Swept 2026-09-26: 什 and 么 both claimed "what", which neither means alone —
      the word 什么 already owned `r:what`, so the glyphs took their own senses
      (`assorted`, `suffix`) and the word kept the meaning. 申 led with "say", 曰's
      sense, and became `state`. 夂 was glossed "go" (the conventional radical
      translation) and collided with the verb 去; it became `follow behind`, which
      also separates it from look-alike radical 35 夊 "go slowly". 两 read
      "two (of a pair)" — the parenthetical the slug drops was carrying the whole
      distinction from 二, so it became `pair`.
    - Known exception, left alone: 里 keeps `village` (its Kangxi-166 identity) even
      though simplified CN merged 裏 "inside" into it. That is a second *sense*, and
      belongs in `senses.cn` per `docs/sense-model.md`, not in a re-gloss.
- **`isa`** — referent → the referent that subsumes it (hyponym → hypernym: a crate
  `isa` box). Authored as `isa: [...]` on the kind in `data/referents.json`, beside an
  optional plain-text `word: {cn|jp: {text, reading?}}` for kinds whose words aren't
  ingested yet; the parent may carry `kindsNote: {cn, jp, en}`. A referent with incoming
  `isa` edges is a category and gets a `/kinds/<slug>/` page. Acyclic; checked by
  `check-source.py` `check_kinds`. Design and grading rules: `docs/category-referents.md`.

## Sentences and constructions

- **`sentence`** nodes come from `data/sentences.json` (loader and format:
  `data/sentences_io.py`). Each has a `uses` edge to every word or glyph card its tokens
  link to.
- **`construction`** nodes are grammar patterns, from `data/constructions.json`. A
  construction is a **frame with slots**: fixed text plus 〈slot〉 markers named in the
  target language.

  ```jsonc
  { "id": "ba-v-dao", "lang": "cn", "frame": "把〈东西〉〈动作〉到〈地方〉",
    "parts": ["把", "到"], "en": "move or put something to a place, by some action" }
  ```

  - **`parts`** are the fixed words or glyphs the frame is built on. The build gives the
    construction a `uses` edge to each (`x:ba-v-dao → g:把`), resolved the same way as a
    sentence token: the word if it exists, else its glyph cards.
  - **A sentence names its constructions** in `cx` (`"cx": ["ba-v-dao"]`), which gives it a
    `uses` edge to each one. The gate checks that the frame's fixed text appears in the
    sentence in order (把…到…), so a wrong tag fails the build.
  - A tagger or LLM may suggest `cx`; a person confirms it. This is the same
    `checked` flow as a sentence's cut.
- **Phrases stay words.** A multi-glyph chunk (按一下, 回收站) is a word in `words.json`. A
  construction is only for the pattern with open slots.
- **One chain for scheduling.** `uses` and `composes` together form a single path down:
  sentence → construction / word → glyph → part. This is the path that credit and ordering
  walk (board item graph-srs-beyond-glyphs.md).
- **Pages:** in `shared/graphdata.js`, `G.sentOf['x:…']` lists the sentences that use a
  construction, and `G.cxOf['g:把']` lists the constructions built on a glyph or word.

## Worked cluster: 木

```jsonc
// nodes
{ "id":"g:木","kind":"glyph","glyph":"木","tier":"char","media":{"animated":true} }
{ "id":"g:林","kind":"glyph","glyph":"林","tier":"char","media":{"animated":true} }
{ "id":"g:一","kind":"glyph","glyph":"一","tier":"stroke" }
{ "id":"g:丨","kind":"glyph","glyph":"丨","tier":"stroke" }
{ "id":"g:丿","kind":"glyph","glyph":"丿","tier":"stroke" }
{ "id":"g:㇏","kind":"glyph","glyph":"㇏","tier":"stroke" }
{ "id":"r:tree","label":"tree" }

// bindings
{ "id":"b:木@cn","glyph_id":"g:木","lang":"cn","readings":["mù"],"gloss":"tree; wood" }
{ "id":"b:木@jp","glyph_id":"g:木","lang":"jp","readings":["き"],"gloss":"tree; wood",
  "yomi":{"on":["ボク","モク"],"kun":["き","こ-"]} }

// edges
{ "from":"g:一","to":"g:木","kind":"composes" }
{ "from":"g:丨","to":"g:木","kind":"composes" }
{ "from":"g:丿","to":"g:木","kind":"composes" }
{ "from":"g:㇏","to":"g:木","kind":"composes" }
{ "from":"g:木","to":"g:林","kind":"composes" }
{ "from":"g:木","to":"r:tree","kind":"denotes" }

// facets: 木/recognize, 木/produce, 木@cn/read, 木@cn/mean, 木@jp/read, 木@jp/mean
```

## Projection → srs-tool

```jsonc
// each facet → AtomicConceptDef, all sharing the glyph's singleton type
{ "id":"木@jp/mean", "type_id":"t:木", "name":"木 — JP meaning: tree" }
{ "id":"木/produce", "type_id":"t:木", "name":"木 — stroke production" }
// composition gate → CompositeConceptDef over the PART types
{ "id":"comp:木", "name":"木 (composition)",
  "required_slots":[
    {"concept_type_id":"t:一","min_count":1},
    {"concept_type_id":"t:丨","min_count":1},
    {"concept_type_id":"t:丿","min_count":1},
    {"concept_type_id":"t:㇏","min_count":1}
  ] }
```

**Open mapping question (deferred with cadence):** a glyph is both schedulable
(atomic facets) and a composition gate (composite over parts); srs-tool's composite
unlocks the composite itself, not "these atomics." Wiring "gate 木's facets on its
strokes" needs a convention or a small srs-tool change. Out of scope until cadence.

## Projection → lang-pages (radicals.json falls out)

A radical card = a `tier ∈ {component, char}` node + its bindings + its **forward
`composes` edge** as the `例` example:

```
g:木 ──composes──▶ g:林     ⇒   木 card, 例 = 林
g:力 ──composes──▶ g:男     ⇒   力 card, 例 = 男
```

So `radicals.json` becomes a *query* over the graph, not hand-authored content.

## Future exploration (recorded, NOT built now)

Interesting; revisit as V2 off the concrete artifacts above. Deliberately not
formalized in code yet — bias to easily-mechanizable bootstrapping over a
monolithic "optimize everything" mechanism.

- **Graded / property referents** — `r:tree` as a property cluster; things *have*
  treeness to a degree (一棵树 0.9, 森林 0.5). Prototype/feature semantics.
- **`assoc` enrichment edges** — weighted, cyclic referent↔referent (红↔火↔血).
- **Spreading-activation unlock** — soft priority instead of hard gates; encounter
  any node → propagate priority along edges both ways (backfill via `composes`
  upstream, enrichment via `assoc`). Honors random/out-of-order discovery. (srs-tool's
  own predecessor-boost is also future work.)
- **Corpus-derived weights** — learn edge weights from example-sentence
  co-occurrence rather than hand-setting.
- **External KB seed** — ConceptNet / WordNet / Wikidata as a referent backbone.

## Deferred (mechanics, not philosophy)

- SRS cadence / scheduling (srs-tool's job).
- `word` tier and multi-char vocabulary.
- The atomic-vs-composite-same-glyph mapping (open question above).
```

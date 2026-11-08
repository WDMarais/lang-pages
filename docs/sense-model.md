# The sense model — polysemy & polyphony as one mechanism

**Status: implemented** (生, 行, 还, 信, 这). Revised 2026-09-27: senses are authored
**per language** — CN and JP no longer share one sense list (see *Why per-language*).
It **supersedes `docs/polyphonic-readings.md`** (the reading→list idea): that axis is a
special case of what follows, and its still-live details — the representative-voicing
bug and per-reading audio derivation — are carried in here.

## The problem

The data layer assumes **glyph = one meaning**. A glyph mints exactly one referent
(`build-graph.py:158-162`): `r:{slug(gloss)}` from its single `readings.{cn,jp}.gloss`,
with one `denotes` edge; `check-source` then holds a bare-glyph word to *"denote its
head glyph's referent."*

That assumption breaks on two orthogonal axes we have been conflating:

- **Polyphony** — one glyph, many *sounds*: 只 zhǐ / zhī, 行 xíng / háng, 生 せい/なま/…
- **Polysemy** — one glyph, many *meanings*: 生 life / raw / grow, independent of sound.

They correlate but are not the same. 外 has **two readings** (そと/がい), **one** sense.
生 in CN has **one sound** (shēng) spanning **three senses** (life/raw/grow). The
forcing case: WK vocab **生 (なま "raw")** is a bare-glyph word whose meaning is a real
sense of 生 that the schema cannot hold, so it trips the head-referent check. It was
deferred (see the `polysemy-ground-up-design` note) pending this model.

## The model: a **sense** between glyph and referent

The primitive that captures both axes is a **sense** — a bundle of *(reading(s), gloss,
referent)* **in one language**. Each language owns an ordered **list of senses** for the
glyph; each sense denotes one referent and carries its own reading-list (→ its own audio).
The two languages' lists are independent and meet **only at the referent**:

```
glyph 行            CN                                JP
 r:go         sense 0  xíng  "to go; to walk"     sense 0  いく     "to go; to carry out"
 r:capable            xíng  "capable; OK"                ―
 r:row                háng  "row; line"                  ぎょう   "line (of text)"
 r:profession         háng  "profession; trade"          ―
 r:carry-out          ―                                  おこなう "to carry out"
```

A mono-sense glyph is **a list of one** per language — which is the entire migration
story: the existing `readings.<lang>` block *is* that language's sense 0. A sense sits on the **core** side of
the core/interface seam for its referent (language-neutral meaning), while its readings
and gloss are **interface** (per-language) — consistent with `glossary.md`.

## The four settled decisions

1. **Bundle, not matrix.** A sense = *(readings + gloss + referent)*. One sound may
   recur across senses (生 shēng; 行 háng → row *and* profession, two senses sharing a
   reading); we do **not** model an orthogonal reading×sense matrix.
2. **Keep primary + optional per-language `senses`.** `readings.<lang>` stays as that
   language's sense 0; extra senses live in an optional `senses: {cn: [...], jp: [...]}`.
   Back-compatible — the vast majority of symbols are untouched.
3. **On-demand enumeration.** Add a sense when a word or lesson needs it (monotonic
   enrichment). 生 gets *raw* now; *grow* arrives with 生える. No exhaustive dictionary
   pass.
4. **Per-language, override-else-inherit, gated** (see next section).
5. **CN and JP are decoupled; they align by referent.** (Revised 2026-09-27.)

## Why per-language

The first cut shared one sense list across both languages, each sense carrying an
optional `cn` and `jp` reading. That force-aligned two lexicons that don't align: a
meaning one language has and the other lacks had no honest encoding. 行 "profession"
(háng) has no JP reading, and "omit JP" meant *inherit いく* — false — while the gate
(rightly) refused an empty one. The ingest that forced it was full of such cases:

- 这 "this" vs JP 這 "to crawl"; 还 hái "still" vs JP 還 "to return";
- 信 "letter" and 行 "profession" exist in CN only.

The fix is to stop aligning by position. Each language lists its own senses; a CN sense
and a JP sense that **share a `denotes`** are the same referent block in the dossier
(生 raw: shēng + なま; 行 row: háng + ぎょう). The referent was always the cross-lingual
join key — words already rejoin through it — so senses now use it too.

**JP's sense 0 can split off.** Normally JP's sense 0 shares the glyph's primary
referent (the CN gloss's slug). When the JP word means something else, the symbol says
so with `"denotes": {"jp": "<slug>"}` — 这 → `{"jp": "crawl"}`, 还 → `{"jp": "return"}`
(which rejoins CN 还's huán sense *and* 回). JP only: the CN primary **is** its gloss,
and every referent lookup (Kangxi spine, referent images, grounding) keys on that, so a
CN override would fork the glyph's identity — re-gloss instead.

**A Kangxi radical can point at a non-primary sense** (2026-10-25). Kangxi is a
historical index, so its card shows the radical's original sense, from 說文 and
Wiktionary (`data/refs/`), when that differs from modern use: 又 "right hand" (primary
"again"), 自 "nose", 止 "foot". The original is an ordinary `senses.cn` entry; the spine
row's `referent` (data/kangxi.json) names it, and `kangxiNote` carries the modern use.
Only the /kangxi/ deck reads it (build-pages' `attach_kangxi_senses`): the card's CN
gloss becomes the original, and its images are one block per CN sense, the original
first. Character cards, words and the graph keep the primary; the graph node only flags
that sense `"original": true` (build-graph), so a 古 `semantic:orig` part shows what it
meant when it gave the char its sense (预 ← 頁 "head", not "page"). An original sense may
share a referent with another radical (自 and 鼻 both r:nose); two primaries still may
not.

A spine row may opt in to showing one more sense after the original with `"also":
"<slug>"` (block role "now", 今义). It is for a radical whose later sense is about as
old as writing itself: 八's original is "divide" (說文 別也, now 分), but 八 already
means "eight" in the oracle bones, so its page shows the divide clip first and the
eight clips after. 又, 自 and 止 don't opt in: their modern senses stay off the page.

## Naming a sense in each language (proposed 2026-10-28)

**Problem.** A sense's only label is its English `gloss`. The /kangxi/<n>/ page heads
each image section with it in every language view, and the "now: …" `kangxiNote` is
English too, so the 中 and 日 views can't show it. Per-sense fields per language
(`original-cn`, `jp-meaning-en`, …) would multiply meanings × languages × views, per
glyph.

**Model: names live on the referent; a sense contributes only its role.**

- **Referent names**: each referent gets a name per language, `r:foot → {cn: 脚, jp: 足,
  en: foot}`. It is written once, and every glyph, sense and word that denotes the
  referent reuses it. The cost grows with referents, not with glyphs × senses × languages.
- **Derived first, authored where needed.** A name defaults to a word of that language
  that denotes the referent: its bare-glyph sense 0, else a single word (脚 → r:foot).
  An authored override wins. Today only about a quarter of Kangxi sense blocks have a
  derivable name (57/216 CN, 63/216 JP), but the share grows with every ingest
  (monotonic enrichment). Where a name is missing, the view falls back to English and
  the gate reports the gap as a warning.
- **The role is derived, not stored.** For a radical:
  - **original**: the spine's `referent` when it is not the CN primary;
  - **now in CN**: CN sense 0;
  - **now in JP**: JP sense 0, or `denotes.jp`.

  One referent can hold several roles (門 gate: now in CN and JP). Role tags are one
  fixed 3×3 table: original = 本义 / 原義 / original, now = 今 / 現在 / now.
- **A heading = name[view] + role tags[view].** For 止:
  - 中 view: 脚（本义）· 停止（今）;
  - 日 view: 足（原義）· 止まる（現在）;
  - E view: foot (original) · stop (now, CN + JP).

  "Show the etymology in all three" and "each view shows its own language's meaning"
  are then two renderings of the same data, so the choice between them needs no data
  change.
- **`kangxiNote`** splits in two:
  - its "now: …" part is the now-role names, so it is derived;
  - commentary (豸 "the radical of 豹 貓 豺 貂 (說文 獸長脊)") stays authored. For now
    the E view shows it; it can gain `{cn, jp}` text later.

**Where the names live** (decided 2026-10-28): a new authored file,
`data/referent-names.json`, keyed by referent slug (`"foot": {"cn": "脚", "jp": "足"}`),
holding only the overrides. It is not `data/referents.json`, which is the image overlay
and covers only the 197 referents that have images, out of about 970.

**Same data, other uses.** Interactive surfaces (scene cells, diagrams) can label
themselves with `name[view language]`. The site's chrome could switch to the
target-language name once the learner knows the word.

## Reading ↔ sense coupling

A non-primary sense may **omit its reading**; it then inherits its own language's
sense 0 reading. A sense never inherits from, or has to say anything about, the other
language.

The default is safe only where inheritance is unambiguous, and the gate draws that line
mechanically:

> A sense in language *L* may omit its reading **iff the glyph resolves to a single
> distinct sound in *L*** (sense 0 + every explicit *L* sense reading). Otherwise every
> *L* sense **must** state its own — omission is a `check-source` **error**, not a
> silent default.

| glyph | CN senses | JP senses | behaviour |
|-------|-----------|-----------|-----------|
| 生 | raw (inherits shēng) | raw なま | CN monophonic → omits freely; JP states なま |
| 信 | letter (inherits xìn) | — | CN-only meaning; JP simply lists nothing |
| 行 | capable xíng · row háng · profession háng | row ぎょう · carry-out おこなう | polyphonic in both → every sense explicit, even xíng |
| 只 | the zhī sense **must** declare `"reading": "zhī"` | — | gate enforces |
| 外 | — | — | two readings, one sense: a reading-list *within* sense 0 |

DRY in the common case (secondary sense, same sound — the bulk of CN polysemy);
enforced-explicit where inheritance would be a guess. Inheritance always targets the
language's own **sense 0**.

## Schema

`senses` and `denotes` are siblings of `readings`/`composes` on the symbol
(deliberately **not** inside `readings.<lang>`, which is projected wholesale into cards
and bindings):

```jsonc
// data/symbols/还.json
"readings": {
  "cn": { "name": "还", "reading": "hái", "gloss": "still; yet; also; even more" },  // CN sense 0
  "jp": { "name": "還", "reading": "カン", "gloss": "to return; to send back" }       // JP sense 0
},
"denotes": { "jp": "return" },            // JP sense 0 → r:return, not the CN primary r:still
"senses": {
  "cn": [ { "gloss": "to return; to give back", "denotes": "return", "reading": "huán" } ]
}
```

- `senses` is `{ cn?: [sense...], jp?: [sense...] }`; a sense is `{ gloss, denotes, reading? }`.
- `reading` is a **string or list** (list = polyphony within that sense); omitted =
  inherit-or-error per the coupling rule.
- `denotes` (on a sense) is the referent slug it points at — the same field words use,
  so a sense, a word, and the other language's sense can all rejoin one referent.
- `denotes` (on the symbol) is `{ "jp": slug }` only, splitting JP's sense 0 off the
  primary referent. It must be a canonical slug.
- **Primary marker** = position (sense 0 = the `readings.<lang>` block); listed senses are
  the non-primary ones, in teaching order.

**Graph projection.** `build-graph` groups every (language, sense) — each sense 0 first —
by referent: one `denotes` edge per referent, and, when the glyph has more than one, the
node carries them as `senses: [{gloss, denotes, cn?: {readings, audioKeys}, jp?: {...}}]`,
sense 0 first. The 义 bay renders that list as-is (one block per referent, a chip per
language that has a reading there); a mono-referent node carries no `senses`.

Back-compat: a file with no `senses` is a one-sense glyph. The old shared-list shape
(`senses: [...]`) is a gate error pointing here.

## What it buys

1. **The 生 warning was correct — just single-sense-blind.** New `check-source` rule: a
   bare-glyph word is valid if its `denotes` ∈ *any* of the glyph's sense-referents.
   生(なま) **rejoins** the raw sense — it never diverged. No opt-out flag, no per-word
   suppression.
2. **Polyphony falls out.** A sense owns a reading-list; each resolved reading derives
   one content-keyed audio clip (`nama.mp3` returns as the legit audio of 生's raw
   sense). CN and JP unify under one mechanism instead of CN-single / JP-via-a-separate-list.
3. **The 所指/referent panel gets richer, not redesigned.** A glyph denotes *N*
   referents, one per sense — 生's dossier shows the life-referent **and** the
   raw-referent, each with its reading(s) + audio + gloss.
4. **A new interference locus.** Senses of one glyph compete (生 life vs raw) — a
   type-**D** for the `deck-design.md` interference taxonomy (A leakage / B confusable /
   C hierarchy). Same-glyph-different-sense is its own thing to sequence around.

## Audio (carried from the polyphony memo)

Clips are content-keyed by **sound**. The build derives one key per **resolved** reading
across all senses, per language (`cn_key`/`kana_key` are pure), and generates one clip
each. Nothing is stored — `key = f(reading)`.

The **representative-voicing** rule from the polyphony memo survives intact and is the
reason senses help: a shared syllable clip (`zhi3.mp3`, voiced by handing one glyph to
edge-tts) must pick a **monophonic representative** — a glyph that resolves to a single
reading in that language — so a polyphonic char like 只 never re-voices a shared clip
with the wrong reading. With senses, "monophonic" is well-defined: the glyph's senses
resolve to one sound in *L*.

A sense's **own** CN reading is the sharp case: its glyph is polyphonic by construction,
so edge-tts would read 行 as xíng, never háng. When no inventory glyph already voices the
sound, `gen-audio.SENSE_VOICE` names a monophonic homophone (hang2 → 杭, huan2 → 环).
A sense reading with neither stops the build instead of being voiced wrong. JP needs no
table: its clips are voiced from the kana.

## Interaction with `script.traditional`

`traditional-script.md` already sense-conditions forms via a free-text `when`
qualifier (`{ "glyph": "隻", "when": "measure word" }`). Senses formalize what `when`
gestures at: a form entry's `when` should reference a **sense** (by its `denotes`/gloss),
so 只's zhī/measure-word sense and its 隻 traditional form point at each other instead of
matching on prose. Out of scope for the first cut; noted so the two don't drift.

## Touchpoints (as built)

- **`symbols_io.resolve_senses`**: flat `{lang, gloss, denotes, readings}` per listed
  sense, readings resolved (own, else the language's sense 0).
- **`build-graph.py`**: groups sense 0s + listed senses by referent → `denotes` edges and
  the node's `senses` blocks; `denotes.jp` splits JP's sense 0.
- **`gen-audio.py`**: a clip per resolved reading, per language bank.
- **`check-source.py`**: `check_senses` (shape + per-language coupling; old list shape is
  an error), `check_denotes` (JP-only, canonical slug); a bare-glyph word may denote any
  referent of its **own language's** senses (or JP's split-off sense 0).
- **`cards3.js` 义 bay**: renders `node.senses` when present, else the single primary.

## Rollout

1. Done: schema + build/gate/audio; 生 migrated (raw in both CN and JP — CN 生 is raw
   too, 生肉); 行 / 还 / 信 / 这 authored (2026-09-27).
2. Backfill opportunistically: audit `gen-audio`'s chosen syllable representatives
   against multi-reading glyphs (只 first), and add senses where a shipped word already
   strains the head-referent rule. 生's *grow* sense arrives with 生える.

## Open questions

- **Per-sense sense-label vs gloss** — is a sense's `gloss` enough, or does it want a
  short label (zhǐ "only" / zhī "MW") distinct from the full gloss? (Gloss-only to start.)
- **`when` ↔ sense reference** — formalize the traditional-form tie now or after the
  first cut? (After.)
- **Referent sharing across senses of *different* glyphs** — 生-raw and 鮮-fresh may want
  one referent; the model already allows it (both `denotes` the same slug), but no policy
  yet on when to merge vs keep distinct. Defer to the referent-QC pass.

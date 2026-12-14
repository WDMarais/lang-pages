# Anchoring — how a glyph gets its picture, and how cards prompt

**Status: design memo, partly in use.** The anchor-kind policy and guise axis are
applied informally during Kangxi radical QC (2026-10); the `anchor` / `guise` /
`sense` / `cw` fields are to be added at fold time. Referent-first prompting and host characters are
constraints on the future graph-SRS card format, not built yet.

Companion docs: [category-referents.md](category-referents.md) (superordinate
referents, category montage), [referent-sourcing-brief.md](referent-sourcing-brief.md)
(what a good referent image is), [referent-pipeline.md](referent-pipeline.md) (how an
image gets in: pick pages, clips, folds), [deck-design.md](deck-design.md) (interference
kinds), [sense-model.md](sense-model.md) (CN/JP align only via a shared referent).

## 1. Prompt with the referent, never with an L1 gloss

Drilling "dog → 犬" strengthens a **translation chain** (picture → English word →
target word); this is the beginner route in the Revised Hierarchical Model (Kroll &
Stewart). Prompting with the thing itself — image, sound, scene, target-language
context — builds concept → target word directly.

- **Card prompts** are an image, sound, scene or target-language sentence. English
  slugs and "traditional sense" lines are *curator notes*; on the learner surface
  they sit behind a hover (progressive disclosure, not removal).
- **Examples over explanation.** Five target-language example sentences beat ten
  minutes of English explanation. Function words and grammar arrive through
  context: cloze cards, Tatoeba sentences, sentences mined from scenes.
- **Grammar is zippered:** level-1 grammar is explained later, in level-3 target
  language — the way Japanese children study 国文法 after they're fluent. Translation
  is a separate, optional subskill; exam prep (JLPT/HSK) is its own track.
- **Brief L1 onboarding** only where the explanation is short and the target
  language can't yet carry it (e.g. "don't address a Japanese adult by first
  name"). Hand over to the target language as soon as it can do the explaining.
- **Fast track:** a WK-style early run straight onto UI vocabulary, basic phrases
  and plain nouns, so the target language can start explaining itself early.

## 2. Keep languages in separate channels

A learner recalling Japanese who gets Chinese instead isn't confused: both languages
are competing for one "foreign language" slot (the foreign-language effect, Williams
& Hammarberg). The aim is two channels — referent → CN and referent → JP — joined
only through the shared referent.

- Each language gets a strong, consistent cue: voice, colour, type treatment.
- Separate sessions by default.
- Deliberate **discrimination trials** (referent + language cue → that language's
  word) only once both words are stable.

### Host characters (a bestiary)

The language or program cue can be a *character*, in the spirit of Lynne Kelly's
memory bestiaries. When two programs label the same glyph differently, a host per
program keeps the labels apart: the label is cued by who's holding it, not fighting
for one slot. (The working example: a samurai host for WK's name of 丨, a panda host
with a yellow stripe for PD's.)

- One small host per language or program, set in the card frame — never covering
  the referent image.
- Composite host + referent images where programs' labels clash
  (see [authored-edges.md](authored-edges.md) and the green/red program-kind policy).
- The bestiary must be **our own**: WK/PD mnemonics are proprietary and stay out of
  the public core.
- LLMs make the enumeration cheap: drafting a per-language cast, and candidate
  hosts per glyph, is now a generation pass plus human curation rather than days of
  work. Generated images are labelled as generated.

## 3. Anchor kind: etymology, shape, or both

A glyph's picture can be true to what it **means**, true to what it **looks like**,
or both. Two questions sort any candidate:

| | looks like the glyph | doesn't |
|---|---|---|
| **referent is right** | **both** — the gold standard | **etymology** — most current leads |
| **referent is wrong** | **shape** — a pure mnemonic hook | not useful |

- **both:** plates standing upright in a dish rack for 皿 (still dishes, and four
  vertical strokes on a base). 向 → a television: the oracle form of 向 is 宀 + 口, a
  window in a house wall; a TV is a lit rectangle in a wall that you face. A
  shape-led hunch often turns out to be closer to the history than expected.
- **etymology:** the referent is right but the picture doesn't echo the strokes
  (a footed bronze bowl for 皿). Fine as a lead.
- **shape:** the picture echoes the strokes but not the meaning. Allowed as a
  **labelled memory hook** — never the lead, never in the "this IS the thing" slot,
  and its caption never claims etymology. Same policy as red (mnemonic) vs green
  (meaning) program names.

**Data:** each image gets `anchor: etymology | shape | both` at fold time. Captions
stay literal; where a shape hook is shown, the note says so ("the glyph is a footed
bowl; the rack is a memory hook").

**Sourcing:** "both" images are often easiest to *make* — arrange and photograph
them, or generate them anchored to the glyph — rather than find. Own photos carry
the contributor's own licence.

## 4. Guises: across members, and within one member

A referent's images vary on two axes:

- **Across members** — the kinds a referent covers: 瓜 → cantaloupe, bottle gourd,
  pumpkin, cucumber. This is what the radical packs mostly are, and it runs into the
  superordinate problem in [category-referents.md](category-referents.md).
- **Within one member, across guises** — every way one thing turns up in the wild:
  pumpkin on the vine, at market, sliced, cooked, as soup, as a jack-o'-lantern, as
  seeds. Guises roughly follow a lifecycle: growing → whole → cut → prepared →
  product → cultural use.

Varied surface forms are what make a concept recognisable in new settings, and
guises double as hooks for compound words: 南瓜 → 南瓜汤 / 南瓜灯 / 南瓜子; 牛 → 牛奶 /
牛肉; 生 → 生日 / 生鱼.

**Data:** an optional `guise` tag (growing / whole / cut / prepared / product /
cultural) at fold time. No guise model until per-referent pages or the graph-SRS
need one.

## 5. Clip SVGs and content warnings

**Clip SVGs as the stylistic anchor.** `shared/referents/` already holds five CC0
clips of our own (fire, water, mountain, sun, moon). Each is a flat, rounded-square
tile in a small palette, and the /kangxi/ hero collage shows it next to the photos
(SVGs `contain`, photos `cover`). The direction is one clip per radical in that
style. The clip is the controlled, consistent face of the card; the photos vary
around it. A clip is the cheapest place to get a **both** anchor, since it can be
drawn to echo the strokes. Third-party clip art (e.g. Emojione 👅 for 舌, CC BY-SA)
is a stand-in until we draw our own.

**Archetype-coded images.** For human referents (面 face, 人, 女, 身), statues,
busts, masks and drawn figures isolate the attribute we mean (a face as such)
without inviting "why this person and not that one?" questions about who is shown.
They make good leads, and the SVG clip pass is the most neutral version of the same
idea. Photos of real, varied people stay in the pool and guise tiers, since
recognising the real thing is the point of transfer.

**Register: the lead sets the referent's tone.** A lead colours how the referent
feels, not just what it looks like. Revered or sacred referents (龍, 鬼, 示, 卜, 鬯,
鼎) need a lead in the register the culture gives them. Dragon kites and parade
dragons are true culture (舞龍), but as the first dragon a learner meets they read
as slapstick; the anchor wants the rain-bringing sage (Chen Rong's *Nine Dragons*,
temple ceiling dragons). Festive or comic images stay in the guise and sentence
tiers with a `register: festive|comic` tag at fold time. The audit covers the 214
leads and the keeps of sacred referents, no further: finer tonal nuance is the
learner's to pick up from reading and in the field.

**An artwork lead leans toward the language's own culture, and must read at a glance.**
When a Kangxi lead is a painting or sculpture rather than a photo, prefer one from
the Chinese (or Japanese) tradition: a tomb figurine or statue mid-stride for 彳 step
over van Gogh's *First Steps*. Western art isn't banned and stays in the other
tiers; it's just a weaker default for a radical's first picture. Heavy stylisation
(visible brushwork, abstraction) also counts against a lead, which has to read
instantly. A famous image overloaded with an English phrase (Aldrin's bootprint,
"one small step") is a sentence image, not a lead. (Owner, 2026-11-18, tiering 彳 60.)

**A modern lookalike counts when a period eye would name it at a glance.** "The
period is the locale" (the historical object first) bends where the referent is a
general kind rather than a specific old artefact. 車 is any wheeled, axled vehicle
that carries a load; a person of the period shown a car would say "an odd-shaped
cart", so cars, trucks and other vehicles are fair images. The test is that glance,
not the date: 斗 stays the ancient dipper because a modern ladle is a different
object, while 車 widens to anything on wheels. (Owner, 2026-11-18, tiering 車 159.)

The glance test decides whether an image *counts*; it doesn't pick the lead.
- **The ★ lead ties the shape to the referent:** the image a learner can see the glyph
  in, often a diagram or the period object. For 車, the chariot from above (box, axle,
  a wheel each end), which also carries the compounds that need the chariot: 軍 army,
  陣 battle line. A blurry period photo loses to a clear diagram.
- **Keep carries the living sense:** for 車, cars and other vehicles (汽车, 火车, 自行车).
- **Sentence carries the history:** period chariots and carts.

The test is permissive on its own (a period eye would call a container ship a boat,
but it's a weak lead for 舟), so the lead still has to show the glyph's shape.
(Agreed with the owner, 2026-11-19.)

This leans on an open question, what /kangxi is for. The owner's hindsight
(2026-11-19): a frequency-ordered list anchored on what people today take a character
to mean would have been easier to work with, with Kangxi arriving afterwards as a
deliberate supplement for etymology. Until that's settled, the lead/keep/sentence
split lets one image set serve both.

**Content warnings: opt-in photos.** Some referents are unpleasant to be shown
cold: raw meat (肉), and likely blood (血), insects and snakes (虫), corpse (尸) and
bones (骨). Each image gets an optional `cw` tag (`cw: raw-meat` …) at fold time.
A tagged radical shows its clip SVG by default and keeps the photos behind an
opt-in. Documentary death stays a hard reject; `cw` is for images that are true
to the referent but shouldn't be sprung on anyone.

## 6. Senses per language, and historical senses

A glyph can mean different things per language, or have shifted within one: 走 is
*run* in JP and classical CN, but *walk* in modern CN (run is 跑). Others met in QC:
赤 (everyday red in JP, literary in CN), 猪 (pig in CN, wild boar in JP), 貝 (cowrie /
money in CN, any shellfish in JP), 辛 (からい / つらい in JP; CN spicy is 辣).

- **Images attach to a sense, not to the glyph.** The sense model already scopes
  senses per language ([sense-model.md](sense-model.md)), so a card picks its lead
  image from the sense of the language it's shown in: a CN 走 card leads with a
  walker, a JP one with a runner.
- **Historical senses stay, labelled.** Don't filter them out: they explain fossils
  (逃走 flee, 奔走, 走马观花) and components (起 超 越). But they show as a labelled
  layer ("originally: run"), never as the lead, the same rule as shape hooks.
  Leaving the learner to discover the mismatch plants exactly the cross-language
  interference §2 is there to avoid.
- **Metaphorical extensions get sentences, not images.** A *separate* sense with its
  own concrete referent gets its own image: CN 面 noodles, 頁 page. A *metaphorical
  extension* of the core sense doesn't: JP 高い "expensive" is "the price is high".
  A price tag or a diamond depicts price or luxury, not height, so it binds the glyph
  to the wrong thing and dilutes the anchor. The same goes for 首都 (the "head" city)
  or 風 as "style". Such images still exist, but they attach to the word or sentence
  they depict (洋風 → a Western-style room; 首都 → a capital skyline), or sit as
  context images on the extended sense, never in the glyph's baseline pile.
  Two separate questions decide where a sense goes:
  - **How often it's used** decides whether the sense gets its own row on the glyph
    card. A frequent extension (JP 〜風 ふう "style", 高い "expensive") is shown as a
    sense in its own right, not hidden. A different reading (かぜ vs ふう) is a
    good sign that the sense has split off.
  - **Whether it can be depicted** decides what fills that row: a photo when the
    sense has a concrete referent of its own, otherwise sentences or a diagram.
  The index (the Kangxi atlas) and the glyph's lead stay on the core sense. The
  exception is a diagram that draws the mapping itself: one vertical axis where price,
  temperature or pitch (高い声) sits high or low covers the whole "up = more" family
  and teaches it once. Spend effort where the metaphor differs from the learner's L1
  (顔が広い "wide face" = well connected); English shares "high price", so that one
  is cheap.
- **Data:** each image gets `sense: cn | jp | both` and an optional `historical: true`
  at fold time. During QC, a note gives a per-language lead where they differ.

## 7. Meta-vocabulary: words that let the language explain itself

For teaching *within* one language (§1), a small set of words about language is
worth onboarding early, so that explanations can be in the target language from the
start. Each one is the target-language form of an annotation the cards already
carry:

| card annotation | CN | JP |
|---|---|---|
| in this context, … means … (sense switch, §6) | 在…里, …的意思是… | 〜では、〜という意味 |
| originally / now (historical sense) | 本来, 原来, 现在 | もともと, 昔は, 今は |
| looks like (shape hook, §3) | 看起来像, 像 | 〜に似ている, 〜に見える |
| same / different / not to be confused with (contrast sets) | 一样, 不一样, 别跟…搞混 | 同じ, 違う, 〜と間違えないで |
| compare (contrast sets) | 比较, 跟…比 | 比べる, 〜と比べて |
| part, component, radical (`composes`) | 部分, 偏旁, 部首 | 部分, 部首, 〜へん / 〜かんむり |
| situation, scene (scene mining) | 场合, 情况 | 場面, 場合 |

- **Swept in, not lectured.** The annotations are templated, so they repeat across
  hundreds of cards in the same few frames: 「釆は、足あとという意味」, 「采は、木の
  実を取るという意味」. Repetition across cards is the teaching; the meta-words
  arrive the way any other high-frequency word does.
- **L1 behind a hover, fading.** Early on, the template carries an L1 gloss behind
  a hover (§1, progressive disclosure). Once the meta-words are known, it drops.
- **Order:** these belong in the fast track (§1), right after the first plain
  nouns, because every later explanation leans on them.

### Taught by showing: contrast pairs

The meta-words themselves are taught **ostensively**, by pointing at referents rather
than by definition. A contrast pair puts two referent images side by side and varies
one attribute at a time:

> red apple | red door → 颜色**一样**，形状**不一样** / 色は**同じ**、形は**違う**
> red apple | green apple → 形状一样，颜色不一样 / 形は同じ、色は違う

- Highlight the attribute that's the same (and the one that differs) visually: a
  shared colour swatch, overlaid outlines. The sentence names what the picture
  already shows.
- One attribute changes per pair, so the pair is unambiguous. The attribute axes
  (colour, shape, size, material) are the ones the scene component's attribute
  picker already models.
- The same frame later carries glyph contrast sets: 辛 | 幸 → 一画だけ違う.
- **Drawn and interactive diagrams** carry attributes that photos only gesture at.
  A swatch grid shows a colour word's span (the 青 shades) more clearly than any one
  photo. Small JS demos can do for material and finish what the scene component's
  colour / shape / size picker already does: the same object switching matte ↔
  glossy, rough ↔ smooth, transparent ↔ opaque, with the word naming what changed.

### Grammar: concrete, or an example sentence

The aim for every explanation is **explicit, concrete, unambiguous, and bound to a
referent**: what changed, in what you can see. Abstract rule statements ("the
te-form of a godan verb ending in く…") are what to avoid.

- Where a point can be shown concretely, show it: a minimal pair of scenes, or
  sentences that differ in one place, with the difference highlighted.
- Where a rule is hard to state naturally, or isn't something you want to think
  through mid-sentence (conjugation, particles, measure words), don't state it.
  Give good, memorable example sentences, varying one thing at a time, and let the
  pattern be learned from them.

## 8. Sentences that teach something, and a tool that teaches how to learn

Feynman's point: you can learn the name of a bird in every language on earth and
still know nothing about the bird. A label drilled alone is that. So wherever
possible, a card's sentence also carries something worth knowing:

- **A fact about the referent:** 雀は米を食べる; 雨 runs to 梅雨 and when it falls.
- **The glyph's own story, stated as fact:** 集 is birds (隹) on a tree (木); 青 is
  a sprout over a mineral pigment.
- **History and broader principles**, where they fit the level: what cowries (貝)
  were used for, why 走 drifted from run to walk.

Constraints: the fact has to be true (generated facts are checked like any other
content), it must not push the sentence beyond the learner's level, and the target
word stays the point of the card. SRS lapse rates can show whether fact-bearing
sentences stick better than plain ones.

- **Elaborate the referent; skip side trivia.** Interesting but off-topic material
  lowers recall of the core (the *seductive details* effect, Harp & Mayer). "Sparrows
  eat rice" deepens what 雀 means. "麻雀 the game is named after the clatter of its
  tiles" is a second thing to learn; it belongs in a note, not the card sentence.
- **Readable or hidden.** A fact the learner can't yet read in the target language
  is noise on the card; until they can, it sits behind a hover (§1's cultural-note
  rule).

**The tool's conventions are content too.** Host characters (a memory bestiary),
contrast pairs, guise sets, labelled shape hooks and historical senses are learning
techniques in their own right. Used consistently, and named where the learner can
see them, they teach a learner how to learn as well as what to learn. Naming stays
ambient: a "why this works" note to open, never a tutorial to sit through.

**Improve the meta level, don't just extend.** Going from 214 items to 1,000 or
20,000 by repeating the same template multiplies its flaws. Between batches, look
for changes to the design that raise every card at once (a new anchor kind, a
better sentence rule, a diagram type) before adding more of the same. This is a
cadence, not a gate: ship the current cut, then improve the template, rather than
redesigning without end.

## 9. What we measure: don't over-reward the proxy

Lapse rates are a proxy for learning useful things, not the goal. A learner who has
kept ten sentences and eight facts about sparrows shouldn't be marked down for
forgetting the exact shape of 隹. The scheduler should reward useful knowledge, and
must never punish it by over-weighting the proxy.

- **Recognition first.** Most real use of a glyph is reading it inside words, and
  typing goes through an IME. Writing from memory is an opt-in track, not the
  default test.
- **The graph is evidence.** Reading 集 and 雀 in context shows 隹 is known, even if
  the bare 隹 card lapses. Evidence from compounds and sentences flows down to their
  components; a bare card that keeps lapsing while its compounds succeed is a weak
  card, not a weak learner.
- **Two uses of lapse data.** Comparing materials (which image or sentence sticks)
  is a good use. Scoring the learner is a poor one, and it never surfaces as
  "you're failing". Forgetting and relearning is how spacing works.
- **Measure transfer.** The truer outcome is understanding an unseen sentence built
  from known words; occasional probes of that are the real metric.
- **Precision where it's needed.** The exact shape matters where a confusable
  neighbour exists (辛 / 幸, 未 / 末, 己 / 已). Elsewhere, "roughly a bird on the
  left" is enough. The contrast sets mark where exactness matters.

## 10. Where the notes live

| what | where |
|---|---|
| per-image QC rationale (lead, dups, rejects) | pack-side `radical-notes.md` → folded into each image's `note` field |
| missing images, contrast sets, hand-offs | pack-side `fill-ins.md` → folded into fill-in tasks and `association` edges |
| design decisions (this kind of memo) | repo `docs/` |
| session-to-session progress | `orient` notes under `lang-pages/` |

The QC pack is git-ignored and holds contributor provenance; only the folded,
licence-clean result enters the repo.

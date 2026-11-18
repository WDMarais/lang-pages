# Kangxi radicals — round 2: what each radical still needs

**Status:** working draft (2026-10-25), from the data, not yet eyeballed radical by radical.
Round 1 is [`kangxi-radicals.md`](kangxi-radicals.md) (the sourcing sheet). This sheet says,
per radical, which of five things happens next: nothing, fold what we have, re-check the pool,
fetch more photos, draw an SVG, or accept that only a sentence can carry it.

**Where we stand.** About 1,400 images are on the site across the 214, and every touchstone
picked in the draft gallery is now folded (B). The draft also holds ~950 sentence-tier images and
~930 pool images that aren't on the site at all. Counts are as of 2026-10-25.

Counts are not quality. "Enough" means four or more images, not that each one was checked. The
known quality gaps are listed under A.

---

## A. Enough already (161 radicals): no action

Everything not named in B–F. Known exceptions, from earlier review:

- `tall` (高): all buildings. Add tall people, giraffes, a tall tree.
- `earth` (土): 3 photos of soil.
- `legs` (儿): 5 of 12 from one photographer. Thin later.
- `go` (行): the crossroads photos carry the form, not the meaning. Add people walking.
- Two-image tiles crop badly in the /kangxi/ grid: `cart` 車, `dipper` 斗, `leather` 革, `plow`
  耒. They're in C and D.

## B. Folded (2026-10-25): the draft's leftover touchstones

A draft-vs-site diff showed 59 picked-but-unfolded touchstones. Most of the gap was not real:

- **Past decisions never recorded in the draft.** 9 images had been moved or dropped by hand at
  fold time: the Kevin Gill planets (土 → `world`), 己's two duplicates of 自, the cow photo
  under 角, the leather photo under 皮, plus a clip-art icon under 豸. (A pine marten under 豸 is
*right*, not a slip: 豸 is the long-backed predatory beast of 豹 貓 豺 貂, and "badger" is only
the conventional English label. 貂 is the marten.) They're
  now `drop` in `draft/kangxi/notes.json`, each with its reason, so no later fold re-adds them.
- **Repeats the fold skips by itself** (same picture, or same source/title): ~20.

What was left, **32 images into 24 meanings**, is folded. None of the thin radicals moved much
(土 stays at 3 soil photos: the extra keep was the third planet), so they stay in C/D.

## C. Re-check the pool before fetching (20 radicals)

Thin (under 4 after B), but the draft already has candidates nobody promoted. Open
`/draft/kangxi/<n>/` in edit mode and tier the pool; fetch only for what's still thin after.

| # | | meaning | on site | pool | sentence-tier |
|---|---|---|---|---|---|
| 11 | 入 | enter | 2 | 8 | 5 |
| 22 | 匚 | box | 1 | 8 | 1 |
| 41 | 寸 | inch | 3 | 6 | 16 |
| 60 | 彳 | step | 3 | 7 | 0 |
| 63 | 戶 | door | 2 | **23** | 7 |
| 65 | 支 | branch | 2 | 9 | 11 |
| 66 | 攴 | tap | 2 | 8 | 1 |
| 68 | 斗 | dipper | 2 | 8 | 6 |
| 77 | 止 | foot (was: stop) | 2 | 5 | 5 |
| 113 | 示 | altar | 3 | 8 | 2 |
| 127 | 耒 | plow | 3 | 8 | 8 |
| 138 | 艮 | defiant (was: stopping) | 0 | 5 | 0 |
| 155 | 赤 | red | 3 | 11 | 7 |
| 159 | 車 | cart | 2 | **13** | 0 |
| 160 | 辛 | pungent (was: bitter) | 2 | 9 | 5 |
| 162 | 辵 | walk | 3 | 5 | 3 |
| 165 | 釆 | distinguish | 0 | 8 | 0 |
| 166 | 里 | village | 3 | 10 | 0 |
| 178 | 韋 | tanned leather | 2 | 8 | 3 |
| 180 | 音 | sound | 2 | 10 | 5 |

Motion radicals here (入 彳 止 辵) and 匚 are also in E: if the pool is weak, don't fetch, draw.

## D. Fetch brief (photos)

Concrete things that are thin and have little left in the pool, plus the quality gaps from A.
Same process and licence rules as round 1 ([`../referent-sourcing-brief.md`](../referent-sourcing-brief.md)).

| # | | meaning | what to look for | traps |
|---|---|---|---|---|
| 67 | 文 | pattern; tattoo (H) | a woven or painted pattern, a tattoo | a page of writing (the modern sense) |
| 177 | 革 | leather | raw hide, a tannery, a leather offcut | finished shoes and bags (that's the product) |
| 189 | 高 | tall | a tall person beside a short one, a giraffe, a tall tree | more buildings |
| 32 | 土 | earth; soil | a handful of soil, a ploughed furrow | the planet |
| 144 | 行 | go | people walking along a road | the crossroads (already there) |
| 159 | 車 | cart | any wheeled load-carrier: hand-cart, ox-cart, also cars and trucks (owner, 2026-11-18); the chariot from above as an SVG | tight crops; blurry museum shots |
| 68 | 斗 | dipper | a long-handled ladle or grain scoop, side-on | the Big Dipper (pun) |
| 127 | 耒 | plow | a wooden hand-plow, side-on, whole length in frame | tractors |
| 41 | 寸 | inch | a thumb against a ruler, a 1-inch mark | the word "inch" printed on the rule |
| 58 | 彐 | snout | a pig's or dog's snout, close up | a whole animal (the snout must be the subject) |
| 186 | 香 | fragrant | someone smelling a flower; incense smoke rising | perfume adverts |

Only after C: 戶 door, 支 branch, 示 altar, 赤 red, 里 village, 韋 tanned leather.

Side-on, whole object in frame is the recurring ask: long objects in two-image tiles get cut.

**Traps found while tiering the C pools (2026-11-18).** Most were an English label
standing in for the radical's sense. Give each search a one-line sense, not the label:
- **English puns and names:** Rhododendron 'Glowing Embers' for 赤, pub signs "The Ox &
  Plough" for 耒, "Chinese Village" chinoiserie in Russia for 里, a "First Step" sign
  for 彳, the Enter key for 入.
- **English text in frame:** STOP signs for 止 (five), "Stopping" bus signs for 艮, "Welcome
  on Board" mats for 入, "inch" rules for 寸. Text maps straight back to the gloss.
- **A nearby idea instead of the sense:** 艮 read as "stop" (the trigram's keeping still)
  when 說文 has 很也, glaring back; picking/harvest for 釆 (that's 采); ox ploughs for 耒
  (that's 犁); a planet for 土; fists for 攴 (a hand *with a rod*).
- **Places with the word but not the thing:** a film set, a museum room, a memorial stone,
  a bombing-test mock-up, all for 里.
- **Western art as the only artwork:** fine in the pool, but an artwork lead should lean
  Chinese (docs/anchoring.md, Register).

## E. Make these SVGs (four families + a few one-offs)

These are radicals where a photo can't isolate the meaning but a diagram on a fixed plane can.
Each family is ONE parametric drawing with a few settings, like the /scene/ module, not one
hand-drawing per radical.

This doesn't reverse the 2026-10-21 decision (no diagrams *for* the Kangxi 214; design them for a
modern teaching set). The families below are general-purpose: counts, openings, motion paths and
comparison serve any teaching set, and the radicals are just their first users.

1. **Count** — 一 二 八 十 (and 比 compare). A row of *n* identical things, shown against its
   neighbours (1 | 2 | 3) so the number, not the object, is the variable. /scene/ already draws
   counts 一…六; extend to 八 and 十. The picked photos (one bird; two ducks…: 一 7, 二 15, 八 4,
   十 5) fold in after as extras. 八's older sense, "divide", gets a split-apart pair.
2. **Openings** — 匚 open right, 凵 open top, 冂 open bottom, 匸 hiding enclosure, 囗 closed,
   冖 cover, 宀 roof, 亠 lid, 勹 wrap, 襾 cap. One box whose open side (or covering) is the
   setting, with something inside. A fixed page plane is the point: "open on the right" only means
   something on a diagram (your 匚 note).
3. **Motion** — 入 enter, 夂 go, 夊 go slowly, 廴 stride, 彳 step, 辵 walk, 癶 footsteps,
   至 arrive (走 run, 行 go have photos; 止 is a foot now, section H). One animated walker on a
   path, varied by: through a doorway (入), an arrow landing on a mark (至), slow (夊), long steps
   (廴). This is the one place a diagram beats photos outright: the movement radicals overlap,
   and only a shared drawing can show the differences side by side.
4. **Comparison** — 比 compare, 大/小, 高 tall, 長 long. Two of one thing differing in one
   attribute. /scene/'s size settings already do most of this.

One-offs (briefs from the 10-22 review, in `notes.json` private notes):

- 弋 — a peg/stake, plus an arrow on a cord (弋射). "Shoot" only with the cord; a plain arrow is 矢.
- 舛 — two feet pointing apart / a tug-of-war.
- 辰 — sunrise, with a clock or rooster.
- 鬯 — an altar with a wine vessel.
- (方 moved to photos: its original sense is two boats lashed together, section H.)

**Strokes** 丨 丶 丿 乙 亅: no SVG needed. The card already animates the stroke, and the stroke
*is* the referent. The calligraphy keeps (亅 14, 丶 3, 乙 3, 丨 1) can fold as extras; 丿 has none.

## F. Sentence only (no stand-alone picture)

Grammar words and abstractions. Set `ceiling: sentence` in edit mode and stop looking for photos;
these get their meaning from [informational sentences](../anchoring.md), one true checkable
sentence each.

厶 private · 己 oneself · 无 not · 毋 do not · 氏 clan · 艮 defiant ·
釆 distinguish · 非 wrong · 用 use — already set: 言 · 辰 · 鬯. (Section H moved 又, 自 and 而 out:
they are a hand, a nose and a beard now, and want photos.)

Sound referents (音 sound, 曰 say, 言 speech) want an audio clip more than a picture; that's the
`sound` representation, for later.

## G. The backlog nobody is using

~950 **sentence-tier** images: pictures where the referent is present but not the subject (a cat
on a roof, for 宀). They're wrong as referent leads and right as **sentence prompts**: each one is
a scene a true sentence can describe. Largest: 屮 30, 人 28, 几 24, 刀 23, 乙 23, 火 21, 山 20.
Keep them out of the referent sets; they're the seed corpus for the sentence surface
([scene sentence-mining](../anchoring.md)).

~930 **pool** images: never tiered. Only the C rows are worth reviewing; the rest can stay.

## H. Our labels against the sources

Run `python3 data/refs-report.py` (sources: `python3 data/fetch-refs.py`). It sets each radical's
`meaning` beside Wiktionary's senses, the 說文解字 entry and GF 0011. The list below is
DECIDED 2026-10-25: Kangxi cards show the original sense, with a note on modern use;
the modern senses get their own pass later. APPLIED to the 14 radicals below that have a
separate modern sense (又 自 而 止 疋 豆 歹 方 文 干 隶 艮 辛 儿), as `senses.cn` entries the
spine points at ([sense model](../sense-model.md)). Their photos of the modern sense stay,
as a second section on the card. The rest, APPLIED the same day: 豸 is a plain relabel
(r:badger renamed to r:long-backed-beast, its 11 photos moved with it); 金 metal and 幺 tiny
are original senses like the 14 (the gold and thread photos stay, as the second section; 幺
rejoins 小小's r:tiny); 冂 keeps its shape label and gains a 說文 note. Where the sources agree with our label (尢 lame
is 說文's 曲脛, 彐 snout is 豕之頭, 禸 track is 獸足蹂地), it is not listed.

**The label is a borrowed or later sense, and the original is a concrete thing.** These move out
of F (or out of "abstract") and want pictures of the original:

| # | | ours | the original (source) |
|---|---|---|---|
| 29 | 又 | again | right hand (說文 手也) |
| 132 | 自 | self | nose (說文 鼻也) |
| 126 | 而 | and then | beard, cheek hair (說文 頰毛也) |
| 77 | 止 | stop | foot (說文 以止爲足; Wiktionary's first sense) |
| 103 | 疋 | bolt of cloth | foot, lower leg (說文 足也; Wiktionary "foot") |
| 151 | 豆 | bean | stemmed food vessel (說文 古食肉器也; Wiktionary's ritual bowl) |
| 78 | 歹 | death | bone remains (說文 𠛱骨之殘; Wiktionary's first sense) |
| 70 | 方 | square | two boats lashed side by side (說文 併船也) |
| 67 | 文 | script | pattern, tattoo (Wiktionary: original form of 紋; 說文 錯畫也) |
| 51 | 干 | dry | shield; to offend (說文 犯也; Wiktionary). "Dry" is 乾, merged in simplification |

**The label is wrong or too narrow:**

| # | | ours | the sources |
|---|---|---|---|
| 153 | 豸 | badger | long-backed beast, ready to pounce (說文 獸長脊…; Wiktionary). The radical of 豹 貓 豺 貂 |
| 160 | 辛 | bitter | pungent, spicy (說文 味辛; Wiktionary). Bitter is 苦 |
| 167 | 金 | gold | copper, metal (Wiktionary's first senses) |
| 171 | 隶 | slave | to reach, catch up from behind (說文 及也). "Slave" is 隸, which borrowed it |
| 138 | 艮 | stopping | defiant, glaring back (說文 很也); the trigram "mountain/stillness" is the *I Ching* sense |
| 10 | 儿 | legs | person, as the lower form (說文 古文奇字人也); modern 儿 is the child of 兒 |
| 52 | 幺 | short thread | tiny (說文 小也) |
| 13 | 冂 | open enclosure | the far borderland (說文 林外謂之冂…象遠界也); keep the shape label, note the sense |

**The label is an ordinal or cyclical sign, and the origin is unclear:** 乙 second (說文: a sprout
pushing out crookedly), 辰 morning (an earthly branch; 說文 震). Keep them as sentence-only.

**GF 0011 status.** The report's GF column checks the glyph and its simplified form only. A "—"
does not always mean "not a modern radical": several Kangxi radicals are main radicals under
another spelling (乙 → 乛 #5, 爿 → 丬 #45, 辵 → 辶 #49, 艸 → 艹 #30, 网 → 罒 #107, 襾 → 覀 #126,
玉 → 王 #61). The rest (二 入 匸 士 夊 曰 爻 玄 用 禸 行 鬯 黹) have no radical of their own in GF 0011; their
characters are indexed under other radicals.

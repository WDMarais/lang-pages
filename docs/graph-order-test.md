# Graph-anchored sentence test: design spec

Status: interview complete 2026-11-22 (case interview, started 2026-11-21). Committed 2026-11-22. Board:
`board/lang-pages-kangxi/direction-plan-2026-11-21.md`. Background: the follow-up review
`notes/lang-pages-kangxi/direction-review/2026-11-21-followup.md` (section B2), and
`docs/deck-design.md`.

## Settled before the interview

- Review timing is FSRS in both arms. The scheduler is a commodity and is not under test.
- SRS is for anchors: one scored item per word, several faces (image, sound, stroke order)
  and one anchor sentence that is shown, not drilled. Grammar and integration reading sit
  outside the test.
- Both arms use the same card template and run interleaved in the same daily sessions.
- The words come from concrete domains agreed in advance, are pretested as unknown to the
  learner, and are matched so the arms are equally picturable (no 大象 vs 通货膨胀).
- The stop rule is written down before the test starts.
- Simulation sizes the test; it cannot show the hypothesis is true.

## What is under test (decided 2026-11-21)

- **Word order is plain frequency order in both arms.** Ordering is not the variable.
- **The variable is how the graph picks the anchor sentence.** The new word should stand
  alone: every other word in its sentence is one the learner knows well and is not
  currently reviewing. Known-well means recalled reliably; not currently reviewing means
  not due this week, so the sentence doesn't prime a scored recall.
  - Example: a picture of an elephant with "an elephant is among the largest mammals on
    Earth", where Earth, mammal and among are already well known, so elephant is the only
    new thing.
  - Or: "an elephant is a big animal with large teeth, which we call tusks."
- This replaces the report's arm G (parts-first ordering plus confusables taught
  together) and the earlier "parts first, confusables spaced apart" version.

## Out of scope: separate tracks

- **Navigation in the language** (user's idea, 2026-11-21): the site's own buttons and
  links (返回, 下一个, 搜索, 设置 …) become early SRS words, so moving through the site is
  using the language. The action itself is the referent. The words are excluded from the
  test pool: they get constant exposure outside reviews, which would swamp either arm.
  They run as their own track, with every exposure logged.
  - Worked example: Pandanese's review report, a sparse page with "Review report", "You
    scored 100%", "1 card answered correctly", "Streak", "Current: 114 / Longest: 384"
    and "Go back to the dashboard". Its words (复习, 报告, 你, 得分, 答对, 张, 卡片,
    当前, 最长, 返回 …, exact CN/JP wording to be checked with the tutor) would be
    onboarded early. The site's own report then uses them. Numbers, bars and card
    thumbnails carry the meaning until the words do.
  - Behaviour: before a chrome word is introduced, the element shows an icon, number or
    bar only, never an English label (referent-first). Once the word's card is
    introduced, the label appears in the target language.

## A. Word pool and pretest

- **Chinese only (2026-11-21).** A Japanese repeat comes later with other word sets, as
  a comparison and a check for confounders.
- **The general rule: anything distinctly or originally Chinese, or strongly tied to
  China and Sinitic culture, qualifies, whatever its domain.** It can be an invention, a
  discovery, a plant, an animal, a musical instrument, a place or a route. Examples:
  - 纸, and the 文房四宝 (笔 墨 纸 砚);
  - 卫生纸;
  - 丝绸之路;
  - 指南针, 算盘, 风筝, 瓷器, 筷子;
  - 二胡, 古筝;
  - 熊猫, 牡丹, 荷花.

  Such items are picturable or easy to make concrete, Chinese in origin or association,
  and each carries a story.
- **Modern technical and industry terms stay out of the test** (晶圆, 光刻机, 芯片;
  semiconductor work in Taiwan). They are much less picturable. Most are calques of
  English terms, so the concept arrives through English anyway. And they are hard to
  match against animals or food. They are a good later band or track, where the story
  of the industry is the hook.

- **Domains (2026-11-21):** animals, food and drink, buildings and places, vehicles, and
  plants and flowers, possibly clothing. They were chosen because the referent can be
  clearly Chinese (or Japanese): 孟加拉虎, 猴子, 牡丹, 荷花, 东方明珠. That lets the word
  be thought of directly in the language instead of through English (memory
  `culturally-embedded-referents`).
  - Clothing is in doubt: everyday clothing is westernised, and the distinctly Chinese
    pieces (汉服, 旗袍) are rare.
- **"Chinese-ness" is a matching variable.** Culturally specific items run lower in
  frequency, and some are proper names. Each arm gets the same mix of culturally
  specific and generic items.
- **Loanwords are a candidate source, but excluded from the test or balanced across the
  arms.** Examples: words that went into English or other languages from Chinese (tea
  茶, ketchup, kumquat 金橘, lychee 荔枝, ginseng 人参, kowtow 叩头, kaolin 高岭 —
  etymologies to verify), and industry terms that trace back to Chinese (tea grades
  such as oolong 乌龙). A known English cognate gives a sound bridge that makes the
  word easier, which would confound the arms. They are good hooks for a separate
  track.
### Pretest

1. Automatic filter: drop words in the learner's WaniKani or Pandanese history, class
   word lists, or the site's studied words.
2. Recognition pass on the rest: characters only, no picture or pinyin. The learner rates
   each word "know it", "sort of" (recognise it, or can guess from the parts) or "no idea".
3. Only "know it" is excluded. "Sort of" and "no idea" both go in. The rating is recorded
   and balanced across the arms. Why (user, 2026-11-21): with this writing system a new
   character is rarely a complete blank, and "no idea" turns into "sort of" after one
   sighting anyway, so the line between them is not worth excluding on.

## B. Matching and assignment

Agreed 2026-11-21.

- **Balanced on:**
  1. domain;
  2. frequency band;
  3. culturally specific vs generic;
  4. picturability (concreteness norms where they exist, otherwise the learner's
     judgement);
  5. length in characters;
  6. total stroke count;
  7. the number of the word's parts the learner already knows (graph `composes` plus
     known-set);
  8. pretest rating ("sort of" or "no idea").
- **Not balanced on:** tone or sound difficulty. It matters more for production than for
  recognition.
- **Assignment:** pair the words that are closest on these variables, then flip a coin
  per pair for which arm each goes to. Neither the learner nor the agent chooses arms.
  - Same pool every time → same pairs (deterministic pairing).
  - The coin flips are recorded with a seed, so the assignment can be reproduced and
    checked.
  - An odd word with no close pair is left out of the test.
## C. Arms

- **Arm G (graph-picked):** the new word's card shows the sentence the graph picks for
  this learner: other words known well and not currently under review.
- **Arm C (canonical):** the new word's card shows one fixed sentence, written once, the
  same for every learner (the "this character's sentence" idea). Chosen 2026-11-21 over a
  random pool sentence or no sentence, because it is the realistic alternative.

### Sentences: one candidate set per word, held in the graph

- Each test word has the same 3–5 checked candidate sentences, whichever arm it lands
  in. Both arms draw from the same set, so sentence quality is equal and only the rule
  for picking differs.
- The candidates are the word's sentence nodes in the graph. The canonical sentence is
  one of them, marked as canonical in the graph, not kept in a side list.
- Arm C shows the canonical one, chosen before the test without reference to any
  learner's known-set.
- Arm G shows the candidate that best fits this learner at the moment the word is
  introduced.
- **When no candidate fits (2026-11-22):**
  - Arm G shows the closest fit: the candidate with the fewest unknown words or words
    under review.
  - The fit is logged for both arms, including how well arm C's canonical sentence
    happens to fit. The analysis can then look at fit against review cost in both arms,
    not just compare the G and C averages.
- **Pool design should make good fits automatic (user, 2026-11-22).** Candidate
  sentences share a base vocabulary, not literal frames. They are varied, informative
  sentences that draw on a common stock of well-known words:
  - "猫是一种小动物"
  - "狗是哺乳动物"
  - "仓鼠是温血动物"
  - and so on.

  Fixed frames are used only where they are natural.
  - The base vocabulary (小, 动物, 哺乳动物, 温血 …) is never under review in the test.
    It snowballs: the first few base words may be new, then they are known.
  - The navigation and report words (the UI onboarding track) feed it. They are seen
    every session, so they become well known fastest.
  - G's strict rule therefore stands: other words must be known well and not under
    review. The shared base satisfies it by design.
  - Caveat: if every candidate draws on the same base, G and C fit about equally well.
    The difference then lives in the less common fact words. The fit log shows how big
    that difference really is.

### Principle: learning efficiency vs tracking efficiency (user, 2026-11-22)

- **The tension.** Some ways of making learning efficient make it hard to track what
  was learned. Overlap between items helps memory but blurs which review moved which
  item, rather like a measurement that disturbs what it measures. Examples are the
  pretest exposure and words seen inside other cards' sentences.
- **The user's view:** keeping the items under review non-intersecting gives each
  review a clean signal about one item. That makes the whole system (scheduler, patches,
  sentence choice) improve faster in the long run, even if it costs some short-term
  learning.
- **How the design applies it:**
  - Overlap is allowed only in the stable layer: the base vocabulary and navigation
    words, which are well known. Their extra exposures are logged but barely move their
    review state.
  - Items in flight (under review) are kept apart. That is G's rule, plus confusables
    spaced apart.
  - Deliberate overlap and integration (grammar, dialogues, reading) live outside the
    SRS, on integration surfaces (memory `atoms-vs-integration-surfaces`).
- Words seen inside sentences count as exposures for those words in the log.
- Learner-written or LLM-written sentences per learner are not used in the test: that
  would add a second variable.

## D. Card faces

Proposal, to confirm. One scored item per word. Faces are drawn in rotation from:

1. picture → word (recall the word or its sound);
2. word (characters) → picture choice and meaning;
3. audio → word;
The anchor sentence and its audio are shown on the back of every face and are never
blanked out.

**Stroke order is not a card face (2026-11-22).** It is its own subsystem, built up from
strokes and radicals (component yield; memory `handwriting-component-aid`), not a naive
stroke order per word card. It stays out of the test. A word card may show the animation
as display only, unscored and the same in both arms.

**Cost estimates (rough; about 5 reviews per card in its first month):**

| setup | per day |
|---|---|
| one score per word, 12 new a day | ~60 reviews, ~15 min |
| two scores (recognition and recall), 12 new a day | ~120 reviews, ~25 min |
| four faces including tracing | ~70 min (moot now that stroke order is out) |

## E. Sessions and logging

- **Budget (2026-11-22):** about 40 minutes a day, 7 days a week. That covers the test
  (~25 min) plus the navigation track and slack. It was raised from 30 minutes to fit
  two scores per word.
- **Pace:** 12 new test words a day, in a balanced mix of the two arms. 240 words (120
  per arm) are introduced in about 20 days. Each word then needs a further 28 days of
  follow-up, so the test runs about 7 weeks in all.
- **Two scored items per word (2026-11-22):**
  - *recognition*: characters → meaning and sound;
  - *recall*: picture or audio → the word.
  
  Each has its own FSRS history. A log line records which face was shown on each
  review. Why: recognition and recall come apart (you can know 荷花 on sight but not
  produce it from a picture), and the anchor sentence may help one more than the other.

### Hot-patching cards (user requirement, 2026-11-21)

- Cards can be patched while the test runs. Example: a card that won't stick, or that
  collides with another, gets its accepted answers or its "what counts" reworded. This
  comes from WaniKani and Pandanese, where a slight change to what counts would have
  avoided collisions.
- Rules (agreed 2026-11-21):
  - Every patch is logged with a time, the card, what changed and why.
  - Both arms may be patched in the same ways.
  - Anchor sentences are otherwise locked during the test, because they are the
    variable.
  - **Exception: a broken sentence is fixed.** Broken means wrong, unnatural, or flagged
    by the tutor.
    - The fix applies to that sentence everywhere it appears, in both arms, and is
      logged.
    - If the broken sentence is in a word's candidate set, its replacement goes into
      that set for both arms.
  - The patch count per arm is itself a result: if one arm produces more leeches or
    collisions, that's evidence.
  - Results are reported with and without the patched cards.

### Operational defaults (agreed 2026-11-22)

1. **Missed days:** FSRS carries on as normal; missed days are logged, and nothing is
   replayed.
2. **Outside exposure:** a test word met in class or elsewhere is flagged by the learner
   and logged. Results are reported with and without those words.
3. **Pool size:** about 320 words are pretested so that about 240 survive matching.
4. **Device:** one browser only until there is sync, so localStorage holds the whole
   history.
5. **Pilot:** one week before the real test, to check timings and logging. The
   section H alphabet decks are the pilot (amended 2026-11-22). They replace the
   earlier plan of 20 throwaway Chinese words.

## F. Metrics, duration and stop rule

Agreed 2026-11-22.

- **Only the sentence-picking rule is under test.** Everything else on the card is the
  same in both arms: images, faces, audio, the stroke animation.
  - The test doesn't measure whether this card design beats a standard deck. It
    measures whether, with identical cards, a graph-picked anchor sentence makes
    reviews cheaper.
  - The value of the card design is a separate question for later.
- **Primary metric:** review cost to stability. Total review seconds per scored item
  until FSRS stability passes about 21 days. It is measured separately for recognition
  and recall, and compared per arm.
- **Secondary metrics:**
  - the day-28 test on unseen sentences;
  - lapses in the first 28 days;
  - first-review success;
  - patch count per arm.
- **Stop rule, written before the start:**
  - **G wins** if it cuts review cost to stability by 25% or more, on either
    recognition or recall, and doesn't lose on the day-28 test. Then graph-picked
    sentences become the default.
  - **Otherwise** canonical sentences stay the default. The graph keeps its other jobs
    (gating, display, navigation).

## G. Other languages: one framework, many instances (2026-11-22)

Chinese is instance 1. The user's longer aim includes the UN six (Arabic, Chinese,
English, French, Russian, Spanish) and other writing systems (Hebrew, Mongolian,
Devanagari/Sanskrit, Thai, Telugu). The test is designed so that only a **language
profile** changes between instances; the arms, metrics, stop rule, patch rules and
logging stay the same.

A language profile supplies:

- **Script units and their subsystem:** CN strokes → components (the stroke-order
  track); Cyrillic, Arabic and Hebrew letters and their joined forms; abugida
  consonant-vowel units and conjuncts (Devanagari, Thai, Telugu); Mongolian's vertical
  script.
- **The parts relation behind "parts already known":** `composes` for CN; for Arabic and
  Hebrew, root plus pattern (k-t-b); for Russian, stems and affixes.
- **Culturally specific referents:** e.g. Russian берёза, самовар, матрёшка; Arabic
  dates, oud, falcon, dhow (to be chosen with the user).
- **The pretest source:** prior history (WK/PD for CN/JP); none for a true beginner.
- **The navigation and report words:** the UI onboarding track in that language.
- **The base vocabulary layer** for sentences.

Why true-beginner languages are valuable here:

- Russian and Arabic (with only brief past forays into their alphabets) give a clean
  pretest. Nothing comes from WaniKani, Pandanese or class, so the outside-exposure
  confounds of the Chinese run mostly disappear.
- Comparisons stay **within a language** (G vs C inside Russian, inside Arabic). Across
  languages, a result is a replication, not a comparison: languages differ in difficulty
  in too many ways to compare approaches between them directly.
- A Russian-and-Arabic pair could each run with a different approach as a deliberate
  second experiment, but only once the Chinese run has settled the method.

Open for later, not decided:

- The repo's substrate is glyph-centred (`data/symbols/<glyph>.json`). For an
  alphabetic language the symbol layer is small (33 Cyrillic letters), and the words and
  morphemes carry the structure. That stretches the schema, and it is a design question
  for the dataset-primitives step (plan step 4), not for this test.

**When to start a second language (agreed 2026-11-22).** A Russian or Arabic instance
starts only when all three hold:

1. The pilot week is done (the section H decks).
2. The first 2–3 weeks of the real Chinese test have run cleanly: logging, timing and
   matching work, with no structural patches needed.
3. A native-speaker checker exists for that language. The Chinese tutor plays this role
   for Chinese.

Until then: section G stays the frame, and the code stays free of Chinese-specific
assumptions. Alphabet and place-name study in Russian and Arabic runs as the
exploratory track in section H. That track is not a G-vs-C instance.

Why not now:

- **The 40-minute budget is used up.** A parallel language halves the words per arm, and
  then neither run can detect the 25% effect.
- **A true beginner needs a head start.** Weeks of script and base vocabulary come
  before any test words.
- **Content checking is the bottleneck.** Without a checker, unchecked sentences pile
  up.
- **Debug the machinery once,** in one language.

## H. Exploratory atoms track: Russian and Arabic (agreed 2026-11-22)

A second, smaller track runs alongside the Chinese test. It asks, speculatively, what
works for this learner on **brand-new atoms**. Chinese can't answer that cleanly any
more, because too much is already known.

**Status:** exploratory. It has no stop rule and no 25% bar. Its events go in the same
log, in the same shape, so the results can be compared later. It is not evidence for
the G-vs-C question.

**Budget:** about 20 minutes a day, on top of the Chinese 40 (about 60 minutes in all).
Two languages at about 10 new cards a day settle to roughly 5–10 minutes of reviews
each.

**Languages:** Russian (Cyrillic) and Arabic. Why this pair:

- Both are UN six languages.
- The two scripts are far apart, so they interfere little with each other.
- Not Hebrew together with Arabic: both run right to left and have related letter
  names. Not two abugidas together either (Thai with Telugu).
- Cyrillic also gives a built-in probe of interference with Latin (Р, Н, В, С).

**Content: about 100 cards per language, local referents only.** Places are endonyms,
the language's own names, with a map as the referent. They are not loanwords for
foreign places.

- **Arabic:**
  - the 28 letters (positional forms as faces, not extra cards);
  - the 22 Arab League countries;
  - about 30 major cities;
  - about 20 sites (مكة, البتراء, الأقصر …).

  The article ال comes up throughout, so the deck teaches it along the way.
- **Russian:**
  - the 33 letters;
  - about 40 Russian cities and regions;
  - rivers, lakes and sites (Волга, Байкал, Кремль …);
  - neighbouring Slavic endonyms (Україна, Беларусь, Польша).

  The language profile marks stress.

**Sub-question, logged per card:** endonyms that sound like their English name vs those
that don't.

- **Close:** Москва (Moscow), Новосибирск (Novosibirsk), بغداد (Baghdad), دمشق
  (Damascus). These mostly test decoding.
- **Different:** مصر (Misr, Egypt), المغرب (al-Maghrib, Morocco), الجزائر (al-Jazā'ir,
  Algeria), Петербург (Peterburg; St Petersburg in English). Only the map can anchor
  these; English can't.
- The question: do the close cards stabilise faster, and by how much?

**Method comparison: within each language, never between them.**

- Items in each language are split, matched and coin-flipped as in section B, between
  two card variants. Language and method are never confounded.
- The second language is a replication.
- The variable is chosen before the start. Candidates:
  - audio-first vs glyph-first;
  - map plus name vs name alone;
  - letter-by-letter decoding vs whole-word.

**Checking:** letters, sounds and proper nouns are checked against standard references
(Wiktionary, national gazetteers). The native-checker condition in G is for sentences,
and this track has none.

**Order of work:**

1. Build the scaffolding on these two decks: plan steps 1, 4 and 5 on a tiny set (event
   log, set manifest, language profile, review page).
2. Run them for one week as the pilot (operational default 5).
3. Start the Chinese test once the machinery holds.
4. Keep this track running at about 20 minutes alongside it.

The Chinese test stays fair whatever extra fatigue this track adds, because both of its
arms run on the same days.

## Technology recommendation

These choices come from the cases above. No axis pushes hard toward anything exotic.

- **Review page: plain JavaScript in the existing static site, using ts-fsrs** (a new
  dependency, approved for when step 5 arrives). Why:
  - one learner on one browser (operational default 4);
  - live hot-patching of cards (E);
  - per-review timing for the primary metric (F);
  - the site is static and deploy is build-free.

  The event log lives in localStorage, with export and import so the data can leave the
  browser for analysis and backup.
- **Event log is append-only.** Every state (FSRS per scored item, known-set, fit) is
  rebuilt by replaying it. This is the shape of problem-instantiation-tool's ledger,
  copied, not shared code. Why:
  - patches and sentence fixes must be auditable (E);
  - the analysis must report results with and without patched cards and flagged words
    (E, defaults 2).
- **Offline Python, run with `uv run` and inline deps:** matching and the seeded coin
  flip (B), simulation for sizing, and the analysis (F). Why:
  - the stop rule is fixed before the start, so assignment and analysis must be
    deterministic and reproducible from a seed and the exported log;
  - the repo's data tooling is already Python.
- **Language profiles are data files, not code paths (G).** The only per-language logic
  is the parts relation (`composes`; root and pattern; stem and affix). Keep it behind
  one function per language.
- **Tension, resolved:** the arm G picker needs the known-set at the moment of
  introduction, so it runs in the browser. The candidate sets and the fit scoring rule
  are prepared offline and shipped as data, so both arms see the same pool and the
  rule can be tested deterministically in Python.

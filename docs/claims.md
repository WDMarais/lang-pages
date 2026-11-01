# Claims: sourced sentences about real things

A **claim** is one short, true, checkable sentence about one or more referents, plus the
source it was checked against. Claims are the "facts" half of the informational-sentences
idea: the word anchors come from referent images; the claims say something real about
those referents. Learners pick up the world as well as the labels.

They are bite-sized atoms meant for SRS and for fact-atlas cards. Keep each sentence
simple: one fact, class-level grammar. Grammar practice and flourish belong on the
integration surfaces (dialogues, reading paragraphs), not here.

## Source: `data/claims.json`

```json
{
  "id": "return-seven-days",
  "about": ["consumer-law", "return-no-reason"],
  "cn": "网上买的东西，七天以内可以无理由退货。",
  "en": "Goods bought online can be returned within seven days, no reason needed.",
  "source": {
    "url": "https://…",
    "quote": "the source's own wording, copied verbatim",
    "grade": "official"
  }
}
```

- `id`: stable kebab-case, never renamed.
- `about`: referent slugs in `data/referents.json`.
- `cn`: the sentence. `en`: a gloss for the English toggle only.
- `say` (optional): what the voice reads, when TTS would misread `cn` (3·15 is read
  三一五, not 三 十五). The audio key comes from `say` when it is present.
- `source.grade`:
  - `official`: read in an official text, such as a law reproduced on a government site.
  - `secondary`: agreed across reputable secondary sources (news, Wikipedia).
- `source.quote`: the exact words checked against, copied from the source. Never a
  paraphrase.

A claim may instantiate its source: the law says 鲜活易腐, the sentence says
容易坏的新鲜东西. Don't go beyond it, though: if the law says "at least 500", the
sentence doesn't say "500".

## Real-world entities as referents

An organisation, a place, a law, a rule, a hotline, an event or a person is an ordinary
referent in `data/referents.json`, with an optional `category`. The categories are
`org`, `place`, `hotline`, `law`, `rule`, `event` and `person`. These referents carry
images like any other, including CC BY-SA photos credited as usual. Such a referent may
have no word yet: the claim is what brings it into the graph.

## Build

- `build-graph.py` emits a `claim` node `c:<id>` with `cn`, `en`, `source` and
  `audioKey`, plus an `about` edge to each referent. It mints a referent node from
  referents.json when no word denotes that referent yet, and stamps `category`.
- `gen-audio.py sent-bank` voices each `cn` into `audio/sent/<audioKey>.mp3`, keyed by
  `phonetics.sentence_key`.
- `check-source.py` rejects a claim with no id or a duplicate id, an unknown referent,
  no sentence, a non-https URL, an empty quote, or an unknown grade. It also rejects an
  unknown referent `category`.

The first set comes from the 不满 theme (`docs/subjects/bu-man-facts.md`).

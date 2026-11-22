#!/usr/bin/env python3
"""Build the atoms decks: data/atoms/<lang>/letters.json → atoms/<lang>/deck.json.

An atoms deck is the exploratory track of docs/graph-order-test.md section H: letters
of a new script (later, local place names), each item scored on two faces. The
generated deck.json is the set manifest the browser reads (/srs/, /atoms/<lang>/). It
holds the language profile, the items in teaching order and their scored face ids.

Anchors: every letter carries supporting words, shown on its card and page from the
start. They are NOT scored or scheduled: they anchor the letter, and the review page
logs them as exposure only. The build computes each anchor's **fit**: the share of its
other letters introduced earlier in the order. That is the same idea as the spec's
"other words already known" (section C), at letter scale. Fit is informational; a low
fit is allowed.

Gate (errors stop the build, exit 1):
- the profile exists, and ids and glyphs are unique;
- every anchor contains its letter (after stripping stress marks and Arabic
  diacritics; a letter's `matches` lists extra spellings that count, e.g. أ إ آ for
  ا), and has `pic` and `checked`;
- no anchor is also a scored item in another deck of the same language (anchors must
  stay disjoint from what is under test, so the place cards stay brand new).

Authored letter, minimal: {"id", "glyph", "name", "ipa", "translit", "anchors": [...]}
plus optional "lower", "forms" {isolated, initial, medial, final}, "matches",
"note". Anchor: {"word", "translit", "pic", "checked", optional "note", "source"}.

    python3 data/build-atoms.py          # build every language under data/atoms/
    python3 data/build-atoms.py --check  # gate only, write nothing
"""
import json
import sys
import unicodedata

from paths import DATA, ROOT, write_json

ATOMS = DATA / "atoms"
LANGS = DATA / "langs"
FACES = ("recognise", "recall")  # glyph → sound/name; sound → glyph

# Marks that don't change which letters a word contains: combining acute (Russian
# stress) and the Arabic harakat, shadda, sukun, dagger alif and tatweel.
STRIP = {0x0301} | set(range(0x064B, 0x0653)) | {0x0670, 0x0640}


def bare(s):
    s = unicodedata.normalize("NFD", s)
    return unicodedata.normalize("NFC", "".join(c for c in s if ord(c) not in STRIP))


def letters_of(word, lang):
    w = bare(word)
    return [c for c in (w.lower() if lang == "ru" else w) if c.isalpha()]


def build_lang(lang, errors):
    profile_path = LANGS / f"{lang}.json"
    if not profile_path.exists():
        errors.append(f"{lang}: no language profile at {profile_path.relative_to(ROOT)}")
        return None
    profile = json.loads(profile_path.read_text(encoding="utf-8"))
    src = json.loads((ATOMS / lang / "letters.json").read_text(encoding="utf-8"))

    items, seen_ids, seen_glyphs, introduced = [], set(), set(), set()
    order = 0
    for group in src["groups"]:
        for L in group["letters"]:
            order += 1
            lid = L.get("id")
            where = f"{lang} letter {L.get('glyph', '?')} ({lid})"
            for field in ("id", "glyph", "name", "ipa", "translit"):
                if field not in L:
                    errors.append(f"{where}: missing `{field}`")
            if lid in seen_ids:
                errors.append(f"{where}: duplicate id")
            if L.get("glyph") in seen_glyphs:
                errors.append(f"{where}: duplicate glyph")
            seen_ids.add(lid)
            seen_glyphs.add(L.get("glyph"))

            key = (L.get("lower") or L.get("glyph", "")) if lang == "ru" else L.get("glyph", "")
            counts_as = {bare(key)} | {bare(m) for m in L.get("matches", [])}
            anchors = []
            for a in L.get("anchors", []):
                for field in ("word", "translit", "pic", "checked"):
                    if field not in a:
                        errors.append(f"{where}: anchor {a.get('word', '?')} missing `{field}`")
                ls = letters_of(a.get("word", ""), lang)
                if not counts_as & set(ls):
                    errors.append(f"{where}: anchor {a.get('word')} doesn't contain the letter")
                others = [c for c in set(ls) if c not in counts_as]
                fit = (sum(c in introduced for c in others) / len(others)) if others else 1.0
                anchors.append({**a, "fit": round(fit, 2)})
            if not anchors:
                errors.append(f"{where}: no anchors")
            introduced |= counts_as

            items.append({
                "id": f"{lang}:letter:{lid}",
                "kind": "letter",
                "order": order,
                "group": group["id"],
                **{k: L[k] for k in ("glyph", "lower", "name", "ipa", "translit",
                                     "forms", "matches", "note") if k in L},
                "anchors": anchors,
                "faces": [f"{lang}:letter:{lid}#{f}" for f in FACES],
            })

    return {
        "set": f"{lang}-letters",
        "profile": profile,
        "groups": [{"id": g["id"], "note": g.get("note", "")} for g in src["groups"]],
        "items": items,
    }


def check_disjoint(lang, deck, errors):
    """Anchor words must not be scored items in another deck of the same language."""
    scored = set()
    for f in (ATOMS / lang).glob("*.json"):
        if f.name == "letters.json":
            continue
        other = json.loads(f.read_text(encoding="utf-8"))
        scored |= {bare(it["word"]) for it in other.get("items", []) if "word" in it}
    for it in deck["items"]:
        for a in it["anchors"]:
            if bare(a["word"]) in scored:
                errors.append(f"{lang} {it['glyph']}: anchor {a['word']} is a scored item elsewhere")


def main(argv):
    check_only = "--check" in argv
    errors, decks = [], {}
    for d in sorted(p for p in ATOMS.iterdir() if (p / "letters.json").exists()):
        deck = build_lang(d.name, errors)
        if deck:
            check_disjoint(d.name, deck, errors)
            decks[d.name] = deck

    for e in errors:
        print(f"  ✗ {e}")
    if errors:
        print(f"atoms: {len(errors)} error(s)")
        return 1

    for lang, deck in decks.items():
        n_anch = sum(len(it["anchors"]) for it in deck["items"])
        unchecked = sum(not a["checked"] for it in deck["items"] for a in it["anchors"])
        fits = [a["fit"] for it in deck["items"] for a in it["anchors"]]
        mean_fit = sum(fits) / len(fits) if fits else 0
        if not check_only:
            (ROOT / "atoms" / lang).mkdir(parents=True, exist_ok=True)
            write_json(ROOT / "atoms" / lang / "deck.json", deck)
        print(f"{'atoms/' + lang + '/deck.json':24} {len(deck['items']):3} letters, "
              f"{n_anch} anchors ({unchecked} unchecked), mean anchor fit {mean_fit:.2f}")
    print("atoms: 0 error(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

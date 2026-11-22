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
- the profile has every interface word (UI_WORDS) with word, translit, gloss and icon, the
  four rating digits, and at least one font;
- every anchor contains its letter (after stripping stress marks and Arabic
  diacritics; a letter's `matches` lists extra spellings that count, e.g. أ إ آ for
  ا), and has `pic` and `checked`;
- no anchor is also a scored item in another deck of the same language (anchors must
  stay disjoint from what is under test, so the place cards stay brand new).

Authored letter, minimal: {"id", "glyph", "name", "ipa", "translit", "anchors": [...]}
plus optional "lower", "forms" {isolated, initial, medial, final}, "matches",
"note", "say_sound". Anchor: {"word", "translit", "pic", "checked", optional "note",
"source"}.

Art: an anchor may have our own SVG picture (docs/atoms-art.md), at
data/atoms/<lang>/art/<slug>.svg, where the slug is the anchor's transliteration in ASCII. The
build checks it (well-formed, viewBox, no script, image or external reference, under 12 KB),
copies it to atoms/<lang>/art/ and stamps `art` on the anchor. An art file that no anchor
uses is an error, and stale copies are removed.

Audio: the build stamps a content key (phonetics.sentence_key: <lang>-<digest of the text
spoken>) on each letter's name and sound (`audio: {name, sound}`), on each anchor and on
each UI word, and lists every key's text in the deck's `clips`. gen-audio's atoms bank
voices `clips` into audio/<lang>/<key>.mp3 with the profile's voice. A letter's sound
is voiced as a short syllable (sound_text); `say_sound` overrides it, and null means no
clip, as for the Russian signs.

    python3 data/build-atoms.py          # build every language under data/atoms/
    python3 data/build-atoms.py --check  # gate only, write nothing
"""
import json
import re
import shutil
import sys
import unicodedata
import xml.etree.ElementTree as ET

from paths import DATA, ROOT, write_json
from phonetics import sentence_key

ATOMS = DATA / "atoms"
LANGS = DATA / "langs"
FACES = ("recognise", "recall")  # glyph → sound/name; sound → glyph
# The words the review page's chrome uses (profile "ui"): shown with an icon, glossed in the
# glossary tab, never scored.
UI_WORDS = ("sound", "write", "name", "new", "show", "again", "hard", "good", "easy", "done", "words")

# Marks that don't change which letters a word contains: combining acute (Russian
# stress) and the Arabic harakat, shadda, sukun, dagger alif and tatweel.
STRIP = {0x0301} | set(range(0x064B, 0x0653)) | {0x0670, 0x0640}


def bare(s):
    s = unicodedata.normalize("NFD", s)
    return unicodedata.normalize("NFC", "".join(c for c in s if ord(c) not in STRIP))


RU_VOWELS = set("аоуыэеёиюя")
FATHA = "\u064E"


def spoken(text):
    """The text TTS reads: stress marks stripped (edge-tts reads U+0301 unreliably)."""
    return unicodedata.normalize("NFC", unicodedata.normalize("NFD", text).replace("\u0301", ""))


def sound_text(L, lang):
    """A letter's sound as a syllable TTS will say as a sound, not as the letter's name:
    Russian vowels alone, consonants + а (ба), й as ай, signs none; Arabic consonants
    with a fatha (بَ), alif as آ. An authored `say_sound` wins (null = no clip)."""
    if "say_sound" in L:
        return L["say_sound"]
    if lang == "ru":
        c = L.get("lower") or L["glyph"].lower()
        if c in "ъь":
            return None
        if c == "й":
            return "ай"
        return c if c in RU_VOWELS else c + "а"
    if lang == "ar":
        return "آ" if L["glyph"] == "ا" else L["glyph"] + FATHA
    return None


ART_MAX = 12 * 1024
SVG_NS = "{http://www.w3.org/2000/svg}"


def art_slug(translit):
    s = unicodedata.normalize("NFKD", translit.lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def check_svg(path):
    """Problems with an authored anchor picture, as a list of strings (empty = fine)."""
    if path.stat().st_size > ART_MAX:
        return [f"{path.stat().st_size // 1024} KB, over {ART_MAX // 1024} KB"]
    try:
        root = ET.parse(path).getroot()
    except ET.ParseError as e:
        return [f"not well-formed ({e})"]
    out = []
    if root.tag != SVG_NS + "svg":
        out.append("root is not <svg>")
    if not root.get("viewBox"):
        out.append("no viewBox")
    for el in root.iter():
        tag = el.tag.replace(SVG_NS, "")
        if tag in ("script", "image", "foreignObject", "use", "style"):
            out.append(f"<{tag}> not allowed")
        for k, v in el.attrib.items():
            if k.endswith("href") or k.startswith("on") or "url(" in v and "url(#" not in v:
                out.append(f"<{tag}> {k}={v[:30]!r} not allowed")
    return out


def letters_of(word, lang):
    w = bare(word)
    return [c for c in (w.lower() if lang == "ru" else w) if c.isalpha()]


def build_lang(lang, errors):
    profile_path = LANGS / f"{lang}.json"
    if not profile_path.exists():
        errors.append(f"{lang}: no language profile at {profile_path.relative_to(ROOT)}")
        return None
    profile = json.loads(profile_path.read_text(encoding="utf-8"))
    ui = profile.get("ui") or {}
    for k in UI_WORDS:
        missing = [f for f in ("word", "translit", "gloss", "icon") if not (ui.get(k) or {}).get(f)]
        if missing:
            errors.append(f"{lang}: ui word {k!r} lacks {', '.join(missing)}")
    if len(profile.get("digits", "")) != 4:
        errors.append(f"{lang}: profile needs 4 rating digits")
    if not profile.get("fonts"):
        errors.append(f"{lang}: profile lists no fonts (scripts/fetch-fonts.py fetches them)")
    src = json.loads((ATOMS / lang / "letters.json").read_text(encoding="utf-8"))

    items, seen_ids, seen_glyphs, introduced = [], set(), set(), set()
    clips = {}
    art_src = ATOMS / lang / "art"
    art_files = {f.stem: f for f in art_src.glob("*.svg")} if art_src.exists() else {}
    art_used = set()

    def clip(text):
        if not text:
            return None
        t = spoken(text)
        k = sentence_key(lang, t)
        clips[k] = t
        return k

    profile = {**profile, "ui": {k: {**w, "audio": clip(w.get("word"))} for k, w in ui.items()}}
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
                art = None
                slug = art_slug(a.get("translit", ""))
                if slug in art_files:
                    probs = check_svg(art_files[slug])
                    errors.extend(f"{lang} art/{slug}.svg: {p}" for p in probs)
                    if not probs:
                        art = f"art/{slug}.svg"
                        art_used.add(slug)
                anchors.append({**a, "fit": round(fit, 2), "audio": clip(a.get("word")),
                                **({"art": art} if art else {})})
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
                "audio": {"name": clip(L.get("name")), "sound": clip(sound_text(L, lang))},
                "faces": [f"{lang}:letter:{lid}#{f}" for f in FACES],
            })

    for stray in sorted(set(art_files) - art_used):
        if not any(e.startswith(f"{lang} art/{stray}.svg") for e in errors):
            errors.append(f"{lang} art/{stray}.svg: no anchor has the slug {stray!r}")

    return {
        "set": f"{lang}-letters",
        "profile": profile,
        "groups": [{"id": g["id"], "note": g.get("note", "")} for g in src["groups"]],
        "items": items,
        "clips": dict(sorted(clips.items())),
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


def sync_art(lang, deck):
    """Copy each used picture to atoms/<lang>/art/ and remove copies no anchor uses."""
    dest = ROOT / "atoms" / lang / "art"
    used = {a["art"] for it in deck["items"] for a in it["anchors"] if a.get("art")}
    if used:
        dest.mkdir(parents=True, exist_ok=True)
    for rel in used:
        src = ATOMS / lang / rel
        out = ROOT / "atoms" / lang / rel
        if not out.exists() or out.read_bytes() != src.read_bytes():
            shutil.copyfile(src, out)
    if dest.exists():
        for f in dest.glob("*.svg"):
            if f"art/{f.name}" not in used:
                f.unlink()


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
        n_art = sum(bool(a.get("art")) for it in deck["items"] for a in it["anchors"])
        fits = [a["fit"] for it in deck["items"] for a in it["anchors"]]
        mean_fit = sum(fits) / len(fits) if fits else 0
        if not check_only:
            (ROOT / "atoms" / lang).mkdir(parents=True, exist_ok=True)
            write_json(ROOT / "atoms" / lang / "deck.json", deck)
            sync_art(lang, deck)
        print(f"{'atoms/' + lang + '/deck.json':24} {len(deck['items']):3} letters, "
              f"{n_anch} anchors ({unchecked} unchecked, {n_art} drawn), mean anchor fit {mean_fit:.2f}")
    print("atoms: 0 error(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

#!/usr/bin/env python3
"""Add a pasted batch of words: plan, hunt referents to rejoin, write, build.

The word-side half of an ingest (triage.py is the read-only look before it). One
word per line, on stdin or in a file:

    看来 kan4lai2 it seems; apparently        surface  reading  gloss
    太太(tai4tai wife)                         the same, written compactly
    以来 yi3lai2 since (a time) =since          =slug sets `denotes` (rejoin or mint)
    # comments and blank lines are skipped

Pinyin may be tone-numbered (tai4tai → tàitai, lv4 → lǜ, 5 or no digit = neutral).
`denotes` defaults to referent_slug(gloss), the first sense, which already rejoins
when that referent exists. The plan lists near referents (a later sense's slug, the
same surface in the other language, shared gloss words) so a better rejoin can be
named with =slug and the batch re-run.

    python3 data/add-words.py batch.txt                    # plan only, writes nothing
    python3 data/add-words.py batch.txt --tag pandanese:7  # plan the course tag too
    python3 data/add-words.py batch.txt --tag pandanese:7 --apply   # write + build
    pbpaste | python3 data/add-words.py --jp               # JP words (kana reading)

--apply appends the new words to data/words.json and, with --tag, tags them in that
add-on's hand-authored overlay (its TAGS file); then runs build.py (--no-build skips
it). A word already present is not re-added; with --tag it gains the tag only if it
has none for that course (re-sightings never move a level). Any error in the batch
blocks --apply.
"""
import argparse
import re
import subprocess
import sys

from addons import discover
from paths import DATA, read_json, write_json
from phonetics import word_key
from symbols_io import load_program_overlays, load_symbols, referent_slug, word_tag
from triage import load_variant_map

TONED = {"a": "āáǎà", "e": "ēéěè", "i": "īíǐì", "o": "ōóǒò", "u": "ūúǔù", "ü": "ǖǘǚǜ"}
STOP = {"the", "and", "for", "with", "one", "someone", "something", "about", "lit",
        "esp", "etc", "also", "often", "after", "verb", "its", "his", "her", "of", "a", "to"}


def is_kana(ch):
    return "぀" <= ch <= "ヿ" or ch in "〜~ー・"


def is_han(ch):
    return not is_kana(ch) and not ch.isascii() and ch not in "（）()　"


def senses(gloss):
    """A gloss's senses as comparable text: 'All along; always (up to now)' →
    ['all along', 'always (up to now)']. Kept whole, parenthetical included, so a
    match means two glosses say the same thing, not merely share a head word."""
    return [s for s in (re.sub(r"\s+", " ", x).strip().lower() for x in gloss.split(";"))
            if len(s) > 3]


def numbered_to_marked(reading):
    """tai4tai → tàitai. Each run of letters ending in a digit 1–4 takes the mark on
    a/e, else the o of 'ou', else its last vowel; 5 (or no digit) is neutral."""
    def one(m):
        syl, tone = m.group(1).replace("u:", "ü").replace("v", "ü"), int(m.group(2))
        if tone == 5:
            return syl
        for i, ch in enumerate(syl):
            if ch in "ae":
                break
        else:
            i = syl.find("ou") if "ou" in syl else max(j for j, c in enumerate(syl) if c in TONED)
        return syl[:i] + TONED[syl[i]][tone - 1] + syl[i + 1:]
    return re.sub(r"([a-zü:v]+?)([1-5])", one, reading.lower())


def parse_line(line, lang):
    """→ dict(surface, reading, gloss, denotes|None) or raise ValueError."""
    m = re.match(r"^(\S+?)[(（](.*)[)）]$", line)
    surface, rest = (m.group(1), m.group(2)) if m else (line.split(None, 1) + [""])[:2]
    rest = rest.strip()
    denotes = None
    if (d := re.search(r"\s*=\s*([a-z0-9-]+)\s*$", rest)):
        denotes, rest = d.group(1), rest[:d.start()]
    reading, _, gloss = rest.partition(" ")
    if not reading or not gloss.strip():
        raise ValueError("needs a reading and a gloss")
    if lang == "cn" and re.search(r"\d", reading):
        reading = numbered_to_marked(reading)
    return {"surface": surface, "reading": reading, "gloss": gloss.strip(), "denotes": denotes}


def word_entry(surface, lang, denotes, reading, gloss):
    """The words.json record, in the file's own key order. JP: a kanji stem followed
    only by kana carries that kana as `okurigana` (上げる → げる); 女の子 / お金 do not."""
    parts = [c for c in surface if is_han(c)]
    w = {"surface": surface, "audience": lang, "parts": parts, "denotes": denotes,
         "reading": reading, "gloss": gloss}
    m = re.match(r"^([^぀-ヿ]+)([぀-ゟ]+)$", surface)
    if lang == "jp" and m and all(is_han(c) for c in m.group(1)):
        w["okurigana"] = m.group(2)
    return w


class Index:
    """Who denotes each referent, from the authored source (not nodes.json, which lags)."""

    def __init__(self, words):
        self.symbols = load_symbols()
        self.folds_to, _ = load_variant_map()(self.symbols)  # 马 composes as 馬
        self.by_ref = {}
        self.by_sense = {}  # "always (up to now)" → referents whose gloss says exactly that
        for g, s in self.symbols.items():
            for lang in ("cn", "jp"):
                gloss = ((s.get("readings") or {}).get(lang) or {}).get("gloss")
                if gloss:
                    self.add(referent_slug(gloss), g, gloss)
            for senses in (s.get("senses") or {}).values():
                for sense in senses:
                    if sense.get("denotes"):
                        self.add(sense["denotes"], g)
        for w in words:
            self.add(w["denotes"], word_tag(w), w.get("gloss"))

    def add(self, ref, who, gloss=None):
        lst = self.by_ref.setdefault(ref, [])
        if who not in lst:
            lst.append(who)
        for sense in senses(gloss or ""):
            self.by_sense.setdefault(sense, set()).add(ref)

    def show(self, ref):
        who = self.by_ref.get(ref, [])
        more = f" +{len(who) - 4}" if len(who) > 4 else ""
        return f"r:{ref} ({' '.join(who[:4])}{more})"

    def near(self, item, chosen, words):
        """Referents worth a look before minting: a later sense's slug, the same
        surface in the other language, then referents sharing gloss words."""
        out = []
        for sense in senses(item["gloss"]):
            for r in sorted(self.by_sense.get(sense, ())):
                if r != chosen:
                    out.append(("same sense", r))
        for sense in item["gloss"].split(";")[1:]:
            s = referent_slug(sense)
            if s in self.by_ref and s != chosen:
                out.append(("sense", s))
        for w in words:
            if w["surface"] == item["surface"] and w["denotes"] != chosen:
                out.append(("same surface", w["denotes"]))
        toks = {t for t in re.findall(r"[a-z]+", item["gloss"].lower())
                if len(t) > 2 and t not in STOP}
        scored = sorted(((len(toks & set(r.split("-"))), r) for r in self.by_ref
                         if r != chosen and toks & set(r.split("-"))), reverse=True)
        out = list({r: (why, r) for why, r in reversed(out)}.values())[::-1]  # first reason wins
        seen = {r for _, r in out}
        for _, r in scored:
            if r not in seen and len(out) < 5:
                out.append(("shares a word", r))
                seen.add(r)
        return out


def course(spec):
    """'pandanese:7' → (add-on module, level). The add-on must keep a hand overlay."""
    name, _, level = spec.partition(":")
    addon = next((a for a in discover() if a.PROGRAM == name), None)
    if addon is None:
        sys.exit(f"--tag: no add-on {name!r} under addons/ "
                 f"(have: {', '.join(a.PROGRAM for a in discover()) or 'none'})")
    if not hasattr(addon, "TAGS"):
        sys.exit(f"--tag: {name}'s overlay is derived, not hand-authored; nothing to write")
    if not level.isdigit():
        sys.exit("--tag wants PROGRAM:LEVEL, e.g. pandanese:7")
    return addon, int(level)


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file", nargs="?", help="batch file (default: stdin)")
    ap.add_argument("--jp", action="store_true", help="JP words (default CN)")
    ap.add_argument("--tag", metavar="PROGRAM:LEVEL", help="tag the words in that add-on's overlay")
    ap.add_argument("--apply", action="store_true", help="write words + tags, then build")
    ap.add_argument("--no-build", action="store_true", help="with --apply, skip build.py")
    a = ap.parse_args(argv)
    lang = "jp" if a.jp else "cn"
    text = open(a.file, encoding="utf-8").read() if a.file else sys.stdin.read()
    addon, level = course(a.tag) if a.tag else (None, None)

    raw = read_json(DATA / "words.json")
    words = raw["words"]
    have = {word_tag(w): w for w in words}
    overlays = dict(load_program_overlays())
    tagged = overlays.get(addon.PROGRAM, {}).get("words", {}) if addon else {}
    idx = Index(words)

    new, tag_keys, errors, seen = [], [], 0, set()
    for n, line in enumerate(text.splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        try:
            item = parse_line(line, lang)
        except ValueError as e:
            print(f"✗ line {n} {line!r}: {e}")
            errors += 1
            continue
        key = f"{item['surface']}@{lang}"
        if key in seen:
            print(f"✗ line {n} {item['surface']}: twice in this batch")
            errors += 1
            continue
        seen.add(key)
        tag_note = ""
        if addon:
            if key in tagged:
                tag_note = f" · tagged L{tagged[key].get('level')} already, left"
            else:
                tag_keys.append(key)
                tag_note = f" · + {addon.PROGRAM} L{level}"
        if key in have:
            w = have[key]
            print(f"= {item['surface']}  exists → r:{w['denotes']} “{w['gloss']}”{tag_note}")
            continue

        ref = item["denotes"] or referent_slug(item["gloss"])
        flags = []
        if ref != referent_slug(ref):
            print(f"✗ {item['surface']}: =slug {ref!r} is not a slug")
            errors += 1
            continue
        unknown = [c for c in item["surface"]
                   if is_han(c) and c not in idx.symbols and c not in idx.folds_to]
        if unknown:
            flags.append(f"no card yet for {''.join(unknown)}: a frontier part (triage.py to card it)")
        if lang == "cn":
            han = [c for c in item["surface"] if is_han(c)]
            syl = len(re.findall(r"\d", word_key(item["surface"], item["reading"]) or ""))
            want = len(han) - (1 if item["surface"].endswith("儿") and item["reading"].endswith("r") else 0)
            if syl != want:
                print(f"✗ {item['surface']}: reading {item['reading']!r} is {syl} syllable(s), want {want}")
                errors += 1
                continue
        state = "rejoin " + idx.show(ref) if ref in idx.by_ref else f"mint r:{ref}"
        print(f"+ {item['surface']}  {item['reading']}  “{item['gloss']}”  → {state}{tag_note}")
        for why, r in idx.near(item, ref, words):
            print(f"      near ({why}): {idx.show(r)}")
        for f in flags:
            print(f"      ! {f}")
        new.append(word_entry(item["surface"], lang, ref, item["reading"], item["gloss"]))
        idx.add(ref, key)

    print(f"\n{len(new)} new word(s), {len(tag_keys)} tag(s) to add, {errors} error(s)")
    if not a.apply:
        print("plan only — re-run with --apply to write" + (" (fix the errors first)" if errors else ""))
        return 1 if errors else 0
    if errors:
        print("not applied: fix the errors above first")
        return 1
    if new:
        raw["words"].extend(new)
        write_json(DATA / "words.json", raw)
    if tag_keys:
        tags = read_json(addon.TAGS)
        for k in tag_keys:
            tags["words"][k] = {"kind": "vocab", "level": level}
        write_json(addon.TAGS, tags)
    print(f"wrote {len(new)} word(s)" + (f", {len(tag_keys)} tag(s) → {addon.TAGS}" if tag_keys else ""))
    if not a.no_build and (new or tag_keys):
        return subprocess.call([sys.executable, str(DATA / "build.py")])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

# /// script
# requires-python = ">=3.10"
# dependencies = ["jieba==0.42.1", "fugashi==1.5.2", "unidic-lite==1.0.8"]
# ///
"""Segment data/sentences.json and link each token to the graph.

    uv run data/sentences.py              # segment records that have no `seg`; report
    uv run data/sentences.py --redo ID…   # re-segment these records (drops their check)
    uv run data/sentences.py --report     # report only: links, and words not yet in the graph
    uv run data/sentences.py --lesson CARDS.json PREFIX   # a class page's lines as records

--lesson reads a class page's cards.json (addons/lessons/web/<lesson>/) and makes a CN
record of every dialogue turn and drill line: id PREFIX-<block>-<n>-cn, `src`
"lesson:PREFIX". The page's own hand cut (汉字|pinyin tokens) is kept as the seg, with
each token's pinyin as `py`; only the links are made here. Re-running replaces that
lesson's unchecked records and keeps any already checked.

CN text is cut with jieba, JP with fugashi (UniDic lite). A content token links to a
word (`w`): the surface for CN, the dictionary form for JP (包ま → 包む), so a
conjugated verb points at its lemma. Adjacent JP tokens are merged when together they
make a word we have (自転 + 車 → 自転車 if 自転車 is in words.json). A single-glyph token
with no word entry but a glyph card links to the glyph (`g`). Function words
(的, で, れる …) stay unlinked.

A link may name a word the graph doesn't have yet: the page shows it plain until it
exists, and --report lists those words: the ingest queue that sentences generate.

Tool output is a proposal: records get `"checked": false` and keep it until a person
reviews the cut and the links and sets it true. A record with `checked: true` is never
re-cut unless named in --redo.
"""
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
PATH = DATA / "sentences.json"

# jieba POS tags with no lexical content of their own: particles, prepositions,
# conjunctions, modal particles, punctuation, auxiliaries ("x" = non-word), and
# numeral + measure-word chunks (一个, 一只: grammar, not vocabulary to link).
CN_SKIP = {"u", "uj", "ul", "uz", "ug", "uv", "ud", "p", "c", "y", "x", "e", "o", "zg", "m", "mq"}
# UniDic pos1 classes that are function words.
JP_SKIP = {"助詞", "助動詞", "補助記号", "記号", "空白"}


def lexicon():
    words = json.loads((DATA / "words.json").read_text(encoding="utf-8"))["words"]
    have = {"cn": set(), "jp": set()}
    for w in words:
        have[w["audience"]].add(w["surface"])
    glyphs = {p.stem for p in (DATA / "symbols").glob("*.json")}
    return have, glyphs


def link(tok, key, lang, have, glyphs):
    """A token dict: the text, plus a word or glyph link."""
    if key in have[lang] or len(key) > 1:
        return {"t": tok, "w": key}
    if key in glyphs:
        return {"t": tok, "g": key}
    return {"t": tok, "w": key}


def cut_cn(text, have, glyphs):
    import jieba
    import jieba.posseg as pseg
    jieba.setLogLevel(60)
    for w in have["cn"]:
        jieba.add_word(w)              # our own words cut whole
    out = []
    for p in pseg.cut(text):
        skip = p.flag in CN_SKIP or p.flag.startswith("u") or not p.word.strip()
        out.append({"t": p.word} if skip else link(p.word, p.word, "cn", have, glyphs))
    return out


def cut_jp(text, have, glyphs):
    import fugashi
    toks = [(w.surface, w.feature.pos1, w.feature.orthBase or w.surface) for w in fugashi.Tagger()(text)]
    out, i = [], 0
    while i < len(toks):
        # longest run of tokens starting at i that spells a word we have
        j = max((j for j in range(i + 1, len(toks) + 1)
                 if "".join(t[0] for t in toks[i:j]) in have["jp"]), default=None)
        if j and j > i + 1:
            s = "".join(t[0] for t in toks[i:j])
            out.append({"t": s, "w": s})
            i = j
            continue
        surf, pos, base = toks[i]
        out.append({"t": surf} if pos in JP_SKIP else link(surf, base, "jp", have, glyphs))
        i += 1
    return out


def merge_plain(seg):
    """Join adjacent unlinked tokens (で + れ + た stay one plain run)."""
    out = []
    for t in seg:
        if out and len(t) == 1 and len(out[-1]) == 1:
            out[-1] = {"t": out[-1]["t"] + t["t"]}
        else:
            out.append(t)
    return out


def report(recs, have):
    missing = Counter()
    linked = 0
    for r in recs:
        for t in r.get("seg", []):
            k = t.get("w")
            if k:
                linked += 1
                if k not in have[r["lang"]]:
                    missing[(r["lang"], k)] += 1
    unchecked = sum(1 for r in recs if not r.get("checked"))
    print(f"{len(recs)} sentences · {linked} word links · {unchecked} not yet checked by hand")
    for lang in ("cn", "jp"):
        ws = sorted(k for (lg, k) in missing if lg == lang)
        print(f"{lang}: {len(ws)} linked words not in words.json yet: {' '.join(ws)}")


def lesson_records(cards_path, prefix, have, glyphs):
    """A class page's dialogue turns and drill lines as CN records, keeping its hand cut."""
    import jieba.posseg as pseg
    cards = json.loads(Path(cards_path).read_text(encoding="utf-8"))
    lines = [(d["id"], t[1], t[2]) for d in cards.get("dialogues", []) for t in d["turns"]]
    lines += [(d["id"], ln[0], ln[1]) for d in cards.get("drills", []) for ln in d["lines"]]
    gloss = cards.get("gloss", {})
    out, n = [], Counter()
    for block, seg, en in lines:
        toks = []
        for tok in seg.split(" "):
            hz, _, py = tok.partition("|")
            flags = [p.flag for p in pseg.cut(hz)]
            skip = len(flags) == 1 and (flags[0] in CN_SKIP or flags[0].startswith("u"))
            plain = not py or (skip and hz not in gloss)     # the page's glossed words always link
            t = {"t": hz} if plain else link(hz, hz, "cn", have, glyphs)
            if py:
                t["py"] = py
            toks.append(t)
        n[block] += 1
        out.append({"id": f"{prefix}-{block}-{n[block]:02d}-cn", "lang": "cn",
                    "text": "".join(t["t"] for t in toks), "en": en, "seg": toks,
                    "src": f"lesson:{prefix}", "checked": False})
    return out


def main():
    doc = json.loads(PATH.read_text(encoding="utf-8"))
    recs = doc["sentences"]
    have, glyphs = lexicon()
    if "--lesson" in sys.argv:
        cards_path, prefix = sys.argv[sys.argv.index("--lesson") + 1:][:2]
        new = lesson_records(cards_path, prefix, have, glyphs)
        kept = {r["id"] for r in recs if r.get("src") == f"lesson:{prefix}" and r.get("checked")}
        recs[:] = [r for r in recs if r.get("src") != f"lesson:{prefix}" or r["id"] in kept]
        recs += [r for r in new if r["id"] not in kept]
        PATH.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"lesson {prefix}: {len(new)} lines, {len(new) - len(kept)} written, {len(kept)} checked kept")
        report(recs, have)
        return
    redo = set(a for a in sys.argv[1:] if not a.startswith("--")) if "--redo" in sys.argv else set()
    if "--report" not in sys.argv:
        done = 0
        for r in recs:
            if r["id"] in redo or ("seg" not in r and not r.get("checked")):
                cut = cut_cn if r["lang"] == "cn" else cut_jp
                seg = merge_plain(cut(r["text"], have, glyphs))
                assert "".join(t["t"] for t in seg) == r["text"], r["id"]
                r["seg"], r["checked"] = seg, False
                done += 1
        PATH.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"segmented {done} sentence(s)")
    report(recs, have)


if __name__ == "__main__":
    main()

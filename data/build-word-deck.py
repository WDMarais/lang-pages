#!/usr/bin/env python3
"""Build the word decks for /srs/words.html: data/decks/<name>.json → srs/decks/<name>.json.

    python3 data/build-word-deck.py            # every deck in data/decks/
    python3 data/build-word-deck.py chong      # one deck

A deck source lists items in teaching order: {"w": surface} for a words.json word (with
"ref": slug to show that referent's photos instead of the word's own, when it has none;
"icon": an IconPark name, for a screen word, shown before any photos; "photo": one of
its photos by file name, to show only that one), {"g": glyph} for a glyph item where the
deck words don't bring it in (必 before 蜜: 蜜's part 宓 has no symbol, and 必's stroke
order needs its own practice first), or
{"s": id, "ref": slug} for a data/sentences.json record shown with referent `ref`'s
photos (no `ref`: no photo; "photo": one of them by file name, to show only that one;
"ask": a question, for an #ask card; "photoBack": true, the photo on the back only). Each item gets its faces (one clear question each; board:
split-card-faces):

  word      #read   the word → say it (back: sound, pinyin, a photo, its context sentences)
            #sense  the word → pick its photo out of four (checked); only with a lead
            #see    a photo → the word (back: hanzi, sound, pinyin); only with a lead
  glyph     #parts  the glyph → what it's made of (back: its `composes`, with readings)
            #write  write it, stroke by stroke (a HanziWriter quiz, checked)
  sentence  #hear   the clip and a photo → understand it (back: the text)
            #name   a description of a deck word, read and heard → say the word (back: the
                    word, its sound and pinyin, a photo); for {"s": id, "names": surface}
            #ask    a photo and a question (杯子怎么了?) → say the sentence (back: the
                    text, its sound); for {"s": id, "ref": slug, "ask": question}

Sentences are context first: words.js shows them on the backs of the cards for their words,
and drills a sentence's #hear only once every deck word in it (`words`) is known and at most
one of its words from the language's other decks (`others`, a linking sentence's i+1) is not.
A naming sentence ("say it without the word": 在饭店工作的人… → 服务员; memory:
taboo-describe-first-principles) asks #name instead of #hear, waits for the word it names
as well, and must not contain it.

With "glyphs": true, every glyph of the deck's words that has a symbol file becomes a glyph
item, right after the first word that uses it, parts before wholes (虫 before 蜂). #parts
only where the parts are components (see parts_worth_asking: not for Kangxi radicals or
glyphs that split into strokes); one with no stroke data gets no #write.

Reading, gloss and the word's clip key come from data/nodes.json (build-graph runs
first); photos from data/referents.json (lead first; the page picks one per showing). A
referent marked leadWanted (photos taken, none fit to stand alone: fold-picks.py) gives
its photos to the #read back but no #sense / #see, which ask with the lead; an icon is a lead;
the sentence clip key is phonetics.sentence_key, the same name gen-audio voices.
A missing word, sentence or referent is an error, so a typo can't drop a card quietly.

Private decks: addons/lessons/decks/<name>.json (the addons repo) build to
addons/lessons/web/decks/<name>.json, served behind the /class/ login, with their own
index.json. Their text stays out of data/sentences.json and the public audio manifest (it
lists each clip's text), so a private source may hold inline lines instead of {"s": id}:
{"line": {"id": "cv-about-0", "text": ..., "en": ..., "audio": "/class/cv/audio/about-0-k-n"}}
(audio: a served path without .mp3, the reviewer plays it as is). A line is a #hear card;
one that holds no deck word gets "free": true, and is drilled from the start.

Optional deck fields: `clips` (true: drawn clips count as photos, so a clip can lead),
`page` (the topic page; leeches link back to their card there) and
`goals` ({zh, href, from: a page's sections.json, section}: the words of that section,
e.g. the riddle answers, shown as "k of n you can now answer" after a round).
"""
import json
import sys

from paths import DATA, ROOT, read_json, write_json
from phonetics import sentence_key
import sentences_io

SRC = DATA / "decks"
OUT = ROOT / "srs" / "decks"
PRIVATE_SRC = ROOT / "addons" / "lessons" / "decks"
PRIVATE_OUT = ROOT / "addons" / "lessons" / "web" / "decks"


ICONS = ROOT / "shared" / "icons" / "park"


def icon(name):
    """An IconPark icon as a photo entry (scripts/icon-park.mjs renders the deck's icons):
    for a screen word (暂停, 点赞) the icon is what you see, so it leads the photos."""
    return {"file": f"{name}.svg", "src": f"shared/icons/park/{name}.svg", "kind": "icon",
            "credit": "IconPark (ByteDance)", "license": "Apache-2.0",
            "source": "https://github.com/bytedance/IconPark"}


def photos(refs, slug, clips=False):
    """A referent's photos, lead first. Drawn clips (svg) only in a deck that asks for them
    ("clips": true): elsewhere the decks are photo decks."""
    return [{k: im.get(k, "") for k in ("file", "credit", "license", "source")}
            for im in refs.get(slug, {}).get("images", [])
            if clips or not im["file"].endswith(".svg")]



def symbol(g):
    p = DATA / "symbols" / f"{g}.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def parts_worth_asking(sym, parts):
    """A #parts card only where the parts are components you'd name (蜂 = 虫 + 夆), not
    strokes: a Kangxi radical (工, 大, 虫) is taught as a unit, and a glyph that splits into
    two or more bare strokes (后, 变) is a stroke-order question, which #write asks."""
    if len(parts) < 2 or sym.get("kangxi"):
        return False
    strokes = sum(1 for p in parts if ((symbol(p) or {}).get("class") == "stroke"
                                       or "㇀" <= p <= "㇯"))
    return strokes < 2


def glyph_items(text, deck_glyphs, done, nodes, lang, skipped):
    """Glyph items for `text`'s glyphs not yet in the deck, each after its deck parts."""
    out = []

    def add(g):
        if g in done or g not in deck_glyphs:
            return
        done.add(g)
        sym = symbol(g)
        if not sym:
            skipped.add(g)
            return
        parts = [p for p in sym.get("composes") or [] if p != g]
        for p in parts:
            add(p)
        cn = (sym.get("readings") or {}).get(lang) or {}
        faces = []
        if parts_worth_asking(sym, parts):
            faces.append(f"g:{g}#parts")
        if (sym.get("form") or {}).get("animated") and (ROOT / "shared" / "hanzi-data" / f"{g}.json").exists():
            faces.append(f"g:{g}#write")
        if not faces:
            skipped.add(g)
            return
        node = nodes.get(f"g:{g}", {})
        part_rows = []
        for p in parts:
            ps = symbol(p)
            pr = ((ps or {}).get("readings") or {}).get(lang) or {}
            part_rows.append({"g": p, "reading": pr.get("reading", ""), "gloss": pr.get("gloss", "")})
        out.append({
            "id": f"g:{g}", "kind": "glyph", "faces": faces, "text": g,
            "reading": cn.get("reading", ""), "gloss": cn.get("gloss", ""),
            "note": cn.get("extra", ""), "parts": part_rows,
            "audio": f"{lang}/{node['cnAudioKey']}" if node.get("cnAudioKey") else None,
        })

    for g in text:
        add(g)
    return out


def build(name, nodes, words, refs, sents, src_dir=SRC, out_dir=OUT):
    src = read_json(src_dir / f"{name}.json")
    lang = src["lang"]
    # Words of the language's other decks: a private deck sees the public ones too, a
    # public deck only public ones (it must not name private words, and signed out
    # there are none to know).
    others_from = [SRC.glob("*.json")] + ([PRIVATE_SRC.glob("*.json")] if src_dir == PRIVATE_SRC else [])
    other_words = {it["w"] for g in others_from for p in g if p.stem != name
                   for d in [read_json(p)] if d["lang"] == lang for it in d["items"] if "w" in it}
    items, errors = [], []
    deck_glyphs = {g for it in src["items"] if "w" in it for g in it["w"]} if src.get("glyphs") else set()
    deck_glyphs |= {it["g"] for it in src["items"] if "g" in it}
    done, skipped = set(), set()
    clips = bool(src.get("clips"))
    for it in src["items"]:
        if "g" in it:
            got = glyph_items(it["g"], deck_glyphs, done, nodes, lang, skipped)
            if not any(i["id"] == f"g:{it['g']}" for i in got):
                errors.append(f"glyph {it['g']}: no card (no symbol or stroke data, or already in the deck)")
            items += got
        elif "w" in it:
            node = nodes.get(f"w:{it['w']}@{lang}")
            word = words.get((it["w"], lang))
            if not node or not word:
                errors.append(f"word {it['w']} not in the graph")
                continue
            # `ref` borrows another referent's photos for a word whose own has none
            # (蟋蟀 → ctx-cricket, the page's photo)
            if "ref" in it and it["ref"] not in refs:
                errors.append(f"word {it['w']}: referent {it['ref']} not in referents.json")
            slug = it.get("ref") or word.get("denotes", "")
            pics = photos(refs, slug, clips)
            asks = bool(pics) and not refs.get(slug, {}).get("leadWanted")
            if "icon" in it:
                if not (ICONS / f"{it['icon']}.svg").exists():
                    errors.append(f"word {it['w']}: icon {it['icon']} not rendered (node scripts/icon-park.mjs)")
                pics = [icon(it["icon"])] + pics
                asks = True
            if "photo" in it:
                pics = [p for p in pics if p["file"] == it["photo"]]
                if not pics:
                    errors.append(f"word {it['w']}: photo {it['photo']} not among {slug}'s")
                # borrowed and pinned (点 → a waiter taking an order): the photo pictures
                # that other thing as much as this word, so it shows on the back only
                if "ref" in it:
                    asks = False
            items.append({
                "id": f"w:{it['w']}", "kind": "word",
                "faces": [f"w:{it['w']}#read"] + ([f"w:{it['w']}#sense", f"w:{it['w']}#see"] if asks else []),
                "text": it["w"], "reading": node.get("reading", ""), "gloss": node.get("gloss", ""),
                "audio": f"{lang}/{node['cnAudioKey']}" if node.get("cnAudioKey") else None,
                "photos": pics,
            })
            items += glyph_items(it["w"], deck_glyphs, done, nodes, lang, skipped)
        elif "line" in it:
            ln = it["line"]
            if not all(ln.get(k) for k in ("id", "text", "audio")):
                errors.append(f"line {ln.get('id')!r}: needs id, text and audio")
                continue
            items.append({"id": f"s:{ln['id']}", "kind": "sentence", "faces": [f"s:{ln['id']}#hear"],
                          "text": ln["text"], "en": ln.get("en", ""), "audio": ln["audio"], "photos": [],
                          "line": True})
        else:
            rec = sents.get(it["s"])
            if not rec:
                errors.append(f"sentence {it['s']} not in data/sentences.json")
                continue
            # no `ref`: a listening card with no photo (/jie-mian/'s sentences have drawn
            # pictures, not referents)
            if "ref" in it and it["ref"] not in refs:
                errors.append(f"sentence {it['s']}: referent {it['ref']} not in referents.json")
            if not sentences_io.voiced(rec):
                errors.append(f"sentence {it['s']} has no clip (src must be deck:…)")
            item = {
                "id": f"s:{it['s']}", "kind": "sentence", "faces": [f"s:{it['s']}#hear"],
                "text": rec["text"], "en": rec.get("en", ""),
                "audio": f"sent/{sentence_key(rec['lang'], rec['text'])}",
                "photos": photos(refs, it.get("ref", ""), clips),
            }
            if "photo" in it:
                item["photos"] = [p for p in item["photos"] if p["file"] == it["photo"]]
                if not item["photos"]:
                    errors.append(f"sentence {it['s']}: photo {it['photo']} not among {it.get('ref')}'s")
            # "ask": the photo and this question (杯子怎么了?) → say the sentence. The photo
            # is the question, so it shows the lead (or the pinned "photo").
            if "ask" in it:
                if not item["photos"]:
                    errors.append(f"sentence {it['s']}: ask needs a photo (ref)")
                elif not ("photo" in it or it.get("ref") and not refs[it["ref"]].get("leadWanted")):
                    errors.append(f"sentence {it['s']}: ask with {it.get('ref')}, which has no lead: pin a photo")
                item["faces"] = [f"s:{it['s']}#ask"]
                item["ask"] = it["ask"]
            # "photoBack": the photo would give the answer away (the nonsense check at
            # authoring: 杯子 + a full-cup photo makes 满 guessable), so #hear is the clip
            # alone and the photo shows on the back
            if it.get("photoBack"):
                item["photoBack"] = True
            if "names" in it:
                if not any(i.get("text") == it["names"] and i["kind"] == "word" for i in items):
                    errors.append(f"sentence {it['s']}: names {it['names']}, not a deck word before it")
                if it["names"] in rec["text"]:
                    errors.append(f"sentence {it['s']}: says {it['names']}, the word it should describe")
                item["faces"] = [f"s:{it['s']}#name"]
                item["names"] = f"w:{it['names']}"
            items.append(item)
    # Each sentence's deck words, longest first so 大黄蜂 claims its span before 蜂 does.
    by_len = sorted((i["text"] for i in items if i["kind"] == "word"), key=len, reverse=True)
    mine = set(by_len)
    for s in (i for i in items if i["kind"] == "sentence"):
        # linking words: those it holds from the language's other decks (蜗牛 in a 壳
        # sentence), read from the sentence's own word links; at most one may be unknown.
        # They are masked first, so 螫针 doesn't hand the deck its 针.
        rec = sents.get(s["id"][2:], {})   # an inline line has no record, so no links
        others = {t["w"] for t in rec.get("seg", []) if t.get("w") in other_words and t["w"] not in mine}
        rest, found = s["text"], []
        for w in sorted(others, key=len, reverse=True):
            rest = rest.replace(w, "\0")
        for w in by_len:
            if w in rest:
                found.append(f"w:{w}")
                rest = rest.replace(w, "\0")
        s["words"] = found
        s["others"] = sorted(f"w:{w}" for w in others)
        if s.pop("line", False):
            if not found:
                s["free"] = True   # an inline line with no deck word to wait for: drilled from the start
            continue
        if not found and "names" not in s:
            print(f"  {name}: sentence {s['id']} holds no deck word, so it is never drilled")
    if skipped:
        print(f"  {name}: no glyph card (no symbol or stroke data): {' '.join(sorted(skipped))}")
    have = {i["id"] for i in items}
    goals = []
    for g in src.get("goals", []):
        sec = next((s for s in read_json(ROOT / g["from"])["sections"] if s["id"] == g["section"]), None)
        if not sec:
            errors.append(f"goal {g['zh']}: no section {g['section']} in {g['from']}")
            continue
        need = [f"w:{x['word']}" for x in sec["items"]]
        missing = [w for w in need if w not in have]
        if missing:
            print(f"  {name}: goal {g['zh']}: not in the deck, so not counted: {' '.join(m[2:] for m in missing)}")
        goals.append({"zh": g["zh"], "href": g.get("href"), "total": len(need),
                      "words": [w for w in need if w in have]})
    if errors:
        sys.exit(f"build-word-deck: {name}:\n  " + "\n  ".join(errors))
    out_dir.mkdir(parents=True, exist_ok=True)
    write_json(out_dir / f"{name}.json", {
        "_doc": f"GENERATED by data/build-word-deck.py from {src_dir.relative_to(ROOT)}/{name}.json; do not edit.",
        "set": src["set"], "lang": lang, "title": src["title"], "page": src.get("page"),
        "goals": goals, "items": items,
    })
    n_w = sum(i["kind"] == "word" for i in items)
    n_g = sum(i["kind"] == "glyph" for i in items)
    print(f"  {name}: {n_w} words, {n_g} glyphs, {len(items) - n_w - n_g} sentences, "
          f"{sum(len(i['faces']) for i in items)} faces → {out_dir.relative_to(ROOT)}/{name}.json")


def main():
    private = sorted(p.stem for p in PRIVATE_SRC.glob("*.json")) if PRIVATE_SRC.is_dir() else []
    names = sys.argv[1:] or sorted(p.stem for p in SRC.glob("*.json")) + private
    nodes = {n["id"]: n for n in read_json(DATA / "nodes.json")["nodes"]}
    words = {(w["surface"], w.get("audience")): w for w in read_json(DATA / "words.json")["words"]}
    refs = read_json(DATA / "referents.json")
    sents = sentences_io.load()
    for name in names:
        if name in private:
            build(name, nodes, words, refs, sents, PRIVATE_SRC, PRIVATE_OUT)
        else:
            build(name, nodes, words, refs, sents)
    write_json(OUT / "index.json", sorted(p.stem for p in OUT.glob("*.json") if p.stem != "index"))
    if private:
        write_json(PRIVATE_OUT / "index.json", sorted(p.stem for p in PRIVATE_OUT.glob("*.json") if p.stem != "index"))


if __name__ == "__main__":
    main()

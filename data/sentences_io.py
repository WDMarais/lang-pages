"""Sentences (data/sentences.json): the store's loader and its link to images.

A sentence is its own record, one per language: the CN and the JP sentence about
the same photo are two sentences, each natural in its language, not a translation
pair. A referent photo points at them by id:

    referents.json image: {"file": "wrap-01.webp", ..., "sentence": {"cn": "wrap-01-cn", "jp": "wrap-01-jp"}}
    sentences.json:       {"id": "wrap-01-cn", "lang": "cn", "text": "用毛线包起来的自行车",
                           "en": "a bicycle wrapped in knitting", "seg": [...]}

`en` is a gloss for the English toggle only. `seg` (filled by data/sentences.py, then
checked by hand) splits `text` into tokens; a token may link to a word (`w`, a
words.json surface for that language, or a JP dictionary form) or, failing a word,
to a glyph (`g`). Links are page-independent; a page derives its own highlights
from them (e.g. "contains this page's radical").

A record may also name the constructions it uses (`cx`, ids in data/constructions.json):
a construction is a grammar pattern, a frame with slots, such as 把〈东西〉〈动作〉到〈地方〉.
Its fixed text (the literals outside 〈…〉) must appear in the sentence, in order:

    constructions.json: {"id": "ba-v-dao", "lang": "cn", "frame": "把〈东西〉〈动作〉到〈地方〉",
                         "parts": ["把", "到"], "en": "move something to a place"}
    sentences.json:     {"id": "jm-drag-01-cn", ..., "cx": ["ba-v-dao"]}

Ids are opaque handles. Stdlib only: the build imports this; segmenting (jieba,
fugashi) lives in data/sentences.py, run with uv.
"""
import re

from paths import DATA, read_json

PATH = DATA / "sentences.json"
CX_PATH = DATA / "constructions.json"
LANGS = ("cn", "jp")
SLOT = re.compile(r"〈[^〉]*〉")
PUNCT = re.compile(r"[\s，。？！、：；,.?!:;…]")


def load():
    """{id: record}; {} when the store doesn't exist yet."""
    if not PATH.exists():
        return {}
    return {s["id"]: s for s in read_json(PATH)["sentences"]}


def voiced(rec):
    """Does this record get a clip in the sentence bank? Deck sentences (src deck:…) do:
    a deck page plays each line. Lesson lines have their own recordings; photo captions
    are read, not heard."""
    return (rec.get("src") or "").startswith("deck:")


def load_constructions():
    """{id: construction}; {} when the store doesn't exist yet."""
    if not CX_PATH.exists():
        return {}
    return {c["id"]: c for c in read_json(CX_PATH)["constructions"]}


def frame_literals(frame):
    """A frame's fixed text, slot by slot, punctuation dropped: 先〈A〉，再〈B〉 → ['先', '再']."""
    return [x for x in (PUNCT.sub("", s) for s in SLOT.split(frame)) if x]


def frame_slots(frame):
    return [s[1:-1] for s in SLOT.findall(frame)]


def fits(frame, text):
    """Does text contain the frame's literals in order (with anything between them)?"""
    pos, text = 0, PUNCT.sub("", text)
    for lit in frame_literals(frame):
        i = text.find(lit, pos)
        if i < 0:
            return False
        pos = i + len(lit)
    return True


def forms(symbols):
    """{other form: card glyph} for the shapes a sentence may write a carded glyph in:
    its JP name (囲 on 围's card), its unconditional script forms (冰 on 氷's) and its
    variant twins. A form that is a card itself, or that two cards claim, stays put."""
    claims = {}
    for g, sym in symbols.items():
        alts = set(sym.get("variants") or [])
        name = ((sym.get("readings") or {}).get("jp") or {}).get("name", "")
        if len(name) == 1 and name != g:
            alts.add(name)
        script = sym.get("script") or {}
        for axis in ("simplified", "traditional", "shinjitai"):
            alts |= {f["glyph"] for f in script.get(axis) or [] if not f.get("when")}
        for a in alts - {g}:
            claims.setdefault(a, set()).add(g)
    return {a: next(iter(o)) for a, o in claims.items() if a not in symbols and len(o) == 1}


def lexicon():
    """What a link can land on: {lang: word surfaces}, the glyph cards, and the
    other forms that resolve onto a card (forms)."""
    have = {lang: set() for lang in LANGS}
    for w in read_json(DATA / "words.json")["words"]:
        have[w["audience"]].add(w["surface"])
    symbols = {p.stem: read_json(p) for p in (DATA / "symbols").glob("*.json") if not p.stem.startswith("_")}
    return have, set(symbols), forms(symbols)


def tokens(rec, lex):
    """A record's `seg` for a page: [{t, id?, miss?}]. `id` is the /glyph/ dossier id
    (w:毛线@cn, g:包; a glyph written in another form links to its card, 囲 → g:围);
    `miss` marks a link to a word or glyph the graph lacks yet; such a token also gets
    `cards`, one per character: its card's id (蜡印 → [None, "g:印"]) or None."""
    have, glyphs, alias = lex
    out = []

    def cards(text):
        return [f"g:{alias.get(ch, ch)}" if alias.get(ch, ch) in glyphs else None for ch in text]

    for t in rec.get("seg") or [{"t": rec["text"]}]:
        w = t.get("w")
        if w and w not in have[rec["lang"]] and len(w) == 1 and alias.get(w, w) in glyphs:
            t = {"t": t["t"], "g": w}     # a one-glyph word with no entry yet: its card is the link
        if "w" in t:
            out.append({"t": t["t"], "id": f"w:{t['w']}@{rec['lang']}",
                        **({} if t["w"] in have[rec["lang"]] else {"miss": 1, "cards": cards(t["t"])})})
        elif "g" in t:
            g = alias.get(t["g"], t["g"])
            out.append({"t": t["t"], "id": f"g:{g}", **({} if g in glyphs else {"miss": 1, "cards": cards(t["t"])})})
        else:
            out.append({"t": t["t"]})
    return out


def segs(im, store, lex):
    """{lang: tokens} for an image's sentences; None for a clip or an unsentenced photo."""
    ref = im.get("sentence")
    return {lang: tokens(store[sid], lex) for lang, sid in ref.items()} if ref else None


def caption(im, store):
    """An image's caption {cn, jp, en}: authored inline (clips), else resolved from its
    `sentence` ids. en is the CN sentence's gloss (the toggle's one English line)."""
    if im.get("caption"):
        return im["caption"]
    ref = im.get("sentence")
    if not ref:
        return None
    recs = {lang: store[sid] for lang, sid in ref.items()}
    out = {lang: recs[lang]["text"] for lang in LANGS if lang in recs}
    gloss = (recs.get("cn") or recs.get("jp") or {}).get("en")
    if gloss:
        out["en"] = gloss
    return out

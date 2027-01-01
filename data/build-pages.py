#!/usr/bin/env python3
"""Project the symbol substrate onto the lang-pages card files.

    data/symbols/*.json  ──(membership rules in symbols_io)──▶
        strokes/strokes.json       on_strokes
        characters/characters.json on_characters
        kangxi/kangxi.json         on_kangxi ⋈ data/kangxi.json (the 214 spine)
        kangxi/radical.html        the one-radical page template (/kangxi/9/, /kangxi/人/)
        kinds/kinds.json           each category referent's kinds (r:box ← its `isa` kinds)
        kinds/<slug>/index.html    one page per category (/kinds/box/), all the same shell
        addons/<name>/web/deck.json  each add-on's tagged glyphs + words, by level

The card files are GENERATED (kept committed so deploy stays build-free). Which
page a glyph lands on is a projection rule, not a stored 'source'. The radical
axis is now the canonical 214 Kangxi radicals: /kangxi/ joins our kangxi-tagged
symbols to the reference spine BY NUMBER — a real card where we have the symbol,
a greyed stub where we don't — so the page is an honest, completable deck. The
old /radicals/ page (Kangxi ∪ component ∪ program-radical) is retired; its chars
were already on /characters/, its Kangxi entries move here, and the handful of
non-Kangxi components (ナ ト メ 𠂉) ride along as an annex.

strokes/characters emit the hand-authored house format so diffs stay reviewable;
the big generated kangxi page uses plain indented JSON.
Run: python3 data/build-pages.py
"""
import json, sys
from collections import defaultdict
from pathlib import Path

import sentences_io
from addons import discover
from paths import ROOT, DATA, read_json
from symbols_io import (
    load_symbols,
    load_words,
    to_card,
    card_audio_keys,
    referent_slug,
    on_strokes,
    on_kangxi,
    on_components,
    on_characters,
)


def stamp_audio(card):
    """Stamp the content-keyed bank keys so cards3.js resolves audio with no
    normalization of its own: cnAudioKey/cnExAudioKey → /audio/cn/, jpAudioKey/
    jpExAudioKey → /audio/jp/. Both sides are keyed by *sound* (千→qian1, セン→sen),
    never by the glyph — the reason the per-symbol slug is gone. card_audio_keys is
    the single definition, shared with build-graph's graph-panel nodes."""
    card.update(card_audio_keys(card.get("cn"), card.get("jp")))


def load_referents():
    """Referent-keyed image store (data/referents.json) → {slug: [{src, credit}]}.
    Homed on the referent, not the glyph, so one curated asset serves every glyph
    that denotes it (木/林/森 → tree) and doubles as the cross-program label anchor."""
    path = DATA / "referents.json"
    if not path.exists():
        return {}
    raw = read_json(path)
    store, lex = sentences_io.load(), sentences_io.lexicon()
    # An image's optional caption ({cn, jp, en}: a sentence about what it shows; inline
    # for a clip, else resolved from its data/sentences.json ids) rides along, with the
    # sentence's linked tokens (`seg`) when it has them, and so does its solid
    # (data/clips.py SOLIDS: a model shared/solid.js turns), and its lead flag
    # (data/clips.py LEADS: the clip takes the radical page's big slot) and, for a
    # clip, its tile colour (`bg`), which fills the slot around it.
    return {slug: [{"src": f"../shared/referents/{im['file']}",
                    "credit": im.get("credit", ""), "license": im.get("license", ""),
                    **({"caption": cap} if (cap := sentences_io.caption(im, store)) else {}),
                    **({"seg": sg} if (sg := sentences_io.segs(im, store, lex)) else {}),
                    **({"solid": im["solid"]} if im.get("solid") else {}),
                    **({"lead": True} if im.get("lead") else {}),
                    **({"bg": im["bg"]} if im.get("bg") else {})}
                   for im in ent.get("images", [])]
            for slug, ent in raw.items()}


def attach_referents(card, refmap):
    """Attach the referent's images to a card via its meaning-slug (CN gloss)."""
    gloss = card.get("cn", {}).get("gloss", "")
    imgs = refmap.get(referent_slug(gloss)) if gloss else None
    if imgs:
        card["referents"] = [{"label": gloss, "images": imgs}]


def attach_kangxi_senses(card, sym, ref, refmap, shape=None, also=None, only=None):
    """A radical's card shows its KANGXI sense: the CN sense the spine's `referent`
    names (data/kangxi.json). Usually that is the primary gloss; for a radical whose
    original sense differs from modern use (又 a right hand, now "again") it is one of
    the symbol's `senses.cn`, and the card's CN gloss becomes that sense's, so the
    radical pages read the original. The glyph's own gloss is untouched everywhere
    else (character cards, words, graph).

    Images show only what the Kangxi scheme assigns, never modern use (止's "stop"
    photos stay on character cards): the original sense (role "original") and, when
    the spine names one, the radical's shape as a component (role "shape": 儿's legs).
    A spine row may also opt in to one other sense with `also` (role "now"), for a
    radical whose later sense is about as old as the writing itself: 八 "divide" is the
    original, but 八 already means "eight" in the oracle bones.

    A spine row's `images` (file names) narrows the original sense to those of its
    referent's pictures, where the radical's shape is the point and the referent's other
    pictures would contradict it: 匚 opens to the right, but the box referent's photos
    (shared with 箱子) mostly open at the top, which is 凵's shape. No `images`: all."""
    primary = card["cn"].get("gloss", "")
    cn = [(primary, referent_slug(primary))]
    cn += [(s["gloss"], s["denotes"]) for s in (sym.get("senses") or {}).get("cn") or []]
    cn.sort(key=lambda s: s[1] != ref)
    if cn[0][1] == ref and cn[0][0] != primary:
        card["cn"] = {**card["cn"], "gloss": cn[0][0]}
    gloss_of = {}
    for gloss, slug in cn:
        gloss_of.setdefault(slug, gloss)
    def imgs(role, slug):
        ims = refmap.get(slug) or []
        if role == "original" and only is not None:
            ims = [im for im in ims if im["src"].rsplit("/", 1)[-1] in only]
        return ims
    blocks = [{"label": gloss_of.get(slug, slug), "role": role, "images": imgs(role, slug)}
              for role, slug in (("original", ref), ("shape", shape), ("now", also)) if slug and imgs(role, slug)]
    if blocks:
        card["referents"] = blocks


def containers(syms, forms, alias=None):
    """Every glyph whose authored `composes` reaches one of `forms` (the radical and
    its variant shapes, 水 + 氵), transitively. A glyph with no card yet (包 before it
    is carded) can't be known, so it isn't marked: card it to light it up. A glyph
    written in another of a card's forms (囲, on 围's card) is checked as that card."""
    memo = {}
    alias = alias or {}

    def has(g, seen=()):
        g = alias.get(g, g)
        if g in forms:
            return True
        if g not in memo:
            memo[g] = g not in seen and any(has(p, seen + (g,)) for p in (syms.get(g) or {}).get("composes") or [])
        return memo[g]
    return has


def mark_radical(card, has):
    """Per sentenced image: `hit`, the characters in its sentences that contain this
    card's radical, for the page's highlight toggle. Copies each image, because
    refmap's image dicts are shared between cards."""
    for block in card.get("referents", []):
        imgs = []
        for im in block["images"]:
            hit = sorted({ch for toks in (im.get("seg") or {}).values() for t in toks for ch in t["t"] if has(ch)})
            imgs.append({**im, "hit": hit} if hit else im)
        block["images"] = imgs


def s(v):
    return json.dumps(v, ensure_ascii=False)


def inline_obj(d, order):
    return "{ " + ", ".join(f"{s(k)}: {s(d[k])}" for k in order if k in d) + " }"


def lang_block(v):
    seg = [f'{s("name")}: {s(v["name"])}, {s("reading")}: {s(v.get("reading",""))}, '
           f'{s("gloss")}: {s(v.get("gloss",""))}']
    if "extra" in v:
        seg.append(f'{s("extra")}: {s(v["extra"])}')
    if "appearsIn" in v:
        seg.append(f'{s("appearsIn")}: ' + inline_obj(v["appearsIn"], ["char", "reading", "gloss"]))
    if "everyday" in v:
        seg.append(f'{s("everyday")}: ' + inline_obj(v["everyday"], ["kind", "form", "text", "merged"]))
    return "{\n            " + ",\n            ".join(seg) + "\n          }"


def emit_card(c):
    L = ["        {"]
    for k in ("glyph", "tag", "image", "animated"):
        L.append(f'          {s(k)}: {s(c[k])},')
    for k in ("cnAudioKey", "cnExAudioKey", "jpAudioKey", "jpExAudioKey"):  # present only for readings with a sound key
        if k in c:
            L.append(f'          {s(k)}: {s(c[k])},')
    if "script" in c:  # simplified↔traditional block (docs/traditional-script.md), compact
        L.append(f'          {s("script")}: {json.dumps(c["script"], ensure_ascii=False)},')
    fields = [f'"cn": {lang_block(c["cn"])}', f'"jp": {lang_block(c["jp"])}']
    L += [f'          {f}' + ("," if i < len(fields) - 1 else "") for i, f in enumerate(fields)]
    L.append("        }")
    return "\n".join(L)


def dump_cardfile(cards):
    body = ",\n".join(emit_card(c) for c in cards)
    return ('{\n  "groups": [\n    {\n      "title": "",\n      "sub": "",\n'
            '      "cards": [\n' + body + "\n      ]\n    }\n  ]\n}\n")


def build_kangxi_page(syms):
    """Join our kangxi-tagged symbols to the 214-radical reference spine by NUMBER;
    emit one card per radical (real projection where we have the symbol, else a
    greyed stub), grouped by stroke count, then a non-Kangxi component annex."""
    ref = read_json(DATA / "kangxi.json")["radicals"]
    by_num = {sym["kangxi"]: sym for sym in syms.values() if sym.get("kangxi")}
    refmap = load_referents()
    alias = sentences_io.forms(syms)

    cats = categories()
    kwords = kind_words()
    by_strokes = defaultdict(list)
    real = 0
    for e in ref:
        if e["num"] in by_num:
            c = to_card(by_num[e["num"]])
            c["kx"] = e["num"]
            if by_num[e["num"]].get("kangxiNote"):   # one-line note on the radical's modern use
                c["kxNote"] = by_num[e["num"]]["kangxiNote"]
            stamp_audio(c)                    # CN + JP audio → /audio/{cn,jp}/ banks
            attach_kangxi_senses(c, by_num[e["num"]], e["referent"], refmap, e.get("shape"), e.get("also"), e.get("images"))
            mark_radical(c, containers(syms, {e["glyph"], *e.get("variants", [])}, alias))
            if e["referent"] in cats:         # its original sense has kinds: link /kinds/<slug>/
                c["kinds"] = {"slug": e["referent"], "title": kinds_title(e["referent"], kwords)}
            real += 1
        else:
            c = {"stub": True, "glyph": e["glyph"], "kx": e["num"],
                 "pinyin": e["pinyin"], "meaning": e["meaning"], "strokes": e["strokes"]}
        by_strokes[e["strokes"]].append(c)

    groups = []
    for st in sorted(by_strokes):
        # reals (full cards) first, then stub tiles — both in canonical number order
        cards = sorted(by_strokes[st], key=lambda c: (c.get("stub", False), c["kx"]))
        groups.append({"title": f"{st} 画", "sub": f"{st} stroke" + ("s" if st > 1 else ""),
                       "cards": cards})

    annex = [to_card(s) for s in syms.values() if on_components(s)]
    for c in annex:
        stamp_audio(c)
        attach_referents(c, refmap)
    if annex:
        groups.append({"title": "非部首部件", "sub": "non-Kangxi components", "cards": annex})

    path = ROOT / "kangxi/kangxi.json"
    path.parent.mkdir(exist_ok=True)
    text = json.dumps({"groups": groups}, ensure_ascii=False, indent=2) + "\n"
    reparsed = [c for g in json.loads(text)["groups"] for c in g["cards"]]
    assert reparsed == [c for g in groups for c in g["cards"]], "kangxi: emit/parse mismatch"
    path.write_text(text)
    total = sum(len(g["cards"]) for g in groups)
    print(f"{'kangxi.json':24} {total:3} cards ({real}/214 real, {214 - real} stub, "
          f"{len(annex)} annex)")


RADICAL_SHELL = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>康熙部首</title>
<link rel="preconnect" href="https://cdn.jsdelivr.net">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/lxgw-wenkai-webfont/lxgwwenkai-regular.css">
<link rel="stylesheet" href="/shared/base.css">
<link rel="stylesheet" href="/shared/radical-page.css">
<script src="/shared/nav.js" defer></script>
</head>
<body class="bg-cream">
<main class="kx-wrap"><div id="kx"></div></main>
<div id="lb"><img alt=""><div class="lb-cap"></div></div>
<script src="/shared/base.js"></script>
<script src="/shared/vendor/hanzi-writer.min.js"></script>
<script src="/shared/cards3.js"></script>
<script src="/kangxi/radical.js"></script>
</body>
</html>
"""


def build_radical_template():
    """The one page behind every /kangxi/<n>/ and /kangxi/<glyph>/ route: nginx (and
    scripts/dev-server.py locally) serve it for each, and kangxi/radical.js reads the
    radical from the URL and renders it from kangxi.json."""
    (ROOT / "kangxi" / "radical.html").write_text(RADICAL_SHELL, encoding="utf-8")
    print(f"{'kangxi/radical.html':24}   1 template for the 214 radical routes")


def categories():
    """{category slug: [kind slugs]} from data/referents.json `isa` (a kind names the
    referent it is a kind of: cardboard-box isa box), kinds in file order."""
    path = DATA / "referents.json"
    out = defaultdict(list)
    for slug, ent in (read_json(path) if path.exists() else {}).items():
        for parent in ent.get("isa") or []:
            out[parent].append(slug)
    return dict(out)


def kind_words():
    """{referent slug: {cn|jp: {text, reading?}}}: the first word in data/words.json
    that `denotes` each referent, per language. A kana-only word (スーツケース) carries
    no separate reading. Falls back to a referent's plain-text `word` where no word
    denotes it yet (kind_word)."""
    out = defaultdict(dict)
    for w in load_words():
        lang = w.get("audience")
        if lang in ("cn", "jp") and w.get("denotes") and lang not in out[w["denotes"]]:
            out[w["denotes"]][lang] = {"text": w["surface"],
                                       **({"reading": w["reading"]}
                                          if w.get("reading") and w["reading"] != w["surface"] else {})}
    return dict(out)


def kind_word(slug, ent, words):
    """One referent's word per language: the ingested word, else the plain-text `word`."""
    return {**ent.get("word", {}), **words.get(slug, {})}


def kinds_title(cat, words):
    """A category page's title per language, from the category's word:
    各种箱子 / いろいろな箱 / kinds of box."""
    ent = read_json(DATA / "referents.json").get(cat, {})
    w, label = kind_word(cat, ent, words), ent.get("label", cat)
    return {"cn": f"各种{w['cn']['text']}" if "cn" in w else label,
            "jp": f"いろいろな{w['jp']['text']}" if "jp" in w else label,
            "en": f"kinds of {label}"}


KINDS_SHELL = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>各种</title>
<link rel="preconnect" href="https://cdn.jsdelivr.net">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/lxgw-wenkai-webfont/lxgwwenkai-regular.css">
<link rel="stylesheet" href="/shared/base.css">
<link rel="stylesheet" href="/shared/radical-page.css">
<link rel="stylesheet" href="/kinds/kinds.css">
<script src="/shared/nav.js" defer></script>
</head>
<body class="bg-cream">
<main class="kx-wrap"><div id="kx"></div></main>
<div id="lb"><img alt=""><div class="lb-cap"></div></div>
<script src="/shared/base.js"></script>
<script src="/kinds/kinds.js"></script>
</body>
</html>
"""


def build_kinds_page():
    """/kinds/<slug>/: a category referent (one that other referents are `isa` kinds of)
    and its kinds, each with its images and plain-text word per language. The Kangxi
    radicals whose original sense is the category link here (and it back to them).
    One shell per category (no server rewrite needed) plus /kinds/ listing them all."""
    path = DATA / "referents.json"
    raw = read_json(path) if path.exists() else {}
    refmap = load_referents()
    by_ref = {e["referent"]: e for e in read_json(DATA / "kangxi.json")["radicals"]}
    words = kind_words()
    out = {}
    for cat, kinds in categories().items():
        ent = raw.get(cat, {})
        rad = by_ref.get(cat)
        w = kind_word(cat, ent, words)
        out[cat] = {"label": ent.get("label", cat), "title": kinds_title(cat, words),
                    **({"word": w} if w else {}),
                    **({"note": ent["kindsNote"]} if ent.get("kindsNote") else {}),
                    **({"radical": {"glyph": rad["glyph"], "kx": rad["num"]}} if rad else {}),
                    "images": refmap.get(cat, []),
                    "kinds": [{"slug": k, "label": raw[k].get("label", k),
                               **({"word": kind_word(k, raw[k], words)}
                                  if kind_word(k, raw[k], words) else {}),
                               "images": refmap.get(k, [])} for k in kinds]}
    root = ROOT / "kinds"
    root.mkdir(exist_ok=True)
    (root / "kinds.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n")
    (root / "index.html").write_text(KINDS_SHELL, encoding="utf-8")
    for cat in out:
        (root / cat).mkdir(exist_ok=True)
        (root / cat / "index.html").write_text(KINDS_SHELL, encoding="utf-8")
    n = sum(len(c["kinds"]) for c in out.values())
    print(f"{'kinds.json':24} {len(out):3} categories, {n} kinds")


def build_addon_decks(syms):
    """One level-grouped deck per add-on that declares a DECK path (served only behind
    the private login — scripts/nginx.conf): every symbol the add-on tags, under the
    earliest level it reaches on any of its tiers, plus that level's tagged words.
    A deck carries only its own add-on's tier fields — the courses stay decoupled, and
    the public pages carry none."""
    words = load_words()
    for a in discover():
        if not hasattr(a, "DECK"):
            continue
        levels = defaultdict(lambda: {"cards": [], "words": []})
        for sym in syms.values():
            c = to_card(sym, a.TIERS)
            lv = [c[t["card"]]["level"] for t in a.TIERS if c.get(t["card"])]
            if not lv:
                continue
            stamp_audio(c)
            levels[min(lv)]["cards"].append(c)
        for w in words:
            p = w.get("program")
            if p and p["source"] == a.PROGRAM:
                levels[p["level"]]["words"].append(
                    {k: w[k] for k in ("surface", "reading", "gloss") if k in w})
        groups = [{"title": f"Lv.{lv}", "sub": f"level {lv}", **levels[lv]}
                  for lv in sorted(levels)]
        path = Path(a.DECK)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"groups": groups}, ensure_ascii=False, indent=2) + "\n")
        n = sum(len(g["cards"]) for g in groups)
        print(f"{a.PROGRAM + ' deck':24} {n:3} cards, "
              f"{sum(len(g['words']) for g in groups)} words, {len(groups)} levels")


def main():
    syms = load_symbols()
    pages = [
        ("strokes",    ROOT / "strokes/strokes.json",       on_strokes),
        ("characters", ROOT / "characters/characters.json", on_characters),
    ]
    for name, path, rule in pages:
        cards = [to_card(sym) for sym in syms.values() if rule(sym)]
        for c in cards:
            stamp_audio(c)
        path.parent.mkdir(exist_ok=True)
        text = dump_cardfile(cards)
        # validity + content check: reparse must equal the projected cards
        reparsed = [c for grp in json.loads(text)["groups"] for c in grp["cards"]]
        assert reparsed == cards, f"{name}: emit/parse mismatch"
        path.write_text(text)
        print(f"{name+'.json':24} {len(cards):3} cards")

    build_kangxi_page(syms)
    build_radical_template()
    build_kinds_page()
    build_addon_decks(syms)

    char_only = [g for g, sym in syms.items()
                 if sym["class"] == "char" and not on_kangxi(sym)]
    print("character-only (not Kangxi radicals):", " ".join(char_only))
    return 0


if __name__ == "__main__":
    sys.exit(main())

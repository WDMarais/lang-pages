#!/usr/bin/env python3
"""Project the symbol substrate onto the lang-pages card files.

    data/symbols/*.json  ──(membership rules in symbols_io)──▶
        strokes/strokes.json       on_strokes
        characters/characters.json on_characters
        kangxi/kangxi.json         on_kangxi ⋈ data/kangxi.json (the 214 spine)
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
    PROGRAM_TIERS,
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
    return {slug: [{"src": f"../shared/referents/{im['file']}",
                    "credit": im.get("credit", ""), "license": im.get("license", "")}
                   for im in ent.get("images", [])]
            for slug, ent in raw.items()}


def attach_referents(card, refmap):
    """Attach the referent's images to a card via its meaning-slug (CN gloss)."""
    gloss = card.get("cn", {}).get("gloss", "")
    imgs = refmap.get(referent_slug(gloss)) if gloss else None
    if imgs:
        card["referents"] = [{"label": gloss, "images": imgs}]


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
    # program tiers — order + per-tier field lists come from the PROGRAM_TIERS
    # registry (symbols_io, filled by the add-ons; none present → no tier fields).
    # An always-present tier (WK radical) leads and may be null; the rest follow
    # only when the card carries them.
    for t in [t for t in PROGRAM_TIERS if t.get("always")] + \
             [t for t in PROGRAM_TIERS if not t.get("always")]:
        if t["card"] in c:
            v = c[t["card"]]
            fields.append(f'{s(t["card"])}: '
                          + ("null" if v is None else inline_obj(v, t["fields"])))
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

    by_strokes = defaultdict(list)
    real = 0
    for e in ref:
        if e["num"] in by_num:
            c = to_card(by_num[e["num"]])
            c["kx"] = e["num"]
            stamp_audio(c)                    # CN + JP audio → /audio/{cn,jp}/ banks
            attach_referents(c, refmap)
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


def build_addon_decks(syms):
    """One level-grouped deck per add-on that declares a DECK path (served only behind
    the private login — scripts/nginx.conf): every symbol the add-on tags, under the
    earliest level it reaches on any of its tiers, plus that level's tagged words.
    A deck carries only its own add-on's tier fields — the courses stay decoupled."""
    words = load_words()
    for a in discover():
        if not hasattr(a, "DECK"):
            continue
        mine = {t["card"] for t in a.TIERS}
        others = {t["card"] for t in PROGRAM_TIERS} - mine
        levels = defaultdict(lambda: {"cards": [], "words": []})
        for sym in syms.values():
            c = to_card(sym)
            lv = [c[k]["level"] for k in mine if c.get(k)]
            if not lv:
                continue
            for k in others:
                c.pop(k, None)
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
    build_addon_decks(syms)

    char_only = [g for g, sym in syms.items()
                 if sym["class"] == "char" and not on_kangxi(sym)]
    print("character-only (not Kangxi radicals):", " ".join(char_only))
    return 0


if __name__ == "__main__":
    sys.exit(main())

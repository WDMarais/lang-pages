"""WaniKani add-on: WK's tags on our glyphs and words, derived from WK's own data.

Contract with the core build (data/addons.py): ORDER, PROGRAM, TIERS, overlay(),
check(rep, syms, words). Standard library only, no core imports — this directory
is meant to become its own (private) repo.

  manifest.json  WK's subjects (fetch.py pulls it from the API) — WK's facts
  links.json     our judgments about them (see derive below)
  .cache/        the raw API dump, with WK's mnemonics etc. — never committed
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
MANIFEST = HERE / "manifest.json"
LINKS = HERE / "links.json"

ORDER = 10
PROGRAM = "wanikani"
KINDS = {"meaning", "mnemonic"}

# Tier rows for the core registry (symbols_io.PROGRAM_TIERS documents the columns).
TIERS = [
    {"source": "wanikani", "role": "radical", "lang": "jp", "card": "wk",
     "nest": None, "fields": ["name", "level", "kind", "glyph", "icon"],
     "rename": {"glyph": "altglyph"}, "always": True},
    {"source": "wanikani", "role": "kanji", "lang": "jp", "card": "kanji",
     "nest": "kanji", "fields": ["name", "readings", "on", "kun", "level"]},
]


def _read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _kata(s):
    return "".join(chr(ord(c) + 0x60) if "ぁ" <= c <= "ゖ" else c for c in s)


def overlay(manifest=None, links=None):
    """The WK overlay, derived rather than authored: every WK radical/kanji/vocab in
    the manifest becomes a tag on the glyph/word of the same characters, at WK's own
    per-role level (a glyph is its radical at one level, its kanji at another).
    links.json supplies only what WK can't: which of OUR glyphs a WK item stands for
    when the characters differ (八 → radical ハ, 亻 → ｲ, 与 → #beggar, 戶 → 戸), and
    per-radical `kind` (meaning|mnemonic — overrides the default of "meaning iff the
    radical's name is its kanji's meaning"), `icon`, `altglyph`.
    Entries cover all of WK; the core loaders keep only the glyphs/words we have."""
    m = manifest if manifest is not None else _read(MANIFEST)
    lk = (links if links is not None else _read(LINKS))["glyphs"]
    items = {"radical": {}, "kanji": {}, "word": {}}
    for level, tiers in m["levels"].items():
        for tier, its in tiers.items():
            role = "word" if tier in ("vocabulary", "kana_vocabulary") else tier
            for it in its:
                items[role].setdefault(it["c"], {**it, "level": int(level)})
    # glyph → WK item key per role: identity, except where a link claims an item
    # (the claimed key then stops matching by identity — ネ isn't 礻's radical twice)
    owner = {r: {} for r in ("radical", "kanji")}
    for g, ln in lk.items():
        for r in owner:
            if r in ln:
                owner[r][ln[r]] = g
    glyphs = {}
    for c, it in items["radical"].items():
        g = owner["radical"].get(c, c)
        ln = lk.get(g, {})
        kanji = items["kanji"].get(c)
        kind = ln.get("kind") or ("meaning" if kanji and kanji["meaning"] == it["meaning"]
                                  else "mnemonic")
        e = {"lang": "jp", "role": "radical", "name": it["meaning"], "kind": kind,
             "level": it["level"]}
        e.update({f: ln[f] for f in ("icon", "altglyph") if f in ln})
        glyphs.setdefault(g, []).append(e)
    for c, it in items["kanji"].items():
        g = owner["kanji"].get(c, c)
        # the card shape: on'yomi (katakana) in `readings` + `on`, kun'yomi in `kun`;
        # a kanji with no on'yomi carries its kun'yomi in `readings` instead
        on, kun = [_kata(r) for r in it.get("on", [])], it.get("kun", [])
        e = {"lang": "jp", "role": "kanji", "name": it["meaning"],
             "readings": on or kun, "on": bool(on), "level": it["level"]}
        if on and kun:
            e["kun"] = kun
        glyphs.setdefault(g, []).append(e)
    words = {f"{c}@jp": {"kind": "vocab", "level": it["level"]}
             for c, it in items["word"].items()}
    return {"program": "wanikani", "derived": True, "glyphs": glyphs, "words": words}


def check(rep, syms, words):
    """links.json: each key an existing glyph; each radical/kanji link a real item in
    the manifest's matching tier, claimed by one glyph only; kind valid."""
    if not LINKS.exists() or not MANIFEST.exists():
        return
    have = {"radical": set(), "kanji": set()}
    for tiers in _read(MANIFEST)["levels"].values():
        for r in have:
            have[r] |= {it["c"] for it in tiers.get(r, [])}
    claimed = {}
    for g, ln in _read(LINKS)["glyphs"].items():
        where = f"addons/wanikani/links glyph {g}"
        if g not in syms:
            rep.err(where, "no such symbol (dangling link)")
        for r in have:
            if r in ln:
                if ln[r] not in have[r]:
                    rep.err(where, f"{r} {ln[r]!r} is not a WK {r} in manifest.json")
                if (prev := claimed.setdefault((r, ln[r]), g)) != g:
                    rep.err(where, f"{r} {ln[r]!r} already linked from {prev}")
        if "kind" in ln and ln["kind"] not in KINDS:
            rep.err(where, f"kind {ln['kind']!r} not in {sorted(KINDS)}")
        if extra := set(ln) - {"radical", "kanji", "kind", "icon", "altglyph"}:
            rep.err(where, f"unknown link field(s) {sorted(extra)}")

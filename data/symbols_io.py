#!/usr/bin/env python3
"""Shared substrate access + projection helpers.

data/symbols/<glyph>.json is now the SOURCE OF TRUTH (bare form + composition +
a uniform program-instantiation list). Everything else — the page card files and
the content graph — is projected from it. This module holds the loader, the
symbol→card projection, and the page-membership rules so build-pages.py and
build-graph.py agree on one definition.
"""
import re

from paths import ROOT, DATA, SYM, read_json  # noqa: F401  (ROOT/DATA re-exported)
from phonetics import cn_key
from phonetics_jp import kana_key


def _first_sense(gloss):
    """The one sense that names the referent: text before the first ';', with
    parentheticals dropped and whitespace collapsed. Shared by referent_slug and
    referent_label so the identity and its prose can never disagree."""
    # Parentheticals go FIRST: a gloss may carry a ';' inside one ("… yen (currency
    # counter, e.g. 千円；…)"), and splitting before stripping cuts the parenthetical
    # in half, leaving an unbalanced '(' that no longer matches and rides into the label.
    return re.sub(r"\s+", " ", re.sub(r"\(.*?\)", "", gloss).split(";")[0]).strip()


def referent_slug(gloss):
    """Canonical ASCII key for a meaning — the language-neutral referent id shared
    by every glyph that denotes it (so a curated referent image is looked up once,
    not per-glyph). First sense, parentheticals dropped, leading 'to ' dropped."""
    s = re.sub(r"^to\s+", "", _first_sense(gloss).lower())
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def referent_label(gloss):
    """A referent's label: its identity rendered as prose, NOT a gloss restatement.

    Only the first sense, because that is the sense the slug is minted from and so
    the only one every denoter agrees on. A gloss's later senses are that glyph's
    own — 会 'can; ... meeting, association; will, be likely to' and 可 'can' share
    only 'can', and a shared referent labelled with 会's full gloss tells 可's reader
    something false. Keeping 'to ' (unlike the slug) so 'to give' reads as English.

    Whoever mints a referent, the label comes out the same — which is the point.
    It used to be whichever denoter the build reached first, via setdefault."""
    return _first_sense(gloss)


def _as_list(reading):
    """A sense/reading value is a string OR a list (polyphony within one sense);
    normalise to a list. None/absent → empty list."""
    if reading is None:
        return []
    return list(reading) if isinstance(reading, list) else [reading]


def resolve_senses(sym):
    """The glyph's NON-PRIMARY senses, per language (`sym['senses'] = {cn: [...],
    jp: [...]}`), with each sense's reading resolved: a sense that omits its reading
    inherits THAT LANGUAGE's sense 0 (the `readings.<lang>` block) — see
    docs/sense-model.md. CN and JP senses are independent; they align only by sharing
    a `denotes` referent. Sense 0 itself is excluded (it *is* the readings block).
    Returns a flat list, CN senses then JP, of
        {lang, gloss, denotes, readings: [reading...]}
    with readings always a list (possibly empty when L has no primary to inherit).
    Purely projective — the gate validates the raw shape; build/audio consume this."""
    base = sym.get("readings") or {}
    out = []
    for lang in ("cn", "jp"):
        for sense in (sym.get("senses") or {}).get(lang) or []:
            own = sense.get("reading")
            out.append({
                "lang": lang,
                "gloss": sense.get("gloss", ""),
                "denotes": sense.get("denotes", ""),
                "readings": _as_list(own if own is not None
                                     else (base.get(lang) or {}).get("reading")),
            })
    return out


def load_symbols():
    """Ordered {glyph: symbol} following data/symbols/_spine.json (the editorial
    order); any file missing from the spine is appended sorted, so nothing is
    silently dropped."""
    spine = read_json(SYM / "_spine.json")["order"]
    files = {f.stem: f for f in SYM.glob("*.json") if not f.name.startswith("_")}
    order = [g for g in spine if g in files] + sorted(set(files) - set(spine))
    return apply_programs({g: read_json(files[g]) for g in order})


# ── program overlays: WK/PD tags live OUTSIDE the symbol/word files ─────────
# Each course's tags sit in their own file under data/programs/, never in the core
# symbol or word source (docs: program separation). Loaders merge them back so every
# consumer sees `sym["programs"]` / `word["program"]` exactly as before. Overlay shape:
#   {"program": <source>, "glyphs": {glyph: [tier entry…]}, "words": {"surface@aud": {…}}}
# Entries omit `source` — the file says it once; the merge restores it, first.
PROGRAMS = DATA / "programs"
PROGRAM_OVERLAYS = ["pandanese.json"]          # hand-authored (PD has no API)
WK_MANIFEST = PROGRAMS / "wanikani.json"       # WK's facts, pulled by fetch-wanikani.py
WK_LINKS = PROGRAMS / "wanikani-links.json"    # our judgments about them


def _kata(s):
    return "".join(chr(ord(c) + 0x60) if "ぁ" <= c <= "ゖ" else c for c in s)


def derive_wanikani(manifest=None, links=None):
    """The WK overlay, derived rather than authored: every WK radical/kanji/vocab in
    the manifest becomes a tag on the glyph/word of the same characters, at WK's own
    per-role level (a glyph is its radical at one level, its kanji at another).
    wanikani-links.json supplies only what WK can't: which of OUR glyphs a WK item
    stands for when the characters differ (八 → radical ハ, 亻 → ｲ, 与 → #beggar,
    戶 → 戸), and per-radical `kind` (meaning|mnemonic — overrides the default of
    "meaning iff the radical's name is its kanji's meaning"), `icon`, `altglyph`.
    Entries cover all of WK; apply_programs / load_words keep only ours."""
    m = manifest if manifest is not None else read_json(WK_MANIFEST)
    lk = (links if links is not None else read_json(WK_LINKS))["glyphs"]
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


def load_program_overlays():
    """[(source, overlay)]: the derived WK overlay, then each hand overlay present."""
    out = [("wanikani", derive_wanikani())] if WK_MANIFEST.exists() else []
    for name in PROGRAM_OVERLAYS:
        if (p := PROGRAMS / name).exists():
            ov = read_json(p)
            out.append((ov["program"], ov))
    return out


def word_tag(w):
    """A word's overlay key — surface + audience, unique per word (大人 cn ≠ 大人 jp)."""
    return f"{w['surface']}@{w['audience']}"


def apply_programs(syms, overlays=None):
    """Merge overlay tier entries onto each symbol's `programs` list (in place)."""
    for source, ov in overlays if overlays is not None else load_program_overlays():
        for g, entries in ov.get("glyphs", {}).items():
            if g in syms:
                syms[g].setdefault("programs", []).extend(
                    {"source": source, **e} for e in entries)
    for s in syms.values():
        s.setdefault("programs", [])
    return syms


def load_words(overlays=None):
    """data/words.json's word list, each with its overlay `program` merged back."""
    words = read_json(DATA / "words.json").get("words", [])
    tags = {}
    for source, ov in overlays if overlays is not None else load_program_overlays():
        for k, e in ov.get("words", {}).items():
            tags[k] = {"source": source, **e}
    for w in words:
        if (t := tags.get(word_tag(w))) is not None:
            w["program"] = t
    return words


# ── page-membership rules — one axis per rule ────────────────────────────────
# The old on_radicals unioned three distinct axes (Kangxi ∪ component ∪ "a program
# teaches it as a radical") into one muddle. Untangled: each axis is its own rule,
# and program-radical NO LONGER drives membership — that a course happens to teach
# 七/上/メ as a "radical" is an accident of the course, not a fact about the glyph,
# so it stays only as a per-card annotation (to_card still surfaces the WK item).
def on_strokes(sym):
    return sym["class"] == "stroke"


def on_kangxi(sym):
    """The canonical 214 Kangxi radicals — the principled 'radical' axis. A glyph
    is here iff it carries a Kangxi number (亠 is #8, so it stays; 七/上/千/才 fall
    off — WK-radical ≠ Kangxi-radical). The /kangxi/ page joins these to the 214
    reference spine by number; see data/kangxi.json + build-pages."""
    return bool(sym.get("kangxi"))


def on_components(sym):
    """Non-Kangxi structural components — the small residue of building-block
    shapes that are neither Kangxi radicals, standalone chars, nor single strokes
    (ナ ト メ 𠂉). Surfaced as the annex on /kangxi/."""
    return sym["class"] == "comp" and not sym.get("kangxi")


def on_characters(sym):
    """The full standalone-character inventory. Overlaps /kangxi/ for chars that
    are also Kangxi radicals (大, 木, 口) — one symbol, two projected views.
    Excludes `form_only` stubs — the CN-first Kangxi promotion (glyph + reading +
    stroke data, no JP/programs/examples yet) shows only on /kangxi/ until a
    content pass fleshes it out, so /characters/ stays a curated real-card deck."""
    return sym["class"] == "char" and not sym.get("form_only")


# ── source-program tiers: single source of truth ────────────────────────────
# A glyph's programs[] entries (keyed by source+role) project onto flat card
# fields and, in the graph, nest back onto a per-language `program` object. Each
# tier is described ONCE here; to_card + bind_programs/unbind_programs (below) and
# build-pages.emit_card all derive from it, so adding a tier (e.g. a WK/PD vocab
# item) is a single row rather than a parallel edit at four hand-rolled sites.
#   card    flat card-field name (wk/kanji/pd/pdc)
#   lang    which language binding the tier rides on (WK=jp, Pandanese=cn)
#   nest    None → the tier's fields flatten onto `program`; else nested under
#           program[nest] (WK ships radical+kanji, Pandanese radical+character —
#           the primary/radical tier flattens, the single-glyph tier nests)
#   fields  card-side field names, in canonical emit order; absent ones are skipped
#   rename  card-field → symbol/graph-field, for the lone altglyph↔glyph mismatch
#   always  card always carries this key (None when absent) — only the WK radical
PROGRAM_TIERS = [
    {"source": "wanikani", "role": "radical", "lang": "jp", "card": "wk",
     "nest": None, "fields": ["name", "level", "kind", "glyph", "icon"],
     "rename": {"glyph": "altglyph"}, "always": True},
    {"source": "wanikani", "role": "kanji", "lang": "jp", "card": "kanji",
     "nest": "kanji", "fields": ["name", "readings", "on", "kun", "level"]},
    {"source": "pandanese", "role": "radical", "lang": "cn", "card": "pd",
     "nest": None, "fields": ["name", "level", "kind", "icon"]},
    {"source": "pandanese", "role": "character", "lang": "cn", "card": "pdc",
     "nest": "character", "fields": ["name", "kind", "level"]},
]
TIER_BY_CARD = {t["card"]: t for t in PROGRAM_TIERS}


def _pick(entry, src):
    """Copy `entry`'s fields out of dict `src`, applying the card↔store rename and
    skipping absent (optional) fields. Same mapping both directions — the store key
    for card-field f is rename[f], whether `src` is a symbol program or a graph one."""
    rn = entry.get("rename", {})
    return {f: src[rn.get(f, f)] for f in entry["fields"] if rn.get(f, f) in src}


# ── symbol → card (the lang-pages presentation shape) ───────────────────────
def to_card(sym):
    prog = {(p["source"], p["role"]): p for p in sym.get("programs", [])}
    card = {
        "glyph": sym["glyph"],
        "tag": sym["class"],
        "image": sym["form"]["image"],
        "animated": sym["form"]["animated"],
        "cn": sym["readings"]["cn"],
        "jp": sym["readings"]["jp"],
    }
    # script correspondence (simplified↔traditional); orthographic, not a tier —
    # see docs/traditional-script.md. Passed through so both projections carry it.
    if "script" in sym:
        card["script"] = sym["script"]
    for t in PROGRAM_TIERS:
        p = prog.get((t["source"], t["role"]))
        if p:
            card[t["card"]] = _pick(t, p)
        elif t.get("always"):
            card[t["card"]] = None
    return card


def card_audio_keys(cn, jp):
    """A card/node's content-keyed audio bank keys, from its CN/JP reading views:
    cnAudioKey/cnExAudioKey → /audio/cn/, jpAudioKey/jpExAudioKey → /audio/jp/. Keyed
    by *sound* (千→qian1, セン→sen), never the glyph — which is why the per-symbol slug
    is gone. The ONE definition, so build-pages (cards) and build-graph (graph-panel
    nodes) never drift. Returns only the keys that exist — a readingless view
    contributes nothing (cards3.js gates the play button on a reading)."""
    cn, jp = cn or {}, jp or {}
    out = {}
    if k := cn_key(cn.get("reading")):
        out["cnAudioKey"] = k
    if k := cn_key((cn.get("appearsIn") or {}).get("reading")):
        out["cnExAudioKey"] = k
    if k := kana_key(jp.get("reading")):
        out["jpAudioKey"] = k
    if k := kana_key((jp.get("appearsIn") or {}).get("reading")):
        out["jpExAudioKey"] = k
    return out


# ── card ⇄ graph `program` object (the two inverse graph projections) ────────
def bind_programs(lang, card):
    """Assemble the per-language `program` object for a binding from card fields:
    the radical tier flattens onto it, the single-glyph tier nests under its key."""
    prog, source = {}, None
    for t in PROGRAM_TIERS:
        if t["lang"] != lang:
            continue
        val = card.get(t["card"])
        if not val:
            continue
        source = t["source"]
        if t["nest"] is None:
            rn = t.get("rename", {})
            for f in t["fields"]:
                if f in val:
                    prog[rn.get(f, f)] = val[f]
        else:
            prog[t["nest"]] = {f: val[f] for f in t["fields"] if f in val}
    return {"source": source, **prog} if source else None


def unbind_programs(program, lang):
    """Inverse of bind_programs: recover the flat card fields from a binding's
    `program`. Presence of a top-level `name` marks the radical tier as present
    (a program carrying only the nested tier has none)."""
    out = {}
    for t in PROGRAM_TIERS:
        if t["lang"] != lang:
            continue
        val = None
        if program and program.get("source") == t["source"]:
            if t["nest"] is None:
                if "name" in program:
                    val = _pick(t, program)
            elif program.get(t["nest"]):
                val = {f: program[t["nest"]][f] for f in t["fields"]
                       if f in program[t["nest"]]}
        if val is not None:
            out[t["card"]] = val
        elif t.get("always"):
            out[t["card"]] = None
    return out

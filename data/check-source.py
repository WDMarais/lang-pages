#!/usr/bin/env python3
"""Source-integrity gate for the authored layer: data/symbols/*.json + words.json.

These are the hand-authored tier — the one the build faithfully *projects* rather
than validates, so a mistake here rides straight into the graph as a node that is
internally consistent but silently wrong (the round-trip proof still passes, the
deploy check still passes). This asserts the invariants the build ASSUMES, so an
authoring slip fails HERE with a clear locus instead of surfacing downstream as a
puzzling frontier node or a missing referent.

Structural only. A glyph's parts are its authored `composes` field, which build-graph
reads directly — so the old under-integration failure (a symbol landing with no parts
because a regenerated decomposition.json went stale) can no longer happen, and its gate
is gone. `composes` is validated in-place instead (a list of single glyphs, no
self-loop). Says nothing about whether generated files are current (that is re-running
the build) or what the box serves (that is check-deploy) — see those for the other two
seams in symbols -> build -> generated -> deployed.

  python3 data/check-source.py        ·  exit 0 clean · 1 hard error(s) · 2 load failure

Hard errors block; warnings are smells that the build tolerates (an unresolved part
becomes a frontier node by design, a spine omission is appended sorted) but that are
usually mistakes worth seeing.
"""
import json
import sys
import re

from paths import DATA, ROOT, SYM
from phonetics import cn_key
from phonetics_jp import kana_key
from addons import discover
import sentences_io
from symbols_io import PROGRAM_TIERS, load_program_overlays, referent_slug, word_tag, _as_list

TIER_BY_KEY = {(t["source"], t["role"]): t for t in PROGRAM_TIERS}
CLASSES = {"char", "comp", "stroke"}
AUDIENCES = {"cn", "jp"}
KINDS = {"meaning", "mnemonic"}
KANGXI_MAX = 214
REPRESENTATIONS = {"image", "sound", "motion", "scene", "sentence", "diagram"}
SOURCING_STATUSES = ("done", "later")   # mirrors sourcing-status.py


class Report:
    """Two buckets: errors fail the gate, warnings only print."""

    def __init__(self):
        self.errors = []
        self.warns = []

    def err(self, where, msg):
        self.errors.append((where, msg))

    def warn(self, where, msg):
        self.warns.append((where, msg))


def _str(v):
    return isinstance(v, str) and v.strip() != ""


def check_reading_view(rep, where, view):
    """One CN or JP reading view: name + gloss required; appearsIn if present must
    itself carry char/reading/gloss. `reading` (the phonetic) is OPTIONAL — form-only
    Kangxi promotions carry a gloss but no reading yet, and the build tolerates it
    (card_audio_keys simply mints no clip)."""
    for k in ("name", "gloss"):
        if not _str(view.get(k)):
            rep.err(where, f"reading.{k} missing or empty")
    ai = view.get("appearsIn")
    if ai is not None:
        if not isinstance(ai, dict):
            rep.err(where, "appearsIn is not an object")
        else:
            for k in ("char", "reading", "gloss"):
                if not _str(ai.get(k)):
                    rep.err(where, f"appearsIn.{k} missing or empty")


def _check_script_form(rep, where, key, form):
    """A `simplified`/`traditional` slot: a non-empty list of {glyph, when?}."""
    if not isinstance(form, list) or not form:
        rep.err(where, f"script.{key} must be a non-empty list of entries")
        return
    for e in form:
        if not isinstance(e, dict) or not _str(e.get("glyph")) or len(e["glyph"]) != 1:
            rep.err(where, f"script.{key} entry needs a single-char 'glyph'")
        elif "when" in e and not _str(e["when"]):
            rep.err(where, f"script.{key} 'when' must be a non-empty string")


def check_script(rep, where, script):
    """Validate a symmetric `script` block (docs/traditional-script.md). `keyed`
    names the axis the card `glyph` sits on (simplified|traditional|shinjitai,
    default simplified); the *other* Han form(s) are named under `simplified` /
    `traditional`, or `same: true` declares the two Han forms coincide."""
    if not isinstance(script, dict):
        rep.err(where, "script must be an object")
        return
    keyed = script.get("keyed", "simplified")
    if keyed not in ("simplified", "traditional", "shinjitai"):
        rep.err(where, f"script.keyed {keyed!r} not in ('simplified', 'traditional', 'shinjitai')")
    same = script.get("same")
    if same is not None and same is not True:
        rep.err(where, "script.same must be true when present")
    # the keyed Han axis IS the glyph — don't restate it as a named slot
    if keyed in ("simplified", "traditional") and keyed in script:
        rep.err(where, f"script.{keyed} restates the keyed glyph — omit it")
    named = [k for k in ("simplified", "traditional") if k in script]
    if same:
        if named:
            rep.err(where, "script.same is exclusive with a named simplified/traditional form")
        if keyed == "shinjitai":
            rep.err(where, "script.same needs a Han-keyed glyph, not shinjitai")
    elif not named:
        rep.err(where, "script needs `same: true` or a named simplified/traditional form")
    for k in named:
        _check_script_form(rep, where, k, script[k])


def check_senses(rep, where, s):
    """Validate the optional `senses` (docs/sense-model.md): the glyph's NON-PRIMARY
    senses, authored PER LANGUAGE — `{cn: [...], jp: [...]}`. Sense 0 of each language
    IS its `readings.<lang>` block and is not repeated here. CN and JP are independent:
    a meaning one language lacks (信 "letter" is CN-only) simply isn't listed there, and
    the two align only by sharing a `denotes` referent.

    Two invariants:
      · SHAPE — each sense is {gloss, denotes, reading?}: non-empty gloss + denotes; a
        declared `reading` is a non-empty string or a non-empty list of non-empty
        strings (a list = polyphony within the one sense).
      · COUPLING (gated inheritance, within ONE language) — a sense may omit its
        reading only when the glyph is monophonic in that language. If the language
        carries >1 distinct reading across its sense 0 + explicit sense readings, every
        sense in that language MUST declare its own: omitting it would silently
        inherit sense 0's sound onto a sense that sounds different — the exact 多音字
        slip the sense model exists to catch."""
    senses = s.get("senses")
    if senses is None:
        return
    if isinstance(senses, list):
        rep.err(where, "senses is per-language now — {\"cn\": [...], \"jp\": [...]} "
                       "(docs/sense-model.md), not one shared list")
        return
    if not isinstance(senses, dict) or not senses or set(senses) - {"cn", "jp"}:
        rep.err(where, "senses must be a non-empty object keyed by cn / jp")
        return

    base = s.get("readings") or {}
    for lang, lst in senses.items():
        if not isinstance(lst, list) or not lst:
            rep.err(where, f"senses.{lang} must be a non-empty list")
            continue
        distinct = {x for x in _as_list((base.get(lang) or {}).get("reading")) if _str(x)}
        omitted = False
        for j, sense in enumerate(lst):
            sw = f"{where} senses.{lang}[{j}]"
            if not isinstance(sense, dict):
                rep.err(sw, "sense must be an object")
                continue
            if not _str(sense.get("gloss")):
                rep.err(sw, "gloss missing or empty")
            if not _str(sense.get("denotes")):
                rep.err(sw, "denotes missing or empty")
            if "reading" not in sense:
                omitted = True
                continue
            vals = _as_list(sense["reading"])
            if not vals or not all(_str(x) for x in vals):
                rep.err(sw, "reading must be a non-empty string or list of strings")
                continue
            distinct.update(vals)
        if omitted and len(distinct) > 1:
            rep.err(where, f"a {lang} sense omits its reading but the glyph is polyphonic "
                           f"in {lang} ({len(distinct)} readings: "
                           f"{' '.join(sorted(distinct))}) — every {lang} sense must "
                           f"declare its own reading")


def check_denotes(rep, where, s):
    """Validate the optional `denotes` override (docs/sense-model.md): `{"jp": slug}`
    points JP's sense 0 at its own referent when the JP word means something else
    (這 crawl, not 这 this). JP only — the CN primary IS its gloss (every referent
    lookup keys on that), so a CN override would fork the identity; re-gloss instead.
    The slug must already be canonical (referent_slug of itself)."""
    d = s.get("denotes")
    if d is None:
        return
    if not isinstance(d, dict) or set(d) != {"jp"}:
        rep.err(where, 'denotes must be {"jp": "<referent-slug>"} — only JP\'s sense 0 '
                       "can be split off; the CN primary is its gloss")
        return
    if not _str(d["jp"]) or d["jp"] != referent_slug(d["jp"]):
        rep.err(where, f"denotes.jp {d['jp']!r} is not a canonical referent slug")


def check_symbol(rep, g, s):
    where = f"symbols/{g}.json"

    if s.get("glyph") != g:
        rep.err(where, f"glyph field {s.get('glyph')!r} != filename {g!r}")
    want_cp = f"U+{ord(g):04X}"
    if s.get("cp") != want_cp:
        rep.err(where, f"cp {s.get('cp')!r} != codepoint {want_cp}")
    if s.get("class") not in CLASSES:
        rep.err(where, f"class {s.get('class')!r} not in {sorted(CLASSES)}")

    form = s.get("form")
    if not isinstance(form, dict):
        rep.err(where, "form missing or not an object")
    else:
        if not isinstance(form.get("animated"), bool):
            rep.err(where, "form.animated must be a bool")
        elif form["animated"] and not (ROOT / "shared" / "hanzi-data" / f"{g}.json").exists():
            # animated promises a local stroke-data file — cards3/focus fetch it to
            # animate the tile, so animated=True with no file is a 404 (a silent,
            # blank animation). The file may be native (fetch.py <glyph>) or lifted
            # from a parent (fetch.py --lift) — either way it must exist here.
            rep.err(where, "form.animated is true but shared/hanzi-data/<glyph>.json is missing")
        if not isinstance(form.get("image"), str):
            rep.err(where, "form.image must be a string")

    readings = s.get("readings")
    if not isinstance(readings, dict):
        rep.err(where, "readings missing or not an object")
    else:
        for lang in ("cn", "jp"):
            view = readings.get(lang)
            if not isinstance(view, dict):
                rep.err(where, f"readings.{lang} missing or not an object")
            else:
                check_reading_view(rep, where, view)
        # The glyph's referent is minted from its gloss (cn, else jp), so a gloss whose
        # first `;` segment is entirely parenthetical slugs to "" and yields the id
        # `r:` — a referent nothing can deliberately rejoin. 个 sat like that behind a
        # green gate: "(generic measure word); individual" → r:. Lead with a real word.
        cn = readings.get("cn") if isinstance(readings.get("cn"), dict) else {}
        jp = readings.get("jp") if isinstance(readings.get("jp"), dict) else {}
        gloss = cn.get("gloss") or jp.get("gloss") or ""
        if _str(gloss) and not referent_slug(gloss):
            rep.err(where, f"gloss {gloss!r} slugs to an empty referent — its first "
                           "';' segment is all parenthetical; lead with a plain word")

    if "programs" in s:
        rep.err(where, "programs belong in the addons/ overlays, not the symbol "
                       "file (program separation) — move the entries there")

    kx = s.get("kangxi")
    if kx is not None and not (isinstance(kx, int) and 1 <= kx <= KANGXI_MAX):
        rep.err(where, f"kangxi {kx!r} not an int in 1..{KANGXI_MAX}")

    variants = s.get("variants")
    if variants is not None and (not isinstance(variants, list)
                                 or not all(_str(v) for v in variants)):
        rep.err(where, "variants must be a list of non-empty glyph strings")

    # composes: the glyph-level source of truth for composition edges (build-graph
    # reads it directly — no decomposition.json anymore). A part with no symbol of
    # its own is fine (it becomes a frontier node); a malformed list or a self-loop
    # is not. This is the seam the old decomposition-freshness gate protected, now
    # enforced at the source instead of on a regenerated side-file.
    composes = s.get("composes")
    if composes is not None:
        if not isinstance(composes, list) or not all(_str(c) and len(c) == 1 for c in composes):
            rep.err(where, "composes must be a list of single-glyph strings")
        elif g in composes:
            rep.err(where, "composes lists the glyph itself (a self-loop)")

    # simplified↔traditional block (docs/traditional-script.md). Shape is validated
    # WHEN PRESENT; there is deliberately no repo-wide "unclassified" gate yet, so a
    # symbol without `script` is silent (backfill is incremental).
    if s.get("script") is not None:
        check_script(rep, where, s["script"])

    # non-primary senses (docs/sense-model.md) — shape + the polyphony coupling rule
    check_senses(rep, where, s)
    check_denotes(rep, where, s)

    # audio: a reading the phonetics normaliser cannot key gets no voice clip.
    cn = (readings or {}).get("cn") or {}
    jp = (readings or {}).get("jp") or {}
    if _str(cn.get("reading")) and cn_key(cn["reading"]) is None:
        rep.warn(where, f"cn reading {cn['reading']!r} yields no audio key")
    if _str(jp.get("reading")) and kana_key(jp["reading"]) is None:
        rep.warn(where, f"jp reading {jp['reading']!r} yields no audio key")


def _strings(o, path=""):
    """(path, text) for every string under o — skipping the merged-in course tags."""
    if isinstance(o, dict):
        for k, v in o.items():
            if k not in ("programs", "program"):
                yield from _strings(v, f"{path}.{k}" if path else k)
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from _strings(v, f"{path}[{i}]")
    elif isinstance(o, str):
        yield path, o


def check_mentions(rep, addon, syms, words):
    """The public core never names a course: an add-on's MENTIONS pattern (its names,
    e.g. "WaniKani|WK") must match no authored symbol or word text. The course's own
    names for a glyph belong in its overlay, shown only on its private page."""
    pat = re.compile(addon.MENTIONS)
    items = [(f"symbol {g}", s) for g, s in syms.items()]
    items += [(f"word {word_tag(w)}", w) for w in words]
    for where, obj in items:
        for path, text in _strings(obj):
            if pat.search(text):
                rep.err(where, f"{path} names the {addon.PROGRAM} course: {text!r}")


def check_program_overlays(rep, syms, words):
    """WK/PD tags come from the add-ons (addons/<name>/, data/addons.py): every overlay
    entry must be a known tier with a name, and a hand overlay's entries must key an
    existing glyph or word. (A derived overlay — WK's — covers all of the course; the
    loaders keep only the glyphs/words we have.) Each add-on's own check runs too."""
    known_words = {word_tag(w) for w in words if _str(w.get("surface"))}
    for addon in discover():
        if hasattr(addon, "check"):
            addon.check(rep, syms, words)
        if hasattr(addon, "MENTIONS"):
            check_mentions(rep, addon, syms, words)
    for source, ov in load_program_overlays():
        name = f"addons/{source}"
        hand = not ov.get("derived")
        for g, entries in ov.get("glyphs", {}).items():
            where = f"{name} glyph {g}"
            if hand and g not in syms:
                rep.err(where, "no such symbol (dangling overlay entry)")
            for p in entries:
                key = (source, p.get("role"))
                if key not in TIER_BY_KEY:
                    rep.err(where, f"program {key} not a known (source, role) tier")
                    continue
                if not _str(p.get("name")):
                    rep.err(where, f"program {key} has no name")
                want_lang = TIER_BY_KEY[key]["lang"]
                if p.get("lang") != want_lang:
                    rep.err(where, f"program {key} lang {p.get('lang')!r} != tier lang {want_lang!r}")
                if "kind" in p and p["kind"] not in KINDS:
                    rep.err(where, f"program {key} kind {p['kind']!r} not in {sorted(KINDS)}")
        for k in ov.get("words", {}):
            if hand and k not in known_words:
                rep.err(f"{name} word {k}", "no such word (dangling overlay entry)")


def check_words(rep, syms):
    path = DATA / "words.json"
    if not path.exists():
        return
    words = json.loads(path.read_text(encoding="utf-8")).get("words", [])
    # A part that folds onto a card (鱼 → 魚 via its script.simplified, 覀 → 西 via
    # variants) composes AS that card in the graph, so it is not a frontier.
    from triage import load_variant_map
    folds_to, _ = load_variant_map()(syms)
    seen = {}
    for i, w in enumerate(words):
        surface = w.get("surface", f"#{i}")
        where = f"words.json[{i}] {surface}"
        for k in ("surface", "audience", "denotes", "reading", "gloss"):
            if not _str(w.get(k)):
                rep.err(where, f"{k} missing or empty")
        if "program" in w:
            rep.err(where, "program belongs in the addons/ overlays (keyed "
                           "surface@audience), not words.json — move it there")
        if w.get("audience") not in AUDIENCES:
            rep.err(where, f"audience {w.get('audience')!r} not in {sorted(AUDIENCES)}")
        parts = w.get("parts")
        # May be empty: a pure-kana word (おはよう, ホテル) has no glyph parts, it
        # only denotes a referent. Entries, when present, must be non-empty glyphs.
        if not isinstance(parts, list) or not all(_str(p) for p in parts):
            rep.err(where, "parts must be a list of glyph strings")
            parts = []

        key = (w.get("surface"), w.get("audience"))
        if key in seen:
            rep.err(where, f"duplicate (surface, audience) — also words.json[{seen[key]}]")
        else:
            seen[key] = i

        for p in parts:
            if p not in syms and p not in folds_to:
                rep.warn(where, f"part {p!r} has no symbol (becomes a frontier node)")
        # A word that IS the bare glyph (surface == its one part: 中, 手) should
        # rejoin that glyph's referent. Derived lexemes (上げる, 〜円) legitimately
        # denote something new, so they are not held to this.
        if len(parts) == 1 and w.get("surface") == parts[0] and parts[0] in syms:
            head = syms[parts[0]]
            gloss = (head["readings"]["cn"].get("gloss")
                     or head["readings"]["jp"].get("gloss", ""))
            # A polysemous head denotes ANY of its senses (docs/sense-model.md): the
            # bare-glyph word may rejoin the primary gloss OR a non-primary sense's
            # referent (生 → r:life or r:raw), so hold it to the union, not just sense 0 —
            # the senses of the word's OWN language (a JP word can't mean a CN-only sense).
            want = {referent_slug(gloss)}
            if w.get("audience") == "jp" and isinstance(head.get("denotes"), dict):
                want.add(head["denotes"].get("jp"))
            senses = head.get("senses")
            senses = senses if isinstance(senses, dict) else {}
            want |= {sense["denotes"] for sense in senses.get(w.get("audience"), [])
                     if isinstance(sense, dict) and _str(sense.get("denotes"))}
            if _str(w.get("denotes")) and w["denotes"] not in want:
                rep.warn(where, f"denotes {w['denotes']!r} != head {parts[0]} "
                                f"referent(s) {' '.join(sorted(want))}")


def check_grounding(syms):
    """Referent sense-data coverage — the 'answer = sense-data, not a gloss' KPI.

    NOT a gate: a low number is a worklist (image sourcing), never an error, so it
    returns a stat rather than pushing 393 warnings. Counts the distinct referents
    the graph will denote — one per glyph (its gloss, matching build-graph) plus each
    word's `denotes` — and how many carry >=1 image in the curated data/referents.json
    overlay. The pages render the grounded ones (the 所指 panel); this is the COMPLEMENT
    — the aggregate and the gap the pages can't show you."""
    universe = set()
    for s in syms.values():
        v = s["readings"]
        r = referent_slug(v["cn"].get("gloss") or v["jp"].get("gloss", ""))
        if r:
            universe.add(r)
    wpath = DATA / "words.json"
    if wpath.exists():
        for w in json.loads(wpath.read_text(encoding="utf-8")).get("words", []):
            if _str(w.get("denotes")):
                universe.add(w["denotes"])

    refs = {}
    rpath = DATA / "referents.json"
    if rpath.exists():
        refs = json.loads(rpath.read_text(encoding="utf-8"))
    grounded = sum(1 for r in universe if refs.get(r, {}).get("images"))
    return grounded, len(universe)


def check_kangxi(rep, syms):
    """The 214-radical spine (data/kangxi.json). build-pages projects it into the
    /kangxi/ deck; the /author/ imagery worklist reads it live to shade coverage.

    Three authored fields are gated here (the third, `images`, only names pictures
    the row's referent has).

    `representations` — a typed modality declaration (image·sound·motion·scene·
    sentence·diagram) the tool trusts to route non-image referents away from the
    photo form. A missing, empty, or off-vocab list would mis-shade the worklist (a
    radical silently un-clickable, or a photo solicited for something that can't have
    one), so it fails HERE rather than at the tool.

    `referent` — the spine's half of the glyph→referent key, and the reason this
    check exists at all. `meaning` is display prose and must stay free to read well
    ("open enclosure", "page; head"); `referent` is identity. Two rules hold it to
    that job:

      * UNIQUE across the 214. A shared referent asserts that two radicals denote the
        same thing. That was silently true for 冖/襾 and 行/辵 (both glossed 'cover'
        and 'walk'), which would have pooled their contributed photos into one drawer
        and shown each radical the other's images. The exception is an ORIGINAL sense
        (a `senses.cn` the row points at): 自 was a nose, so it shares 鼻's r:nose,
        and pooling those photos is right. Two radicals' primary glosses still may
        not meet.
      * MINTED by the symbol: referent_slug() of its own gloss, or the `denotes` of
        one of its `senses.cn` — the radical's original sense when it differs from
        modern use (又 right-hand, primary "again"; build-pages'
        attach_kangxi_senses). The symbol is what actually mints the referent
        (build-graph's denotes edges). If the two drift, the worklist solicits photos
        under a key no glyph resolves, and they land nowhere."""
    path = DATA / "kangxi.json"
    if not path.exists():
        return
    by_num = {s["kangxi"]: s for s in syms.values() if s.get("kangxi")}
    refs_path = DATA / "referents.json"
    refs_store = json.loads(refs_path.read_text(encoding="utf-8")) if refs_path.exists() else {}
    seen = {}
    for r in json.loads(path.read_text(encoding="utf-8")).get("radicals", []):
        where = f"kangxi.json #{r.get('num')} {r.get('glyph', '?')}"
        reps = r.get("representations")
        if not isinstance(reps, list) or not reps:
            rep.err(where, "representations must be a non-empty list")
        else:
            bad = [t for t in reps if t not in REPRESENTATIONS]
            if bad:
                rep.err(where, f"representations {bad} not in {sorted(REPRESENTATIONS)}")
            if len(set(reps)) != len(reps):
                rep.err(where, f"representations has duplicate tags: {reps}")

        ref = r.get("referent")
        if not _str(ref) or ref != referent_slug(ref):
            rep.err(where, f"referent {ref!r} must be a non-empty slug "
                           f"(lower-case ASCII, hyphen-separated)")
            continue
        sym = by_num.get(r.get("num"))
        primary = True
        if sym:
            v = sym["readings"]
            want = referent_slug(v["cn"].get("gloss") or v["jp"].get("gloss", ""))
            kx_senses = {s.get("denotes") for s in (sym.get("senses") or {}).get("cn") or []}
            primary = ref == want
            if not primary and ref not in kx_senses:
                rep.err(where, f"referent {ref!r} is neither r:{want} minted by "
                               f"{sym['glyph']}'s gloss nor one of its senses.cn — the "
                               f"symbol is the source of truth")
        shape = r.get("shape")
        if shape is not None and sym:
            # the radical's shape as a component (儿: the legs 人 takes at the bottom)
            refs = {want} | kx_senses
            if not _str(shape) or shape not in refs or shape == ref:
                rep.err(where, f"shape {shape!r} must be another of {sym['glyph']}'s "
                               f"referents ({', '.join(sorted(refs - {ref}))})")
        also = r.get("also")
        if also is not None and sym:
            # one more of the radical's senses shown after the original (八: eight)
            refs = {want} | kx_senses
            if not _str(also) or also not in refs or also in (ref, shape):
                rep.err(where, f"also {also!r} must be another of {sym['glyph']}'s "
                               f"referents ({', '.join(sorted(refs - {ref, shape}))})")
        only = r.get("images")
        if only is not None:
            # the original sense's pictures this card shows (匚: the right-opening clip,
            # not the box photos that open at the top); a typo would empty the card
            have = {im.get("file") for im in (refs_store.get(ref) or {}).get("images", [])}
            if not isinstance(only, list) or not only or not all(_str(f) for f in only):
                rep.err(where, "images must be a non-empty list of file names")
            else:
                for f in only:
                    if f not in have:
                        rep.err(where, f"images: {f!r} is not one of r:{ref}'s pictures (data/referents.json)")
        if ref in seen and primary and seen[ref][1]:
            rep.err(where, f"referent {ref!r} is already #{seen[ref][0]}'s — a shared "
                           f"referent says the two radicals denote the same thing")
        if ref not in seen or primary:
            seen[ref] = (r.get("num"), primary)


def check_sourcing_status(rep):
    """data/sourcing-status.json — the editor's done / later marks on the /author/
    imagery worklist (written by sourcing-status.py). A slug naming no referent would
    silently dim nothing, and an off-vocab status would leave the tile open, so both
    fail here rather than at the tool."""
    path = DATA / "sourcing-status.json"
    if not path.exists():
        return
    marks = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(marks, dict):
        rep.err("sourcing-status.json", "must be an object {slug: {status, note?}}")
        return
    known = {r["referent"] for r in json.loads(
        (DATA / "kangxi.json").read_text(encoding="utf-8")).get("radicals", [])}
    rpath = DATA / "referents.json"
    if rpath.exists():
        known |= set(json.loads(rpath.read_text(encoding="utf-8")))
    for slug, m in marks.items():
        where = f"sourcing-status.json {slug}"
        if slug not in known:
            rep.err(where, "names no referent (not in kangxi.json or referents.json)")
        if not isinstance(m, dict) or m.get("status") not in SOURCING_STATUSES:
            rep.err(where, f"status must be one of {list(SOURCING_STATUSES)}")
        elif "note" in m and not isinstance(m["note"], str):
            rep.err(where, "note must be a string")


CLAIM_GRADES = ("official", "secondary")
REFERENT_CATEGORIES = ("org", "place", "hotline", "law", "rule", "event", "person")


def check_claims(rep):
    """data/claims.json (docs/claims.md): each claim is a short true sentence about
    referents, with the source it was checked against. A claim with no source, or
    about a referent that doesn't exist, is an authoring error: the point of a claim
    is that it can be checked."""
    rpath, cpath = DATA / "referents.json", DATA / "claims.json"
    refs = json.loads(rpath.read_text(encoding="utf-8")) if rpath.exists() else {}
    for slug, r in refs.items():
        if isinstance(r, dict) and "category" in r and r["category"] not in REFERENT_CATEGORIES:
            rep.err(f"referents.json {slug}", f"category must be one of {list(REFERENT_CATEGORIES)}")
    if not cpath.exists():
        return
    seen = set()
    for i, c in enumerate(json.loads(cpath.read_text(encoding="utf-8")).get("claims", [])):
        cid = c.get("id")
        where = f"claims.json {cid or f'#{i}'}"
        if not _str(cid):
            rep.err(where, "needs an id")
        elif cid in seen:
            rep.err(where, "duplicate id")
        seen.add(cid)
        about = c.get("about")
        if not isinstance(about, list) or not about:
            rep.err(where, "`about` must be a non-empty list of referent slugs")
        else:
            for slug in about:
                if slug not in refs:
                    rep.err(where, f"about names no referent: {slug}")
        if not _str(c.get("cn")):
            rep.err(where, "needs a cn sentence")
        if "say" in c and not _str(c["say"]):
            rep.err(where, "`say` (what the voice reads) must be a non-empty string")
        src = c.get("source") or {}
        if not str(src.get("url", "")).startswith("https://"):
            rep.err(where, "source.url must be an https URL")
        if not _str(src.get("quote")):
            rep.err(where, "source.quote must give the wording checked against")
        if src.get("grade") not in CLAIM_GRADES:
            rep.err(where, f"source.grade must be one of {list(CLAIM_GRADES)}")


def check_kinds(rep):
    """data/referents.json `isa` (docs/category-referents.md): a kind names the
    referent(s) it is a kind of. Each parent must exist, never the kind itself, and
    the chain must not loop. A kind's words come from words.json `denotes`; a
    plain-text `word` {cn|jp: {text, reading?}} stands in until one is ingested.
    A category's `kindsNote` is {cn, jp, en}."""
    rpath = DATA / "referents.json"
    refs = json.loads(rpath.read_text(encoding="utf-8")) if rpath.exists() else {}
    for slug, r in refs.items():
        where = f"referents.json {slug}"
        isa = r.get("isa")
        if isa is not None:
            if not isinstance(isa, list) or not isa or not all(_str(p) for p in isa):
                rep.err(where, "isa must be a non-empty list of referent slugs")
                continue
            for p in isa:
                if p == slug:
                    rep.err(where, "isa names itself")
                elif p not in refs:
                    rep.err(where, f"isa {p!r} is not in referents.json")
        for lang, w in (r.get("word") or {}).items():
            if lang not in ("cn", "jp") or not isinstance(w, dict) or not _str(w.get("text")):
                rep.err(where, f"word.{lang} must be {{text, reading?}} under cn or jp")
        note = r.get("kindsNote")
        if note is not None and not (isinstance(note, dict) and all(_str(note.get(k)) for k in ("cn", "jp", "en"))):
            rep.err(where, "kindsNote needs cn, jp and en")
    # Every kind and category shows a word per language on /kinds/: a word in
    # words.json that denotes it, else its plain-text `word` (until that word is ingested).
    wpath = DATA / "words.json"
    denoted = {(w.get("denotes"), w.get("audience"))
               for w in (json.loads(wpath.read_text(encoding="utf-8")).get("words", []) if wpath.exists() else [])}
    shown = {p for r in refs.values() for p in r.get("isa") or []} | {s for s, r in refs.items() if r.get("isa")}
    for slug in sorted(shown & set(refs)):
        for lang in ("cn", "jp"):
            if (slug, lang) not in denoted and lang not in (refs[slug].get("word") or {}):
                rep.warn(f"referents.json {slug}", f"kind has no {lang} word (no word denotes it, no plain-text `word`)")
    for slug in refs:   # no loops up the isa chain
        seen, todo = set(), [slug]
        while todo:
            cur = todo.pop()
            for p in refs.get(cur, {}).get("isa") or []:
                if p == slug:
                    rep.err(f"referents.json {slug}", "isa loops back to itself")
                    todo = []
                    break
                if p not in seen:
                    seen.add(p)
                    todo.append(p)


def check_kanjidic(rep, syms):
    """data/kanjidic.json (fetch-kanjidic.py) must cover every character: a char
    with no entry was added since the last fetch, so /jp/ shows it without 音/訓.
    A warning — re-run the fetch, not an authoring error. Stale keys (a glyph gone)
    are errors: the extract is generated and should never name a missing symbol."""
    path = DATA / "kanjidic.json"
    if not path.exists():
        rep.warn("kanjidic.json", "missing — run python3 data/fetch-kanjidic.py")
        return
    have = json.loads(path.read_text(encoding="utf-8"))["glyphs"]
    if gone := sorted(set(have) - set(syms)):
        rep.err("kanjidic.json", f"names no symbol: {' '.join(gone)} — re-run fetch-kanjidic.py")
    if new := [g for g, s in syms.items() if s["class"] == "char" and g not in have]:
        rep.warn("kanjidic.json", f"no entry for {' '.join(new)} — run python3 data/fetch-kanjidic.py")


def check_cross(rep, syms):
    """Invariants across the whole set, not any single file."""
    by_kangxi = {}
    for g, s in syms.items():
        kx = s.get("kangxi")
        if isinstance(kx, int):
            by_kangxi.setdefault(kx, []).append(g)
    for kx, gs in sorted(by_kangxi.items()):
        if len(gs) > 1:
            # Warn, not fail: a Kangxi number can front a canonical + its variant
            # form (80 = 毋/母). The /kangxi/ page joins by number, so worth seeing —
            # but it may be intentional and modelled via `variants` instead.
            rep.warn("cross", f"kangxi #{kx} claimed by multiple glyphs: {' '.join(gs)}")

    # A variant twin folds onto its canonical as the SAME node, so it usually means
    # the same thing (厶/ム both 'private'). A divergent referent is a smell worth
    # seeing: either a deliberate shape-only fold (twin glossed by its own sense, e.g.
    # 襾 'cover' under 西 'west') or a look-alike that is really a CONFUSABLE, not a
    # variant (the カ/力 mistake). Flagged, not failed — the call is editorial.
    def ref_of(g):
        v = syms[g]["readings"]
        return referent_slug(v["cn"].get("gloss") or v["jp"].get("gloss", ""))

    for g, s in syms.items():
        for tw in s.get("variants") or []:
            if tw in syms and ref_of(tw) != ref_of(g):
                rep.warn(f"symbols/{g}.json",
                         f"variant {tw} denotes r:{ref_of(tw)} but canonical {g} is "
                         f"r:{ref_of(g)} — shape-only fold, or should it be a confusable?")

    check_implicit_shares(rep, syms, ref_of)

    # A spine entry with no symbol file is a dangling reference. The reverse (a file
    # not in the spine) is NOT flagged — load_symbols appends those sorted by design,
    # which is exactly how the promoted-but-unsequenced Kangxi radicals ride along.
    spine = set(json.loads((SYM / "_spine.json").read_text(encoding="utf-8"))["order"])
    for g in spine - set(syms):
        rep.warn("_spine.json", f"{g} listed but has no symbol file")


def check_implicit_shares(rep, syms, ref_of):
    """Two glyphs whose English glosses slug alike share one referent without anyone
    having said so: 辛 'bitter' lands on 苦's r:bitter, 蒸 'to steam' once joined 气's
    vapour. The slug is only a handle; whether two words name the same thing is a
    claim about the thing, so each such share must be confirmed in
    data/shared-referents.json (or the gloss changed). Only the PRIMARY referent is
    implicit — senses[].denotes and denotes.jp are typed on purpose. Variant twins and
    script forms fold onto one node anyway, so they never count as a share. Warn, not
    fail: the call is editorial."""
    path = DATA / "shared-referents.json"
    confirmed = {k: set(v) for k, v in json.loads(path.read_text(encoding="utf-8")).items()
                 if not k.startswith("_")} if path.exists() else {}

    # fold twins (variants, script forms) into one group each: union-find
    root = {}
    def find(g):
        while root.get(g, g) != g:
            g = root[g]
        return g
    def join(a, b):
        root[find(a)] = find(b)
    for g, s in syms.items():
        for t in s.get("variants") or []:
            join(t, g)
        for k in ("simplified", "traditional"):
            for e in (s.get("script") or {}).get(k) or []:
                if isinstance(e, dict) and _str(e.get("glyph")):
                    join(e["glyph"], g)

    by_ref = {}
    for g in syms:
        by_ref.setdefault(ref_of(g), []).append(g)
    for ref, gs in sorted(by_ref.items()):
        ok = confirmed.get(ref, set())
        groups = {}
        for g in gs:
            groups.setdefault(find(g), []).append(g)
        # a fold group counts as confirmed if any of its members is listed
        reps = list(groups.values())
        if len(reps) < 2:
            continue
        open_ = [m for m in reps if not ok & set(m)]
        if open_:
            rep.warn("shared-referents.json",
                     f"r:{ref} is shared by {' '.join(m[0] for m in reps)} only because their "
                     f"glosses slug alike; unconfirmed: {' '.join(m[0] for m in open_)} "
                     f"(confirm here, or re-gloss / split)")
    for ref, gs in confirmed.items():
        stale = sorted(g for g in gs if g not in syms or ref_of(g) != ref)
        if stale:
            rep.warn("shared-referents.json", f"r:{ref} lists {' '.join(stale)}, which "
                     f"no longer denote it")


def check_stroke_counts(rep, syms):
    """A glyph's parts should account for all of its strokes.

    Sums the stroke counts (shared/hanzi-data) of the authored `composes` and warns
    when they come up SHORT of the glyph's own — the truncated-decomposition smell
    (MMAH marks a part it can't name ？ and fetch-decomp drops it, so 馬 landed as
    just 灬). Over is not flagged: parts may legitimately share a stroke (果 ← 田 木,
    里 ← 田 土). A glyph with any part lacking stroke data is unmeasurable and skipped.
    Warn, not fail: the fix is editorial (naming the missing strokes)."""
    def count(g):
        f = ROOT / "shared" / "hanzi-data" / f"{g}.json"
        return len(json.loads(f.read_text(encoding="utf-8"))["strokes"]) if f.exists() else None

    for g, s in syms.items():
        parts = s.get("composes")
        if not isinstance(parts, list) or not parts:
            continue
        own, got = count(g), [count(p) for p in parts]
        if own is None or None in got:
            continue
        if sum(got) < own:
            rep.warn(f"symbols/{g}.json", f"composes {' '.join(parts)} accounts for "
                     f"{sum(got)} of {own} strokes — a part is missing")


def check_clip_families(rep):
    """data/clip-families/*.py add clip keys; none may redraw a key that clips.py or an
    earlier family owns (clips.py records each as a clash). The generated SVGs share one
    folder across worktrees, so a redraw is silently overwritten by another build."""
    try:
        import clips
    except Exception as e:  # a missing font or library: say so, don't block the gate
        rep.warn("clip-families", f"not checked: data/clips.py failed to import ({e})")
        return
    for family, key, owner in clips.CLASHES:
        rep.err(f"clip-families/{family}", f"redraws clip {key!r}, which {owner} owns: give it its own key")


def check_constructions(rep):
    """data/constructions.json (docs/content-graph-schema.md, Constructions): each is a
    frame with at least one 〈slot〉 and some fixed text, and every part it names is a
    piece of that fixed text. Returns {id: construction} for the sentence check."""
    out = {}
    for c in sentences_io.load_constructions().values() if sentences_io.CX_PATH.exists() else []:
        where = f"constructions.json {c.get('id')!r}"
        if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", c.get("id") or "") or c["id"] in out:
            rep.err(where, "id missing, duplicated or not kebab-case")
            continue
        out[c["id"]] = c
        if c.get("lang") not in ("cn", "jp"):
            rep.err(where, f"lang {c.get('lang')!r} not cn / jp")
        frame = c.get("frame") or ""
        lits = sentences_io.frame_literals(frame)
        if not sentences_io.frame_slots(frame) or not lits:
            rep.err(where, "frame needs at least one 〈slot〉 and some fixed text")
        if not c.get("parts"):
            rep.err(where, "parts missing (the fixed words or glyphs the frame is built on)")
        for p in c.get("parts", []):
            if not any(p in lit for lit in lits):
                rep.err(where, f"part {p!r} is not in the frame's fixed text {lits}")
    return out


def check_sentences(rep):
    """data/sentences.json (docs: data/sentences_io.py) and the photos that point at it.
    The cut must spell the text back exactly, and every id a photo names must exist in
    that language. Links to words the graph lacks are the ingest queue, not errors:
    `uv run data/sentences.py --report` lists them."""
    spath, rpath = DATA / "sentences.json", DATA / "referents.json"
    if not spath.exists():
        return
    recs, seen = json.loads(spath.read_text(encoding="utf-8")).get("sentences", []), {}
    for r in recs:
        where = f"sentences.json {r.get('id')!r}"
        if not _str(r.get("id")) or r["id"] in seen:
            rep.err(where, "id missing or duplicated")
            continue
        seen[r["id"]] = r
        if r.get("lang") not in ("cn", "jp"):
            rep.err(where, f"lang {r.get('lang')!r} not cn / jp")
        if not _str(r.get("text")):
            rep.err(where, "text missing or empty")
        seg = r.get("seg")
        if seg is not None:
            if "".join(t.get("t", "") for t in seg) != r.get("text"):
                rep.err(where, "seg tokens don't spell the text back")
            if any("w" in t and "g" in t for t in seg):
                rep.err(where, "a token links both a word (w) and a glyph (g)")
    cxs = check_constructions(rep)
    for r in recs:
        for x in r.get("cx", []):
            c = cxs.get(x)
            if not c or c.get("lang") != r.get("lang"):
                rep.err(f"sentences.json {r.get('id')!r}", f"cx {x!r} is not a {r.get('lang')} construction")
            elif not sentences_io.fits(c["frame"], r.get("text", "")):
                rep.err(f"sentences.json {r.get('id')!r}",
                        f"cx {x!r}: the text lacks the frame's fixed parts {sentences_io.frame_literals(c['frame'])} in order")
    if not rpath.exists():
        return
    for slug, e in json.loads(rpath.read_text(encoding="utf-8")).items():
        for im in e.get("images", []):
            for lang, sid in (im.get("sentence") or {}).items():
                if sid not in seen or seen[sid].get("lang") != lang:
                    rep.err(f"referents.json {im.get('file')}", f"sentence.{lang} {sid!r} is not a {lang} record in sentences.json")
            if im.get("sentence") and im.get("caption"):
                rep.err(f"referents.json {im.get('file')}", "has both an inline caption and sentence ids (keep one)")


def main():
    syms, bad = {}, []
    for f in sorted(SYM.glob("*.json")):
        if f.name.startswith("_"):
            continue
        try:
            syms[f.stem] = json.loads(f.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            bad.append((f.name, str(e)))
    if bad:
        for name, msg in bad:
            print(f"❌ symbols/{name}: invalid JSON — {msg}")
        return 2

    rep = Report()
    for g, s in syms.items():
        check_symbol(rep, g, s)
    check_words(rep, syms)
    wpath = DATA / "words.json"
    words = json.loads(wpath.read_text(encoding="utf-8")).get("words", []) if wpath.exists() else []
    check_program_overlays(rep, syms, words)
    check_cross(rep, syms)
    check_stroke_counts(rep, syms)
    check_kangxi(rep, syms)
    check_sourcing_status(rep)
    check_claims(rep)
    check_kinds(rep)
    check_sentences(rep)
    check_clip_families(rep)
    check_kanjidic(rep, syms)

    for where, msg in rep.warns:
        print(f"⚠  {where}: {msg}")
    for where, msg in rep.errors:
        print(f"❌ {where}: {msg}")

    n_sym, n_err, n_warn = len(syms), len(rep.errors), len(rep.warns)
    print(f"\nchecked {n_sym} symbols · {n_err} error(s) · {n_warn} warning(s)")

    grounded, total = check_grounding(syms)
    pct = 100 * grounded // (total or 1)
    print(f"grounded referents: {grounded}/{total} ({pct}%) carry sense-data · "
          f"{total - grounded} still prose-only")
    return 1 if rep.errors else 0


if __name__ == "__main__":
    sys.exit(main())

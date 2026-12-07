#!/usr/bin/env python3
"""Build the data-layer content graph from the symbol source of truth.

Ingests `data/symbols/*.json` (via symbols_io.load_symbols) plus the curated
side-inputs (composition-roles.json, words.json) and emits
the canonical graph:
    data/nodes.json      glyph nodes + referent stubs + frontier stubs
    data/bindings.json   one CN + one JP binding per glyph (WK metadata → JP binding)
    data/edges.json      composes (part→whole) + denotes (glyph→referent stub)

Then ROUND-TRIPS: regenerates each source card projection from the graph and
checks structural equality — proving the cards are just a projection of the graph.

Run: python3 data/build-graph.py
Schema: docs/content-graph-schema.md
"""
import sys
import unicodedata
from itertools import combinations

from paths import DATA, ROOT, read_json, write_json
from phonetics import cn_key, sentence_key, word_key
from phonetics_jp import kana_key, yomi_key
import sentences_io
from symbols_io import (
    load_symbols,
    load_words,
    to_card,
    card_audio_keys,
    referent_label,
    referent_slug,
    resolve_senses,
    _as_list,
)
TIER = {"stroke": "stroke", "comp": "component", "char": "char"}
TAG = {v: k for k, v in TIER.items()}
ROLE_VALUES = {"semantic", "semantic:orig", "phonetic", "form"}  # functional role of a part in a whole
# (semantic:orig = meaning fitted only the original sense; docs/content-graph-schema.md)
HANZI_DATA = ROOT / "shared/hanzi-data"               # self-hosted stroke data, one <glyph>.json each
AUDIO_LANGS = {"cn", "jp"}                        # languages the sentence bank can voice
# Authored enrichment edges all share ONE graph kind, `association` (soft, symmetric,
# non-gating — docs/authored-edges.md), discriminated by `type` (the relation) and
# `basis` (the reason — a render hint; traversal/gating are identical across bases).
# The two axes are orthogonal: a pair can be confusable (form/sound/sense MIX-UP, a
# warning), cognate (shared ORIGIN, enrichment), both (西/襾), or neither. Each type
# owns a cluster-id prefix + its own basis vocabulary; a basis from one type is not
# valid on another. Glossary: docs/glossary.md.
ASSOCIATION_KIND = "association"
ASSOCIATION_TYPES = {
    "confusable": {"prefix": "cf", "basis": {"visual", "phonetic", "semantic"}},
    "cognate": {"prefix": "cg", "basis": {"historical", "etymological", "orthographic"}},
}


def load_roles():
    """Hand-curated functional role overlay (char → comp → role). Separate from
    the `composes` structure (WHICH parts) — this is the WHAT-each-part-does layer,
    overlaid onto the composition edges by role_of()."""
    p = DATA / "composition-roles.json"
    if not p.exists():
        return {}
    return {c: m for c, m in read_json(p).items() if not c.startswith("_")}


def load_authored():
    """Hand-authored enrichment layer — relations the substrate cannot derive
    (association edges: confusable / cognate). Absent file → no-op, like words.json.
    Schema: docs/authored-edges.md; glossary: docs/glossary.md."""
    p = DATA / "authored.json"
    if not p.exists():
        return {"edges": [], "nodes": []}
    d = read_json(p)
    return {"edges": d.get("edges", []), "nodes": d.get("nodes", [])}


def load_original_senses():
    """{radical glyph: referent slug} from the Kangxi spine. When the slug isn't the
    radical's primary (又 right-hand, 頁 head), the node marks that sense `original`,
    so a part that once gave a char its meaning (预 ← 頁) can be shown with what it
    meant then, not what it means now ("page")."""
    p = DATA / "kangxi.json"
    if not p.exists():
        return {}
    return {r["glyph"]: r["referent"] for r in read_json(p).get("radicals", [])
            if r.get("glyph") and r.get("referent")}


def load_kanjidic():
    """Our characters' on/kun readings from KANJIDIC2 (data/kanjidic.json, written by
    fetch-kanjidic.py) — {glyph: {"on": […], "kun": […]} | None}. The open-dictionary
    source of a kanji's readings, so no page needs a course for them."""
    p = DATA / "kanjidic.json"
    return read_json(p)["glyphs"] if p.exists() else {}


def jp_form(glyph, name):
    """{"glyph", "animated"} when the JP name is a different single ideograph."""
    if len(name) != 1 or name == glyph or not unicodedata.name(name, "").startswith("CJK"):
        return None
    return {"glyph": name, "animated": (HANZI_DATA / f"{name}.json").exists()}


def source_of(sym):
    """Graph provenance (which authoring bucket) — derived from structural class
    now that page membership lives in the symbols_io projection rules."""
    return "strokes" if sym["class"] == "stroke" else "radicals"


# ── forward: cards → graph ──────────────────────────────────────────────────
def make_binding(glyph, lang, v, card):
    b = {
        "id": f"b:{glyph}@{lang}",
        "glyph_id": f"g:{glyph}",
        "lang": lang,
        "name": v["name"],
        "readings": [v["reading"]] if v.get("reading") else [],
        "gloss": v.get("gloss", ""),
        "extra": v.get("extra", ""),
    }
    if v.get("appearsIn"):
        ai = v["appearsIn"]
        b["appearsIn"] = {"glyph": ai["char"],
                          "reading": ai.get("reading", ""),
                          "gloss": ai.get("gloss", "")}
    if v.get("everyday"):  # radical's everyday-use note: {kind W|C|H|M, form?, text?, merged?}
        b["everyday"] = v["everyday"]
    return b


def variant_map(symbols):
    """Variant folding: a twin form (覀→西, ナ→𠂇), declared as `variants` on its
    canonical symbol, composes AS its canonical — so a whole shows ONE part chip.
    The twin survives as a `variant` edge + a `variants` badge on the canonical
    node, never as a duplicate part. A twin with no symbol of its own (覀) simply
    stops minting a frontier stub once its only edge folds onto the canonical.
    Returns (twin → canonical, canonical → [twins]).

    A card's other SCRIPT forms (docs/traditional-script.md) fold the same way: 军's
    part 车 composes as 車, whose `script.simplified` names it. Script forms share
    the card's referent by definition, so only three guards apply:
      - the form has no symbol of its own (广 stays its own radical, not 広's twin);
      - it isn't sense-conditioned (`when`: 後 is 后 only for "after");
      - exactly one card claims it (氷 naming 冰 on two axes counts once).
    Script folds go in the first map only: the card already shows its script forms,
    so the build adds a badge just where a fold actually happened (see `canon`)."""
    variant_of = {}
    canon_variants = {}
    for sym in symbols.values():
        for v in sym.get("variants") or []:
            variant_of[v] = sym["glyph"]
            canon_variants.setdefault(sym["glyph"], []).append(v)

    claims = {}               # script form → {cards naming it unconditionally}
    for sym in symbols.values():
        script = sym.get("script") or {}
        for axis in ("simplified", "traditional", "shinjitai"):
            for form in script.get(axis) or []:
                if not form.get("when"):
                    claims.setdefault(form["glyph"], set()).add(sym["glyph"])
    for form, owners in sorted(claims.items()):
        if form in symbols or form in variant_of or len(owners) != 1:
            continue
        (owner,) = owners
        variant_of[form] = owner
    return variant_of, canon_variants


def resolve_referent_labels(nodes, cands):
    """Give every referent a label that does not depend on build order.

    The label used to be whichever denoter the build reached first, via setdefault —
    so r:and, shared by 与 / 及 / 和, was labelled "and; with; to give" because 与
    happened to be walked first and lent everyone its give-sense.

    A referent is identity and its label is that identity in prose, so the label is
    each denoter's FIRST sense (referent_label) — the only sense they all share.
    Denoters can still offer different first senses, because a word may denote a
    referent its own gloss doesn't name (一台 "one machine" → r:one). So prefer the
    candidates that DO name the referent — referent_slug(label) == the slug — which
    picks 'one' over 'one machine' and 'jade' over 'ball'. Among those, the longest
    wins so 'to use' beats 'use', ties broken lexicographically. When no denoter names
    it (authored word slugs like r:machine-counter), the same rule runs over all of
    them."""
    for rid, glosses in cands.items():
        labels = {referent_label(g) for g in glosses if g}
        if not labels:
            continue
        exact = {s for s in labels if referent_slug(s) == rid[2:]}
        nodes[rid]["label"] = sorted(exact or labels, key=lambda s: (-len(s), s))[0]


def build():
    nodes, bindings, edges, clusters = {}, [], [], []
    ref_label_cands = {}   # r:<slug> → every denoter's gloss; resolved after the walk
    seen_edge = set()
    symbols = load_symbols()
    real = set(symbols)

    variant_of, canon_variants = variant_map(symbols)

    def canon(gl):
        c = variant_of.get(gl, gl)
        if c != gl and gl not in canon_variants.get(c, []):   # a script fold in use
            canon_variants.setdefault(c, []).append(gl)
        return c

    roles = load_roles()
    role_used = set()

    def role_of(char, comp):
        r = roles.get(char, {}).get(comp)
        if r is not None:
            role_used.add((char, comp))
        return r

    def cedge(from_id, to_id, role=None, drawn=None):
        e = {"from": from_id, "to": to_id, "kind": "composes"}
        if role:
            e["role"] = role
        if drawn:                # the folded form as written in this char (节 ← 艹, edge from 艸)
            e["as"] = drawn
        return e
    kanjidic = load_kanjidic()
    originals = load_original_senses()
    cards_by_source = {"radicals": [], "strokes": []}
    for sym in symbols.values():
        cards_by_source[source_of(sym)].append(to_card(sym))

    for src in ("radicals", "strokes"):
        for c in cards_by_source[src]:
            g = c["glyph"]
            nodes[f"g:{g}"] = {
                "id": f"g:{g}", "kind": "glyph", "glyph": g,
                "tier": TIER[c["tag"]], "source": src,
                "media": {"animated": c.get("animated", False), "image": c.get("image", "")},
                # content-keyed bank keys for the graph detail panel (renderCard →
                # cnSrc/jpSrc). NOT part of the round-tripped card — stamped on the
                # node only. Same definition build-pages uses, so they can't drift.
                **card_audio_keys(c["cn"], c["jp"]),
            }
            if "script" in c:                 # simplified↔traditional (round-tripped)
                nodes[f"g:{g}"]["script"] = c["script"]
            bindings.append(make_binding(g, "cn", c["cn"], c))
            bindings.append(make_binding(g, "jp", c["jp"], c))
            # the kanji's dictionary readings (KANJIDIC2) ride on the JP binding as
            # `yomi` — the reading CLASSES /jp/ shows. Not in `to_card`: no round-trip.
            if yomi := kanjidic.get(g):
                bindings[-1]["yomi"] = yomi
                # each reading's jp-bank clip, parallel to it (None: unspeakable alone)
                bindings[-1]["yomiAudioKeys"] = {cls: [yomi_key(r) for r in rs]
                                                 for cls, rs in yomi.items()}
            # the JP kanji is its own written form when it isn't ours (两 → 両, 个 → 個):
            # /jp/ draws that instead, animated when its stroke data is self-hosted.
            # A kana or multi-character name (なべぶた), or a stroke's (丶 点), is a label.
            if c["tag"] != "stroke" and (form := jp_form(g, c["jp"]["name"])):
                bindings[-1]["form"] = form

            # denotes → bare referent stub, keyed by the ASCII meaning-slug so the
            # concept spine carries no CN/JP bias. The label is resolved later, once
            # every denoter is known (see resolve_referent_labels).
            gloss = c["cn"].get("gloss") or c["jp"].get("gloss", "")
            rid = f"r:{referent_slug(gloss)}"
            nodes.setdefault(rid, {"id": rid, "kind": "referent", "label": ""})
            ref_label_cands.setdefault(rid, []).append(gloss)
            edges.append({"from": f"g:{g}", "to": rid, "kind": "denotes"})

            # A glyph can denote MORE than its primary gloss (docs/sense-model.md). CN and
            # JP senses are authored independently and align only by referent, so every
            # (language, sense) pair — each language's sense 0 first, then its authored
            # senses — is grouped by `denotes` into one dossier block per referent, one
            # `denotes` edge each (生 raw: CN shēng + JP なま = one block). JP's sense 0
            # normally shares the primary referent above; `denotes.jp` splits it off
            # when the JP word means something else (這 crawl ≠ 这 this). The node
            # carries the blocks as `senses` — sense 0 first — only when there is more
            # than one referent; mono-sense glyphs (the vast majority) add nothing.
            # Not in `to_card`, so the round-trip proof is untouched.
            sym = symbols[g]
            jp_primary = (sym.get("denotes") or {}).get("jp") or rid[2:]
            entries = [
                {"lang": "cn", "gloss": gloss, "denotes": rid[2:],
                 "readings": _as_list(c["cn"].get("reading"))},
                {"lang": "jp", "gloss": c["jp"].get("gloss") or gloss, "denotes": jp_primary,
                 "readings": _as_list(c["jp"].get("reading"))},
                *resolve_senses(sym),
            ]
            views = {}
            for sense in entries:
                if not sense["denotes"]:
                    continue
                srid = f"r:{sense['denotes']}"
                if srid not in views:
                    if srid != rid:          # the primary's edge is already out
                        nodes.setdefault(srid, {"id": srid, "kind": "referent", "label": ""})
                        ref_label_cands.setdefault(srid, []).append(sense["gloss"])
                        edges.append({"from": f"g:{g}", "to": srid, "kind": "denotes"})
                    views[srid] = {"gloss": sense["gloss"], "denotes": sense["denotes"]}
                keyf = cn_key if sense["lang"] == "cn" else kana_key
                if sense["readings"] and sense["lang"] not in views[srid]:
                    views[srid][sense["lang"]] = {
                        "readings": sense["readings"],
                        "audioKeys": [k for r in sense["readings"] if (k := keyf(r))],
                    }
            if len(views) > 1:
                # emit cn before jp inside each view, whatever order the langs arrived in.
                # The Kangxi spine's non-primary sense is the radical's original one.
                orig = originals.get(g)
                nodes[f"g:{g}"]["senses"] = [
                    {**{k: v[k] for k in ("gloss", "denotes", "cn", "jp") if k in v},
                     **({"original": True} if v["denotes"] == orig and orig != rid[2:] else {})}
                    for v in views.values()]

            # composes ← example chars (union CN+JP, dedup); seed frontier stubs.
            # The part (this glyph) folds onto its canonical twin, if any.
            gsrc = canon(g)
            for v in (c["cn"], c["jp"]):
                ai = v.get("appearsIn")
                if not ai:
                    continue
                tgt = canon(ai["char"])   # 車 appearsIn 軍 → 军
                if (gsrc, tgt) not in seen_edge:
                    seen_edge.add((gsrc, tgt))
                    edges.append(cedge(f"g:{gsrc}", f"g:{tgt}", role_of(tgt, gsrc)))
                if tgt not in real:
                    nodes.setdefault(f"g:{tgt}", {
                        "id": f"g:{tgt}", "kind": "glyph", "glyph": tgt,
                        "tier": None, "frontier": True})

    # structural composition edges (component → char) from each symbol's authored
    # `composes` — the glyph-level source of truth (男 ← 田 力, 合 ← 𠆢 一 口). A part
    # with no symbol of its own becomes a frontier node. (MMAH is now only an
    # authoring aid for filling `composes`; see data/fetch-decomp.py.)
    for char, sym in symbols.items():
        for comp in sym.get("composes") or []:
            csrc = canon(comp)   # fold twin part onto its canonical (覀 → 西)
            if (csrc, char) not in seen_edge:
                seen_edge.add((csrc, char))
                edges.append(cedge(f"g:{csrc}", f"g:{char}", role_of(char, csrc),
                                   comp if comp != csrc else None))
            if csrc not in real:
                nodes.setdefault(f"g:{csrc}", {
                    "id": f"g:{csrc}", "kind": "glyph", "glyph": csrc,
                    "tier": None, "frontier": True})

    # ── word tier: concrete lexemes instantiating the concept spine ─────────────
    # Words are a SEPARATE graph from the character/concept layer: a word both
    # composes-from its glyph parts (七つ ← 七) and denotes/instantiates a referent
    # (七つ → r:qi "seven"). Unlike glyph nodes — one neutral node with CN+JP
    # bindings — word nodes are audience-tagged and fork per language (七つ is JP;
    # a CN counterpart is a different node), rejoining only at the shared referent.
    # Surface/reading therefore live ON the node, not in a binding.
    if (DATA / "words.json").exists():
        for w in load_words():
            # audience is part of the id (like a binding's b:<glyph>@<lang>) so a
            # JP and CN word sharing a surface — 大人 おとな vs dàrén — are the two
            # distinct nodes the fork intends, not one silently overwriting the other.
            wid = f"w:{w['surface']}@{w['audience']}"
            node = {"id": wid, "kind": "word", "tier": "word",
                    "audience": w["audience"], "glyph": w["surface"],
                    "reading": w.get("reading", ""),
                    "gloss": w.get("gloss", "")}
            if w.get("okurigana"):
                node["okurigana"] = w["okurigana"]
            # A word carries its own audio key so the dossier can play the shared
            # whole-word clip: JP romaji → /audio/jp/<key>.mp3, CN pinyin base →
            # /audio/cn/<key>.mp3 (a single-hanzi CN word reuses its glyph's syllable
            # clip). Both banks are projected from words.json in gen-audio.
            if w["audience"] == "jp" and (k := kana_key(w.get("reading"))):
                node["jpAudioKey"] = k
            elif w["audience"] == "cn" and (k := word_key(w["surface"], w.get("reading"))):
                node["cnAudioKey"] = k
            nodes[wid] = node
            for part in w.get("parts", []):
                psrc = canon(part)   # fold twin part onto its canonical
                if (psrc, wid) not in seen_edge:  # per-word (audience-scoped), not per-surface
                    seen_edge.add((psrc, wid))
                    edges.append(cedge(f"g:{psrc}", wid))
                if psrc not in real:
                    nodes.setdefault(f"g:{psrc}", {
                        "id": f"g:{psrc}", "kind": "glyph", "glyph": psrc,
                        "tier": None, "frontier": True})
            if w.get("denotes"):
                # A single-glyph word rejoins its head glyph's referent (already
                # minted by the glyph card). A compound word (二人) denotes a
                # referent no glyph card owns, so the word mints it here.
                rid = f"r:{w['denotes']}"
                nodes.setdefault(rid, {"id": rid, "kind": "referent", "label": ""})
                ref_label_cands.setdefault(rid, []).append(w.get("gloss", ""))
                edges.append({"from": wid, "to": rid, "kind": "denotes"})

    # Every denoter is known now (glyph primary senses, non-primary senses, words), so
    # the referent labels can be resolved order-independently.
    resolve_referent_labels(nodes, ref_label_cands)

    # variant relation: the canonical node advertises its twin forms (UI collapses
    # them to a badge); a twin that is itself a real symbol (ナ, carrying WK Narwhal)
    # also gets a variant→canonical edge so the two program lenses stay linked.
    for canonical, twins in canon_variants.items():
        node = nodes.get(f"g:{canonical}")
        if node is not None:
            node["variants"] = twins
        for v in twins:
            if v in real:
                edges.append({"from": f"g:{v}", "to": f"g:{canonical}", "kind": "variant"})

    # stroke count, read off the self-hosted stroke data, for the /glyph/ grid's
    # sort. Stamped on the node only (not part of the round-tripped card); a glyph
    # with no stroke data (most frontier nodes) simply has no count.
    # Likewise the Kangxi radical number, for the grid's Kangxi lens.
    for n in nodes.values():
        if n["kind"] != "glyph":
            continue
        if (f := HANZI_DATA / f"{n['glyph']}.json").exists():
            n["strokes"] = len(read_json(f)["strokes"])
        if kx := symbols.get(n["glyph"], {}).get("kangxi"):
            n["kangxi"] = kx

    # ── authored enrichment layer (docs/authored-edges.md) ──────────────────────
    # Human-asserted relations the substrate cannot derive. Purely ADDITIVE to
    # edges.json — no card projects them, so the round-trip proof is untouched.
    # ENDPOINT-AGNOSTIC: a ref may name a glyph, a word or an authored entity, so the
    # kind never forks by endpoint type — 人/入 (glyph), 可不/不可 (word) and an authored
    # entity pair are all one `association` kind (the `type` says which relation). Runs
    # last: every node it can point at (glyph, frontier, referent, word) is minted by now.
    authored = load_authored()
    for n in authored["nodes"]:
        nodes.setdefault(n["id"], {"id": n["id"], "kind": "entity",
                                   "label": n.get("label", "")})

    def resolve(ref, audience, where):
        """bare glyph → g:人 · word surface + entry audience → w:可不@cn · explicit id → itself."""
        if ":" in ref:
            rid = ref
        elif len(ref) == 1:                      # one codepoint → a glyph
            rid = f"g:{ref}"
        elif audience:
            rid = f"w:{ref}@{audience}"
        else:
            print(f"⚠ authored[{where}]: {ref!r} is multi-char but the entry declares no "
                  f"`audience` to resolve it as a word (or give an explicit id)", file=sys.stderr)
            return None
        if rid not in nodes:
            print(f"⚠ authored[{where}]: {ref!r} → {rid} matches no node (typo?)", file=sys.stderr)
            return None
        return rid

    for i, a in enumerate(authored["edges"]):
        where = "/".join(a.get("between", [])) or f"#{i}"
        aud = a.get("audience")
        atype = a.get("type")
        if atype not in ASSOCIATION_TYPES:
            print(f"⚠ authored[{where}]: unknown association type {atype!r} "
                  f"(expected {sorted(ASSOCIATION_TYPES)})", file=sys.stderr)
            continue
        basis = a.get("basis")
        if basis and basis not in ASSOCIATION_TYPES[atype]["basis"]:
            print(f"⚠ authored[{where}]: basis {basis!r} not valid for type {atype} "
                  f"(expected {sorted(ASSOCIATION_TYPES[atype]['basis'])})", file=sys.stderr)
            basis = None
        refs = [resolve(r, aud, where) for r in a.get("between", [])]
        if len(refs) < 2 or any(r is None for r in refs):
            print(f"⚠ authored[{where}]: skipped (needs ≥2 resolvable refs)", file=sys.stderr)
            continue
        # Grounding examples. `audioKey` is DERIVED, never authored — content-keyed off
        # (lang, text) by the same function gen-audio names the clip with, exactly as
        # cnAudioKey/jpAudioKey are stamped onto a card. An example with no resolvable
        # lang still renders its text; it just carries no key, and a null key already
        # means "hide the play button" (09774a9), so silence degrades cleanly.
        examples = []
        for ex in a.get("examples", []):
            tgt = resolve(ex["for"], aud, where)
            if tgt is None:
                continue
            lang = ex.get("lang") or a.get("lang") or aud
            if lang not in AUDIO_LANGS:
                print(f"⚠ authored[{where}]: example «{ex['text']}» has no lang "
                      f"({'|'.join(sorted(AUDIO_LANGS))}) — text shows, but it stays silent",
                      file=sys.stderr)
                lang = None
            examples.append({"for": tgt, "text": ex["text"], "gloss": ex.get("gloss", ""),
                             "lang": lang,
                             "audioKey": sentence_key(lang, ex["text"]) if lang else None})

        # Every association type is SYMMETRIC (unlike composes/variant) and N-ARY (己/已/巳 is a
        # three-way set, not three pairs that happen to coincide). So the shared payload
        # — basis/note/examples — is NORMALIZED onto a cluster record, and the graph gets
        # the pairwise clique of slim links pointing back at it by id.
        #
        # Clique (not a star through a reified cluster node) because the query a card asks
        # is "what does 已 confuse with?" — that stays a one-hop edge filter, and no
        # non-linguistic node leaks into nodes.json. Endpoints sorted so an edge is
        # order-independent: stable diffs, natural dedup.
        members = sorted(set(refs))
        cluster = f"{ASSOCIATION_TYPES[atype]['prefix']}:{i + 1}"
        clusters.append({"id": cluster, "kind": ASSOCIATION_KIND, "type": atype,
                         "members": members,
                         **({"basis": basis} if basis else {}),
                         **({"note": a["note"]} if a.get("note") else {}),
                         **({"examples": examples} if examples else {})})
        for x, y in combinations(members, 2):
            edges.append({"from": x, "to": y, "kind": ASSOCIATION_KIND, "type": atype,
                          "symmetric": True, "cluster": cluster, "source": "authored"})

    # validate the role overlay: in-vocabulary values, and every declared pair
    # actually landed on a composes edge (an unused entry means a typo'd char/comp).
    for char, m in roles.items():
        for comp, r in m.items():
            if r not in ROLE_VALUES:
                print(f"⚠ composition-roles: {char}←{comp} unknown role {r!r} "
                      f"(expected {sorted(ROLE_VALUES)})", file=sys.stderr)
    declared = {(c, k) for c, m in roles.items() for k in m}
    for char, comp in sorted(declared - role_used):
        print(f"⚠ composition-roles: {char}←{comp} matches no composes edge (typo?)",
              file=sys.stderr)

    # Referent imagery: stamp the curated image list (data/referents.json — the human
    # sourcing pipeline's output) onto each r:<slug> referent node, so the 义 bay can
    # lead with the referent's OWN picture (a photo of fire IS the referent) instead of
    # falling back to the glyph's own art. Slug-keyed, matching the denotes id r:<slug>.
    refpath = DATA / "referents.json"
    if refpath.exists():
        for slug, entry in read_json(refpath).items():
            node = nodes.get(f"r:{slug}")
            imgs = entry.get("images", []) if isinstance(entry, dict) else []
            if node and imgs:
                node["images"] = [{"file": im["file"], "credit": im.get("credit", ""),
                                   "license": im.get("license", ""), "source": im.get("source", "")}
                                  for im in imgs if im.get("file")]

    # Kinds (docs/category-referents.md): a referent with `isa` is a kind of another
    # (a cardboard box `isa` box), so the parent is a category, and /kinds/<parent>/
    # shows its kinds. A kind may have no glyph or word denoting it yet, so its node is
    # minted here from referents.json, with its images and its plain-text `word` per
    # language (until the words are ingested). Not in `to_card`.
    for slug, entry in (read_json(refpath) if refpath.exists() else {}).items():
        if not entry.get("isa"):
            continue
        rid = f"r:{slug}"
        if rid not in nodes:
            nodes[rid] = {"id": rid, "kind": "referent", "label": entry.get("label", slug)}
            if entry.get("images"):
                nodes[rid]["images"] = [{"file": im["file"], "credit": im.get("credit", ""),
                                         "license": im.get("license", ""),
                                         "source": im.get("source", "")}
                                        for im in entry["images"] if im.get("file")]
        if entry.get("word"):
            nodes[rid]["word"] = entry["word"]
        for parent in entry["isa"]:
            pid = f"r:{parent}"
            if pid not in nodes:
                nodes[pid] = {"id": pid, "kind": "referent",
                              "label": read_json(refpath).get(parent, {}).get("label", parent)}
            edges.append({"from": rid, "to": pid, "kind": "isa"})

    # Claims (data/claims.json, docs/claims.md): a short sourced sentence about one or
    # more referents. Each becomes a `claim` node with an `about` edge to every referent
    # it names. A real-world entity (an org, a law, a hotline) may have no word denoting
    # it yet, so its referent node is minted here from referents.json. Not in `to_card`,
    # so the round-trip proof is untouched.
    refs = read_json(refpath) if refpath.exists() else {}
    cpath = DATA / "claims.json"
    for c in (read_json(cpath).get("claims", []) if cpath.exists() else []):
        cid = f"c:{c['id']}"
        nodes[cid] = {"id": cid, "kind": "claim", "cn": c["cn"], "en": c.get("en", ""),
                      "source": c["source"], "audioKey": sentence_key("cn", c.get("say") or c["cn"])}
        for slug in c["about"]:
            rid = f"r:{slug}"
            entry = refs.get(slug, {})
            if rid not in nodes:
                nodes[rid] = {"id": rid, "kind": "referent", "label": entry.get("label", slug)}
                if entry.get("images"):
                    nodes[rid]["images"] = [{"file": im["file"], "credit": im.get("credit", ""),
                                             "license": im.get("license", ""),
                                             "source": im.get("source", "")}
                                            for im in entry["images"] if im.get("file")]
            if entry.get("category"):
                nodes[rid]["category"] = entry["category"]
            edges.append({"from": cid, "to": rid, "kind": "about"})

    # Constructions (data/constructions.json, data/sentences_io.py): one `construction`
    # node per grammar pattern (a frame with slots), with a `uses` edge to each of its
    # fixed parts (a word, else the glyph cards). Built before the sentences, which
    # point at them. Not in `to_card`.
    lex = sentences_io.lexicon()
    for c in sentences_io.load_constructions().values():
        xid = f"x:{c['id']}"
        nodes[xid] = {"id": xid, "kind": "construction", "lang": c["lang"], "frame": c["frame"],
                      "slots": sentences_io.frame_slots(c["frame"]),
                      **({"en": c["en"]} if c.get("en") else {}),
                      **({"note": c["note"]} if c.get("note") else {})}
        used = []
        for t in sentences_io.tokens({"lang": c["lang"], "seg": [{"t": p, "w": p} for p in c.get("parts", [])]}, lex):
            for tid in ([t["id"]] if not t.get("miss") else t.get("cards") or []):
                if tid and tid in nodes and tid not in used:
                    used.append(tid)
        edges += [{"from": xid, "to": tid, "kind": "uses"} for tid in used]

    # Sentences (data/sentences.json, data/sentences_io.py): one `sentence` node per
    # record, with a `uses` edge to each word or glyph card its tokens link to (a word
    # not in the graph yet reaches its carded characters instead), and one to each
    # construction it names in `cx`. Not in `to_card`.
    for rec in sentences_io.load().values():
        sid = f"s:{rec['id']}"
        nodes[sid] = {"id": sid, "kind": "sentence", "lang": rec["lang"], "text": rec["text"],
                      **({"en": rec["en"]} if rec.get("en") else {}),
                      **({"src": rec["src"]} if rec.get("src") else {}),
                      **({"audioKey": sentence_key(rec["lang"], rec["text"])} if sentences_io.voiced(rec) else {})}
        # the node keeps its tokens, so a page marks the word it was reached by (not a
        # substring: 吸烟区 inside 非吸烟区) and can show pinyin: {t, id?, cards?, py?}
        used, seg = [], []
        raw_seg = rec.get("seg") or [{"t": rec["text"]}]
        for src, t in zip(raw_seg, sentences_io.tokens(rec, lex)):
            ids = [t["id"]] if t.get("id") and not t.get("miss") else t.get("cards") or []
            for tid in ids:
                if tid and tid in nodes and tid not in used:
                    used.append(tid)
            tok = {"t": t["t"]}
            if t.get("id") and not t.get("miss") and t["id"] in nodes:
                tok["id"] = t["id"]
            elif any(c and c in nodes for c in t.get("cards") or []):
                tok["cards"] = [c if c and c in nodes else None for c in t["cards"]]
            if src.get("py"):
                tok["py"] = src["py"]
            seg.append(tok)
        nodes[sid]["seg"] = seg
        used += [f"x:{x}" for x in rec.get("cx", []) if f"x:{x}" in nodes]
        edges += [{"from": sid, "to": tid, "kind": "uses"} for tid in used]

    return list(nodes.values()), bindings, edges, clusters


# ── reverse: graph → cards (the lang-pages projection) ──────────────────────
def view(b):
    v = {"name": b["name"],
         "reading": b["readings"][0] if b["readings"] else "",
         "gloss": b["gloss"]}
    # `extra` is present iff meaningful — mirrors to_card, which carries the raw
    # reading dict (thin form_only symbols have no JP extra yet). Emitting extra:""
    # unconditionally would break the graph↔card round-trip for those.
    if b.get("extra"):
        v["extra"] = b["extra"]
    if "appearsIn" in b:
        e = b["appearsIn"]
        v["appearsIn"] = {"char": e["glyph"], "reading": e["reading"], "gloss": e["gloss"]}
    if "everyday" in b:
        v["everyday"] = b["everyday"]
    return v


def project_cards(source, nodes, bindings):
    bb = {b["id"]: b for b in bindings}
    cards = []
    for n in nodes:
        if n.get("source") != source:
            continue
        g = n["glyph"]
        cn, jp = bb[f"b:{g}@cn"], bb[f"b:{g}@jp"]
        card = {
            "glyph": g, "tag": TAG[n["tier"]],
            "image": n["media"]["image"], "animated": n["media"]["animated"],
            "cn": view(cn),
            "jp": view(jp),
        }
        if "script" in n:                     # inverse of to_card's passthrough
            card["script"] = n["script"]
        cards.append(card)
    return cards


def main():
    nodes, bindings, edges, clusters = build()
    DATA.mkdir(exist_ok=True)
    # `clusters` rides as a sibling key in edges.json: the n-ary payload of an authored
    # relation, stored ONCE and referenced by each clique link's `cluster` id. Existing
    # consumers read `.edges` (an array) and are unaffected by the new key.
    for name, payload in [("nodes", {"nodes": nodes}),
                          ("bindings", {"bindings": bindings}),
                          ("edges", {"edges": edges, "clusters": clusters})]:
        write_json(DATA / f"{name}.json", payload)

    glyphs = [n for n in nodes if n["kind"] == "glyph"]
    entities = sum(1 for n in nodes if n["kind"] == "entity")
    print(f"nodes:    {len(nodes)}  "
          f"({sum(1 for n in glyphs if not n.get('frontier'))} real glyph, "
          f"{sum(1 for n in glyphs if n.get('frontier'))} frontier, "
          f"{sum(1 for n in nodes if n['kind']=='referent')} referent, "
          f"{sum(1 for n in nodes if n['kind']=='word')} word"
          + (f", {entities} entity" if entities else "")
          + f", {sum(1 for n in nodes if n['kind']=='claim')} claim"
          + f", {sum(1 for n in nodes if n['kind']=='sentence')} sentence"
          + f", {sum(1 for n in nodes if n['kind']=='construction')} construction)")
    print(f"bindings: {len(bindings)}")
    composes = [e for e in edges if e["kind"] == "composes"]
    print(f"edges:    {len(edges)}  "
          f"({len(composes)} composes [{sum(1 for e in composes if e.get('role'))} typed], "
          f"{sum(1 for e in edges if e['kind']=='denotes')} denotes, "
          f"{sum(1 for e in edges if e['kind']=='variant')} variant, "
          f"{sum(1 for e in edges if e['kind']=='about')} about, "
          f"{sum(1 for e in edges if e['kind']=='uses')} uses, "
          f"{sum(1 for e in edges if e.get('type')=='confusable')} confusable, "
          f"{sum(1 for e in edges if e.get('type')=='cognate')} cognate "
          f"association in {len(clusters)} cluster{'' if len(clusters)==1 else 's'})")

    # round-trip proof: the graph must faithfully re-emit the symbol projection
    ok = True
    syms = load_symbols()
    by_source = {"radicals": [], "strokes": []}
    for sym in syms.values():
        by_source[source_of(sym)].append(to_card(sym))
    for src in ("radicals", "strokes"):
        original = by_source[src]
        rebuilt = project_cards(src, nodes, bindings)
        if original == rebuilt:
            print(f"round-trip {src+'.json':16} ✓  ({len(rebuilt)} cards identical)")
        else:
            ok = False
            print(f"round-trip {src+'.json':16} ✗  MISMATCH")
            for o, r in zip(original, rebuilt):
                if o != r:
                    diff = [k for k in o if o.get(k) != r.get(k)]
                    print(f"    {o['glyph']}: differs in {diff}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

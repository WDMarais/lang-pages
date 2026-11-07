#!/usr/bin/env python3
"""Turn a bare glyph into a symbol stub, so an ingest starts from a filled-in
skeleton instead of a blank file.

Scaffolds ONLY what is mechanically derivable — codepoint, Kangxi number, page
class, whether stroke data exists, the structural decomposition. Every field
that is a judgment call (readings, glosses, a program's meaning-vs-mnemonic
`kind`) is written as a literal "TODO" for a human to resolve. The point is to
kill the per-glyph lookup toil, NOT to guess content: a stub that quietly
invents a reading is worse than no stub.

  python3 data/scaffold.py 出 右          # write data/symbols/{出,右}.json
  python3 data/scaffold.py 出 --fetch     # also pull HanziWriter stroke data
  python3 data/scaffold.py 出 --force     # overwrite an existing symbol
  python3 data/scaffold.py 请 --draft     # also draft from the open dictionaries

--draft writes `composes` from MMAH's suggestion and fills drafts from the cached
open dictionaries (data/.cache, gitignored): the CN reading(s), gloss and
traditional form from CC-CEDICT, the JP form + on/kun from KANJIDIC2. Every
drafted value is a candidate, not an answer: a polyphone lists all its readings
("ba / bā") and the gloss is CEDICT's first sense, so each still needs a human
pass (pick the reading, write the gloss and `extra`). Fields with no source stay
"TODO".

Nothing downstream is run. After editing the TODOs, take the normal path:
fetch-decomp → build-graph → build-pages → gen-audio (docs/authoring.md).
"""
import gzip
import importlib.util
import json
import re
import subprocess
import sys

from paths import DATA, ROOT, SYM, read_json, write_json

HANZI = ROOT / "shared" / "hanzi-data"
TODO = "TODO"


def kangxi_number(glyph):
    """The glyph's Kangxi radical number, or None. Read from the 214-spine, which
    is the same reference build-pages joins /kangxi/ against."""
    for r in read_json(DATA / "kangxi.json")["radicals"]:
        if r["glyph"] == glyph:
            return r["num"]
    return None


def decomposition(glyph):
    """MMAH's suggested immediate components — a HINT to seed the symbol's
    `composes` field, which (authored) is the source of truth build-graph reads.
    Shells out to the fetch-decomp aid; [] if MMAH can't decompose the glyph."""
    r = subprocess.run([sys.executable, str(DATA / "fetch-decomp.py"), glyph],
                       capture_output=True, text=True)
    if r.returncode != 0:
        return []
    try:
        return json.loads(r.stdout).get(glyph, [])
    except (ValueError, json.JSONDecodeError):
        return []


def has_strokes(glyph):
    return (HANZI / f"{glyph}.json").exists()


def fetch_strokes(glyph):
    """Best-effort pull of HanziWriter data. A component absent from the dataset
    (a katakana-shaped part) will fail here — that is expected, and the caller
    falls back to animated:false, which is a valid stub until someone lifts the
    strokes out of a character that contains it (see fetch.py --lift)."""
    r = subprocess.run([sys.executable, str(HANZI / "fetch.py"), glyph],
                       capture_output=True, text=True)
    return r.returncode == 0 and has_strokes(glyph)


CEDICT = DATA / ".cache" / "dict" / "cedict" / "cedict_1_0_ts_utf-8_mdbg.txt.gz"


def cedict(glyphs):
    """{simplified glyph: [(traditional, numbered pinyin, [senses])…]} for the
    single-character CC-CEDICT entries of `glyphs`, in file order. Surname-only
    entries (capitalised pinyin) are dropped: they are never the card's reading."""
    out = {g: [] for g in glyphs}
    if not CEDICT.exists():
        return out
    pat = re.compile(r"^(\S+) (\S+) \[([^\]]+)\] /(.*)/$")
    with gzip.open(CEDICT, "rt", encoding="utf-8") as f:
        for line in f:
            m = pat.match(line.strip())
            if not m or m.group(2) not in out or m.group(3)[0].isupper():
                continue
            out[m.group(2)].append((m.group(1), m.group(3), m.group(4).split("/")))
    return out


def _marked(numbered):
    """tone-numbered → marked, borrowed from add-words.py (one converter, not two)."""
    spec = importlib.util.spec_from_file_location("add_words", DATA / "add-words.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.numbered_to_marked(numbered)


def kanjidic_entry(forms):
    """(jp form, {"on", "kun"}) for the first of `forms` KANJIDIC2 has, else (None, None).
    Uses fetch-kanjidic's parser over its cached dictionary (no download here)."""
    spec = importlib.util.spec_from_file_location("fetch_kanjidic", DATA / "fetch-kanjidic.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if not mod.CACHE.exists():
        return None, None
    kd = kanjidic_entry.cache = getattr(kanjidic_entry, "cache", None) or mod.dictionary()
    for f in forms:
        if kd.get(f):
            return f, kd[f]
    return None, None


def draft(sym, entries):
    """Fill `sym`'s cn/jp stubs and script.traditional from the dictionaries, as
    candidates; see --draft in the module docstring."""
    g = sym["glyph"]
    # "variant of 歡|欢" entries are other spellings, not the glyph's own form or sense
    entries = [e for e in entries or [] if not e[2][0].startswith("variant of")] or entries
    if entries:
        readings = list(dict.fromkeys(_marked(e[1]) for e in entries))
        cn = sym["readings"]["cn"]
        cn["reading"] = " / ".join(readings)
        cn["gloss"] = "; ".join(s for s in entries[0][2][:3] if s)
        trads = list(dict.fromkeys(e[0] for e in entries if e[0] != g))
        if trads:
            sym["script"] = {"traditional": [{"glyph": t} for t in trads]}
    else:
        trads = []
    form, kd = kanjidic_entry([g, *trads])
    if form:
        jp = sym["readings"]["jp"]
        jp["name"] = form
        jp["reading"] = " / ".join(kd["kun"][:2] + kd["on"][:2]) or TODO
        jp["extra"] = f"漢字「{form}」({' · '.join(kd['kun'][:3] + kd['on'][:2])}) · TODO"
    return sym


def reading_stub(name):
    return {"name": name, "reading": TODO, "gloss": TODO, "extra": TODO}


def scaffold(glyph, fetch=False, parts=None, entries=None):
    kangxi = kangxi_number(glyph)
    if fetch and not has_strokes(glyph):
        fetch_strokes(glyph)
    sym = {
        "glyph": glyph,
        "cp": f"U+{ord(glyph):04X}",
        # `char` is the safe default: it is the only class that lands on
        # /characters/, so a mis-scaffolded comp is visible immediately rather
        # than silently missing. Carrying a Kangxi number does not settle this
        # either way (口 is a char, 亠 is a comp) — hence the review line.
        "class": "char",
        **({"kangxi": kangxi} if kangxi else {}),
        "form": {"animated": has_strokes(glyph), "image": ""},
        **({"composes": parts} if parts else {}),
        "readings": {"cn": reading_stub(glyph), "jp": reading_stub(glyph)},
    }
    if entries is not None:
        draft(sym, entries)
    write_json(SYM / f"{glyph}.json", sym)
    return sym


def main(argv):
    force = "--force" in argv
    fetch = "--fetch" in argv
    dodraft = "--draft" in argv
    glyphs = [a for a in argv if not a.startswith("-")]
    if not glyphs:
        sys.exit(__doc__)
    if dodraft and not CEDICT.exists():
        print(f"note: no CC-CEDICT at {CEDICT.relative_to(ROOT)}; CN fields stay TODO")
    dic = cedict(glyphs) if dodraft else {}

    for g in glyphs:
        path = SYM / f"{g}.json"
        if path.exists() and not force:
            print(f"skip  {g}  (already carded — --force to overwrite)")
            continue
        parts = decomposition(g)
        usable = [p for p in parts if len(p) == 1 and p not in "？?" and p != g]
        sym = scaffold(g, fetch=fetch, parts=usable if dodraft else None,
                       entries=dic.get(g) if dodraft else None)
        bits = [f"cp {sym['cp']}"]
        if sym.get("kangxi"):
            bits.append(f"kangxi {sym['kangxi']}")
        bits.append("animated " + ("✓" if sym["form"]["animated"] else "✗ (fetch or --lift)"))
        if parts:
            bits.append("parts " + " ".join(parts))
        if dodraft:
            bits.append(f"cn {sym['readings']['cn']['reading']} · jp {sym['readings']['jp']['name']}")
        print(f"wrote {g}  ({' · '.join(bits)})")

    print("\nreview in each stub:")
    print("  class     — 'char' assumed; set 'comp' for a building-block shape")
    print("  readings  — every TODO (name/reading/gloss/extra, cn + jp)")
    print("  _spine.json — add the glyph in editorial position (else appended sorted)")


if __name__ == "__main__":
    main(sys.argv[1:])

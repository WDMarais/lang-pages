#!/usr/bin/env python3
"""Fetch frequency lists and project them onto our graph's keys.

Sources are declared in data/freq-sources.json (what each corpus is, why we use it,
its bias, licence evidence, and the SHAPE of its file). This script:

  1. fetches each source whole into data/.cache/freq/<id>/ (gitignored, never shipped;
     one directory per source, parsed as data — nothing in it is executed);
  2. parses it by its declared shape into {key: count} (or {key: rank} for rank-only
     sources), ranking over the WHOLE list, so a rank means the same thing whatever
     our graph happens to contain;
  3. writes data/freq/<id>.json with only the keys our graph has (glyph nodes, and word
     nodes for word-unit sources) — a projection, not a copy of the list.

    python3 data/fetch-freq.py                    # every source
    python3 data/fetch-freq.py subtlex-ch         # just this one
    python3 data/fetch-freq.py --refresh junda-modern   # re-download first

Re-run after adding glyphs or words: downloads are cached, so it is a re-projection.
It is not a build.py step — the build must be complete without network or cache.
Principles and how to add a source: docs/frequency-sources.md.
"""
import gzip
import io
import re
import sys
import urllib.request
import zipfile

from paths import DATA, ROOT, read_json, write_json

REG = DATA / "freq-sources.json"
CACHE = DATA / ".cache" / "freq"
OUT = DATA / "freq"
UA = {"User-Agent": "lang-pages fetch-freq (private study tool)"}


# ── fetch ──────────────────────────────────────────────────────────────────────
def raw_bytes(src, refresh):
    """The source's file as bytes: `local:<repo path>` is read in place, a URL is cached
    whole under data/.cache/freq/<id>/raw (one dir per source)."""
    url = src["url"]
    if url.startswith("local:"):
        path = ROOT / url[len("local:"):]
        if not path.exists():
            sys.exit(f"{src['id']}: {path} missing (fetched by another script; see its entry)")
        return path.read_bytes()
    dest = CACHE / src["id"] / "raw"
    if refresh or not dest.exists():
        dest.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
            dest.write_bytes(r.read())
        print(f"  fetched {url} → {dest.relative_to(ROOT)}")
    return dest.read_bytes()


def member(data, name):
    """`name` inside a zip, or the bytes themselves when there is no member to pick."""
    return zipfile.ZipFile(io.BytesIO(data)).read(name) if name else data


# ── parse: one function per FORMAT; a source's `shape` fills in the details ───────
def parse_delimited(data, sh):
    """Text table → [(key, count)] in file order. shape: encoding, delimiter, key/count
    column indexes, and either `skip` (leading lines) or `comment` (line prefix)."""
    text = member(data, sh.get("member")).decode(sh.get("encoding", "utf-8"))
    lines = text.splitlines()[sh.get("skip", 0):]
    out = []
    for line in lines:
        if not line.strip() or (sh.get("comment") and line.startswith(sh["comment"])):
            continue
        cols = line.split(sh.get("delimiter", "\t"))
        out.append((cols[sh["key"]].strip(), int(cols[sh["count"]].replace(",", ""))))
    return out


def parse_unihan_field(data, sh):
    """A Unihan field whose value carries counts in parentheses (kHanyuPinlu:
    'de5(75596) di4(157)') → [(char, summed count)]."""
    text = member(data, sh["member"]).decode("utf-8")
    out = []
    for line in text.splitlines():
        p = line.split("\t")
        if len(p) == 3 and p[1] == sh["field"]:
            out.append((chr(int(p[0][2:], 16)), sum(int(c) for c in re.findall(r"\((\d+)\)", p[2]))))
    return out


def parse_kanjidic_rank(data, sh):
    """KANJIDIC2 <freq> → [(kanji, None)] in rank order (rank-only: no counts)."""
    xml = gzip.decompress(data).decode("utf-8")
    ranked = []
    for block in xml.split("<character>")[1:]:
        lit = re.search(r"<literal>(.+?)</literal>", block)
        f = re.search(r"<freq>(\d+)</freq>", block)
        if lit and f:
            ranked.append((int(f.group(1)), lit.group(1)))
    return [(k, None) for _, k in sorted(ranked)]


PARSERS = {
    "delimited": parse_delimited,
    "unihan-field": parse_unihan_field,
    "kanjidic-rank": parse_kanjidic_rank,
}


def ranked(rows):
    """[(key, count|None)] → {key: (rank, per_million|None)}, ranked over the whole list.
    Counted rows rank by count (ties keep file order); rank-only rows keep file order.
    A key seen twice keeps its first (higher) entry."""
    counted = all(c is not None for _, c in rows)
    if counted:
        rows = sorted(rows, key=lambda kc: -kc[1])
        total = sum(c for _, c in rows)
    out = {}
    for i, (k, c) in enumerate(rows, 1):
        if k not in out:
            out[k] = (i, round(c * 1e6 / total, 2) if counted else None)
    return out


# ── project onto our keys ───────────────────────────────────────────────────────
def our_keys(src):
    """{our key: the surface to look up in this source}. Glyph keys are our glyph
    node surfaces; a Japanese source looks a glyph up by its Japanese form when the JP
    binding has one (节 → 節). Word-unit sources take word nodes of the source's lang."""
    nodes = read_json(DATA / "nodes.json")["nodes"]
    if src["unit"] == "word":
        return {n["glyph"]: n["glyph"] for n in nodes
                if n.get("kind") == "word" and n.get("audience") == src["lang"]}
    keys = {n["glyph"]: n["glyph"] for n in nodes if n.get("kind") == "glyph"}
    if src["lang"] == "jp":
        for b in read_json(DATA / "bindings.json")["bindings"]:
            g = b["glyph_id"][2:]
            if b.get("lang") == "jp" and b.get("form") and g in keys:
                keys[g] = b["form"]["glyph"]
    return keys


def project(src, refresh):
    rows = PARSERS[src["shape"]["format"]](raw_bytes(src, refresh), src["shape"])
    table = ranked(rows)
    keys = our_keys(src)
    entries = {}
    for k, look in keys.items():
        if look in table:
            rank, pm = table[look]
            e = {"rank": rank}
            if pm is not None:
                e["pm"] = pm
            if look != k:
                e["as"] = look
            entries[k] = e
    meta = {f: src[f] for f in ("id", "label", "lang", "unit", "corpus", "bias", "attribution")}
    meta["licence"] = src["licence"]["status"]
    write_json(OUT / f"{src['id']}.json", {
        "_note": "GENERATED by data/fetch-freq.py from data/freq-sources.json — do not edit. "
                 "{source: meta, size: entries in the full list, keys: {our key: {rank, pm?, as?}}}: "
                 "rank over the whole list (1 = most frequent), pm = per million (absent for "
                 "rank-only sources), as = the surface looked up when it differs from our key. "
                 "Only keys our graph has are kept; the list itself is not redistributed.",
        "source": meta,
        "size": len(table),
        "keys": dict(sorted(entries.items(), key=lambda kv: kv[1]["rank"])),
    })
    print(f"  {src['id']}: {len(entries)}/{len(keys)} of our keys found · list size {len(table)}")


def main(argv):
    refresh = "--refresh" in argv
    want = [a for a in argv if not a.startswith("--")]
    sources = read_json(REG)["sources"]
    unknown = set(want) - {s["id"] for s in sources}
    if unknown:
        sys.exit(f"unknown source(s): {', '.join(sorted(unknown))}")
    OUT.mkdir(exist_ok=True)
    for src in sources:
        if not want or src["id"] in want:
            project(src, refresh)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

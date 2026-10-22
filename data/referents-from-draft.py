#!/usr/bin/env python3
"""Turn the draft Kangxi gallery's picks into rows for data/referents-from-qc.py.

The draft pages (/draft/kangxi/) hold every candidate image per radical with a tier;
the public /kangxi/ cards show a referent's images from data/referents.json. This
bridges the two for an EXPLICIT list of radicals: per radical it takes the lead (the
★ in draft/kangxi/notes.json, else the first touchstone — reported, never silent),
then the following touchstones, until the radical's referent holds --total images.
Tier overrides from notes.json apply; a radical marked `ceiling: sentence` (no
stand-alone picture can carry it) is skipped, said on stderr. It writes decision rows only; the fold itself
(licence guard, dedupe by source, WebP, referents.json) stays referents-from-qc.py's.

    python3 data/referents-from-draft.py 86 85 75 > /tmp/draft-picks.json
    python3 data/referents-from-qc.py /tmp/draft-picks.json --pack draft/kangxi          # dry-run
    python3 data/referents-from-qc.py /tmp/draft-picks.json --pack draft/kangxi --apply

Exit: 0 · 1 a radical number is not in the gallery.
"""
import argparse
import importlib.util
import json
import sys

import imaging
import paths

DRAFT = paths.ROOT / "draft" / "kangxi"


def fold_module():
    """referents-from-qc.py, for its glyph → referent bridge (hyphenated filename)."""
    spec = importlib.util.spec_from_file_location("fold", paths.DATA / "referents-from-qc.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def picks(rad, notes, room, have_sources=()):
    """Up to `room` images for one radical: lead first, then the other touchstones. A
    repeat of a picked or already-folded image (same source or title, however spelled)
    is passed over, so the next touchstone fills its place."""
    over = notes.get("images", {})
    keep = [im for im in rad["images"]
            if over.get(im["id"], {}).get("tier", im["tier"]) == "keep"]
    lead = notes.get("lead")
    if lead:
        first = next((im for im in rad["images"] if im["id"] == lead), None)
    else:
        first = keep[0] if keep else None
        print(f"  {rad['num']} {rad['glyph']}: no ★ lead in notes.json — using the first touchstone",
              file=sys.stderr)
    order = ([first] if first else []) + [im for im in keep if im is not first]
    seen, out = set(have_sources), []
    for im in order:
        keys = {imaging.source_key(im["source"]), "title:" + imaging.title_key(im.get("title", ""))}
        keys.discard("title:")
        if keys & seen:
            continue
        seen |= keys
        out.append(im)
    return out[:max(room, 0)]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("nums", nargs="+", type=int, help="Kangxi radical numbers")
    ap.add_argument("--total", type=int, default=4, help="images per referent, existing included")
    args = ap.parse_args()

    gallery = {r["num"]: r for r in json.load(open(DRAFT / "gallery.json", encoding="utf-8"))["radicals"]}
    notes = json.load(open(DRAFT / "notes.json", encoding="utf-8")).get("radicals", {})
    referents = json.load(open(paths.DATA / "referents.json", encoding="utf-8"))
    d2g = fold_module().denotes_by_glyph()

    missing = [n for n in args.nums if n not in gallery]
    if missing:
        print(f"not in the draft gallery: {missing}", file=sys.stderr)
        return 1
    rows = []
    for n in args.nums:
        rad = gallery[n]
        if notes.get(str(n), {}).get("ceiling") == "sentence":
            print(f"  {n} {rad['glyph']}: ceiling = sentence — no touchstone to fold, skipped", file=sys.stderr)
            continue
        rid = d2g.get(rad["glyph"], f"r:{rad['slug']}")
        folded = referents.get(rid[2:], {}).get("images", [])
        have_sources = {imaging.source_key(im.get("source", "")) for im in folded}
        for im in picks(rad, notes.get(str(n), {}), args.total - len(folded), have_sources):
            rows.append({"num": n, "glyph": rad["glyph"], "slug": rad["slug"], "file": im["id"],
                         "path": im["file"], "title": im.get("title", ""),
                         "credit": im["credit"], "license": im["license"],
                         "source": im["source"], "decision": "keep"})
    json.dump({"decisions": rows}, sys.stdout, ensure_ascii=False, indent=2)
    print()
    return 0


if __name__ == "__main__":
    sys.exit(main())

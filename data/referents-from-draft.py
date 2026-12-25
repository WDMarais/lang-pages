#!/usr/bin/env python3
"""Turn the draft Kangxi gallery's picks into rows for data/referents-from-qc.py.

The draft pages (/draft/kangxi/) hold every candidate image per radical with a tier;
the public /kangxi/ cards show a referent's images from data/referents.json. This
bridges the two for an EXPLICIT list of radicals: per radical it takes the lead (the
★ in draft/kangxi/notes.json, else the first touchstone — reported, never silent),
then every other touchstone not yet folded. --total caps the referent at that many
images, existing included; the keeps it leaves out are named on stderr, and an
unfolded ★ goes in even past the cap. Tier overrides from notes.json apply; a
radical marked `ceiling: sentence` (no stand-alone picture can carry it) is skipped,
said on stderr. It writes decision rows only; the fold itself (licence guard, dedupe
by source, WebP, referents.json) stays referents-from-qc.py's — data/fold.py runs
the lot, ★ reorder and build included.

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


def tier(im, notes):
    """An image's tier as annotated: the notes.json override, else the import's."""
    return notes.get("images", {}).get(im["id"], {}).get("tier", im["tier"])


def lead_ok(tier, ceiling):
    """The ★ is one image of the top tier — a touchstone, or a sentence image under a
    sentence ceiling — never a tier of its own. Mirrors leadOk in shared/gallery.js."""
    return tier == "keep" or (ceiling == "sentence" and tier == "sentence")


def lead_problems(notes, gallery):
    """One line per ★ that is missing from its radical or sits off the top tier."""
    out = []
    for n, rn in sorted(notes.get("radicals", {}).items(), key=lambda x: int(x[0])):
        lead, rad = rn.get("lead"), gallery.get(int(n))
        if not lead or not rad:
            continue
        im = next((im for im in rad["images"] if im["id"] == lead), None)
        if im is None:
            out.append(f"{n} {rad['glyph']}: ★ {lead} is not in the gallery")
        elif not lead_ok(tier(im, rn), rn.get("ceiling")):
            out.append(f"{n} {rad['glyph']}: ★ {lead} «{im.get('title', '')[:50]}» is {tier(im, rn)}, "
                       "not on the top tier")
    return out


def candidates(rad, notes, have_sources=()):
    """Every unfolded touchstone of one radical, lead first. A repeat of a picked or
    already-folded image (same source or title, however spelled) is passed over."""
    keep = [im for im in rad["images"] if tier(im, notes) == "keep"]
    first = next((im for im in keep if im["id"] == notes.get("lead")), None)
    if first is None:
        first = keep[0] if keep else None
        why = "★ is off the top tier" if notes.get("lead") else "no ★ lead in notes.json"
        print(f"  {rad['num']} {rad['glyph']}: {why} — using the first touchstone", file=sys.stderr)
    order = ([first] if first else []) + [im for im in keep if im is not first]
    # A bare label for a title ("Bamboo", "sheep" on Flickr) says nothing about which
    # picture it is, so it is no evidence of a repeat; the fold's picture check still runs.
    seen, out = set(have_sources), []
    for im in order:
        keys = {imaging.source_key(im["source"])}
        title = imaging.title_key(im.get("title", ""))
        if title and not imaging.generic_title(title, rad.get("slug"), rad.get("meaning")):
            keys.add("title:" + title)
        if keys & seen:
            continue
        seen |= keys
        out.append(im)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("nums", nargs="+", type=int, help="Kangxi radical numbers")
    ap.add_argument("--total", type=int, help="cap: images per referent, existing included (default: every keep)")
    args = ap.parse_args()

    rows = draft_rows(args.nums, args.total)
    if rows is None:
        return 1
    json.dump({"decisions": rows}, sys.stdout, ensure_ascii=False, indent=2)
    print()
    return 0


def draft_rows(nums, total, referent=None):
    """The decision rows for `nums` (None, said on stderr, when one is not in the gallery).
    `referent` (a slug) sends them to that referent instead of the glyph's — for a radical
    whose gallery holds a modern-sense set (疋's bolts of cloth, not its original foot)."""
    gallery = {r["num"]: r for r in json.load(open(DRAFT / "gallery.json", encoding="utf-8"))["radicals"]}
    notes = json.load(open(DRAFT / "notes.json", encoding="utf-8")).get("radicals", {})
    referents = json.load(open(paths.DATA / "referents.json", encoding="utf-8"))
    d2g = fold_module().denotes_by_glyph()

    missing = [n for n in nums if n not in gallery]
    if missing:
        print(f"not in the draft gallery: {missing}", file=sys.stderr)
        return None
    rows = []
    for n in nums:
        rad = gallery[n]
        if notes.get(str(n), {}).get("ceiling") == "sentence":
            print(f"  {n} {rad['glyph']}: ceiling = sentence — no touchstone to fold, skipped", file=sys.stderr)
            continue
        rid = f"r:{referent}" if referent else d2g.get(rad["glyph"], f"r:{rad['slug']}")
        folded = referents.get(rid[2:], {}).get("images", [])
        have_sources = {imaging.source_key(im.get("source", "")) for im in folded}
        rn = notes.get(str(n), {})
        cand = candidates(rad, rn, have_sources)
        take = cand if total is None else cand[:max(total - len(folded), 0)]
        if not take and cand and cand[0]["id"] == rn.get("lead"):
            take = cand[:1]                       # an unfolded ★ beats the cap
        if len(take) < len(cand):
            print(f"  {n} {rad['glyph']}: {len(cand) - len(take)} keep(s) over --total {total}, not folded: "
                  + ", ".join(im["id"] for im in cand[len(take):]), file=sys.stderr)
        for im in take:
            rows.append({"num": n, "glyph": rad["glyph"], "slug": rad["slug"], "file": im["id"],
                         "path": im["file"], "title": im.get("title", ""),
                         "credit": im["credit"], "license": im["license"],
                         "source": im["source"], "decision": "keep",
                         **({"referent": referent} if referent else {})})
    return rows


if __name__ == "__main__":
    sys.exit(main())

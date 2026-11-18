#!/usr/bin/env python3
"""Contact sheets + a listing for radicals in the DRAFT Kangxi gallery (draft/kangxi/).

qc-sheet.py's counterpart for the imported gallery: the tiering of a radical's draft
pool (the board's C boxes, the `candidate-tiering` skill) needs every candidate at a
glance with its effective tier (the import's, overridden by notes.json), the ★ lead,
title, licence and the notes already left on it.

    python3 data/draft-sheet.py 11 22 41-63          # listing + one sheet per radical
    python3 data/draft-sheet.py 11 --no-sheet        # listing only
    python3 data/draft-sheet.py 11-180 --leads       # one line per radical: its ★ lead

Each image is numbered #1… in gallery order; the sheet labels match the listing.
Sheets go to data/.cache/draft-sheets/<num>.jpg (git-ignored). Needs ImageMagick.
"""
import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

import paths

DRAFT = paths.ROOT / "draft" / "kangxi"
OUT = paths.DATA / ".cache" / "draft-sheets"


def nums(specs):
    out = []
    for s in specs:
        a, _, b = s.partition("-")
        out += range(int(a), int(b or a) + 1)
    return out


def sheet(num, rows, cols, size):
    OUT.mkdir(parents=True, exist_ok=True)
    dest = OUT / f"{num}.jpg"
    with tempfile.TemporaryDirectory() as tmp:
        tiles = []
        for i, (im, tier, star) in enumerate(rows, 1):
            src = DRAFT / im["file"]
            png = Path(tmp) / f"{i:03}.png"
            if src.suffix == ".svg":     # ImageMagick's own SVG renderer drops some files
                subprocess.run(["rsvg-convert", "-w", str(size), "-b", "white", "-o", str(png), str(src)], check=True)
            else:
                subprocess.run(["convert", f"{src}[0]", "-thumbnail", f"{size}x{size}", str(png)],
                               check=True, capture_output=True)
            tiles += ["-label", f"#{i} {tier}{' ★' if star else ''}", str(png)]
        subprocess.run(["montage", *tiles, "-tile", f"{cols}x", "-geometry", f"{size}x{size}+6+6",
                        "-pointsize", "18", "-background", "#F4F1EA", str(dest)], check=True)
    return dest


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("radicals", nargs="+", help="numbers or ranges, e.g. 11 22 41-63")
    ap.add_argument("--no-sheet", action="store_true")
    ap.add_argument("--leads", action="store_true", help="one line per radical: ceiling, ★ lead, its note")
    ap.add_argument("--cols", type=int, default=6)
    ap.add_argument("--size", type=int, default=220)
    args = ap.parse_args()
    gallery = {r["num"]: r for r in paths.read_json(DRAFT / "gallery.json")["radicals"]}
    notes = paths.read_json(DRAFT / "notes.json")["radicals"]
    for num in nums(args.radicals):
        r = gallery.get(num)
        if not r:
            print(f"── {num}: not in the draft gallery", file=sys.stderr)
            continue
        n = notes.get(str(num)) or {}
        if args.leads:
            ids = [im["id"] for im in r["images"]]
            lead = n.get("lead")
            star = (f"★ #{ids.index(lead) + 1} {r['images'][ids.index(lead)]['title'][:50]}"
                    if lead in ids else "★ —")
            note = n.get("images", {}).get(lead, {}).get("note", "") if lead else ""
            print(f"{num:>3} {r['glyph']} {n.get('ceiling', ''):<8} {star}" + (f"  | {note[:100]}" if note else ""))
            continue
        ann = n.get("images", {})
        print(f"── {num} {r['glyph']} {r['meaning']}"
              + (f" · ceiling {n['ceiling']}" if n.get("ceiling") else "")
              + (f" · ★ {n['lead']}" if n.get("lead") else ""))
        if n.get("note"):
            print(f"   note: {n['note']}")
        rows = []
        for i, im in enumerate(r["images"], 1):
            a = ann.get(im["id"], {})
            tier = a.get("tier", im["tier"])
            star = n.get("lead") == im["id"]
            rows.append((im, tier, star))
            moved = f" (import {im['tier']})" if tier != im["tier"] else ""
            print(f"  #{i:<3}{im['id']} {tier:<8}{moved}{' ★' if star else ''} {im['title'][:70]}"
                  f"  [{im['license']}]")
            for label, text in (("pack", im.get("note")), ("note", a.get("note"))):
                if text:
                    print(f"       {label}: {text[:160]}")
        if not args.no_sheet:
            print(f"   sheet: {sheet(num, rows, args.cols, args.size)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

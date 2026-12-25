#!/usr/bin/env python3
"""Contact sheets + a triage listing for radicals in a referent-imagery QC pack.

The tiering run (see the `candidate-tiering` skill) needs, per radical, one glance at
every candidate and the facts that decide a tier without opening each file: licence,
title, contributor notes, and the defects that would otherwise surface only at fold
time. This prints that listing and writes one montage JPEG per radical to look at.

    python3 data/qc-sheet.py 211-214                 # listing + sheets
    python3 data/qc-sheet.py 3 17 40-42 --no-sheet   # listing only
    python3 data/qc-sheet.py 212 --cols 8 --size 260

Flags per image (all cheap, all things we hit by hand during the Kangxi run):
  NO-JSON     bytes in images/ with no submission entry (no licence or source)
  NO-IMG      a submission entry whose file is missing
  LICENCE     not a free licence (same rule as the viewer's licOk: PD/CC0/CC BY/BY-SA)
  DUP of X    byte-identical to another file in the radical
  BIG n MB    over --big MB (default 8): downscale at fold
  TYPE x      the bytes are not what the extension says (a WebP saved as .svg)

The brief block (the Gemini sourcing brief's first lines for the radical) comes from
the pack's `_gemini_*.docx` via pandoc, cached as text next to the sheets.

Sheets and thumbnails go to data/.cache/qc/sheets/ (git-ignored). Needs ImageMagick
(convert, montage), rsvg-convert, file, and pandoc for the brief.
"""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

from paths import DATA

DEFAULT_PACK = DATA / ".cache" / "qc" / "kangxi_radical_imagery"
DEFAULT_OUT = DATA / ".cache" / "qc" / "sheets"

# The viewer's licOk (data/qc-viewer.py), mirrored: free = public domain, CC0, CC BY, CC BY-SA.
def licence_ok(lic):
    u = (lic or "").strip().upper()
    if u.startswith("PUBLIC DOMAIN") or u == "PD" or u.startswith("PD ") or u.startswith("CC0"):
        return True
    return any(u == o or u.startswith(o + " ") for o in ("CC BY", "CC BY-SA"))

# Extension → the mime prefixes its bytes may legitimately have.
EXT_MIME = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png",
            ".gif": "image/gif", ".webp": "image/webp", ".svg": "image/svg",
            ".tif": "image/tiff", ".tiff": "image/tiff"}
# mime → ImageMagick format prefix, so a mislabelled file still thumbnails.
MAGICK_FMT = {"image/jpeg": "jpg", "image/png": "png", "image/gif": "gif",
              "image/webp": "webp", "image/tiff": "tiff"}


def parse_nums(specs):
    nums = []
    for s in specs:
        a, _, b = s.partition("-")
        nums += range(int(a), int(b or a) + 1)
    return nums


def contributor_rank(name):
    """Pack order: the base contributor's files first, then each later batch (jj, lmar, own)."""
    m = re.search(r"-([a-z]+)-\d+\.", name)
    return (m.group(1) if m else "", name)


def load_meta(folder):
    meta = {}
    for j in sorted(folder.glob("*.json")):
        try:
            data = json.loads(j.read_text(encoding="utf-8"))
        except ValueError:
            continue
        for k, v in data.items():
            if k.startswith("_") or not isinstance(v, dict):
                continue
            for im in v.get("images", []):
                meta[im["file"]] = im
    return meta


def mime(path):
    out = subprocess.run(["file", "-b", "--mime-type", str(path)], capture_output=True, text=True)
    return out.stdout.strip()


def load_brief(pack, out):
    """num → the first few non-blank lines of that radical's sourcing brief, or {}."""
    docx = next(iter(sorted(pack.glob("_gemini_*.docx"))), None)
    if not docx:
        return {}
    cache = out / "brief.txt"
    if not cache.exists() or cache.stat().st_mtime < docx.stat().st_mtime:
        if not shutil.which("pandoc"):
            return {}
        out.mkdir(parents=True, exist_ok=True)
        subprocess.run(["pandoc", "-t", "plain", str(docx), "-o", str(cache)], check=True)
    briefs, cur = {}, None
    for line in cache.read_text(encoding="utf-8").splitlines():
        m = re.match(r"Radical (\d+):", line)
        if m:
            cur = int(m.group(1))
            briefs[cur] = []
        if cur is not None and line.strip() and len(briefs[cur]) < 4:
            briefs[cur].append(line.rstrip())
    return briefs


def thumbnail(src, dst, size, kind):
    if kind.startswith("image/svg"):
        cmd = ["rsvg-convert", "-w", str(size), "-h", str(size), "-a", str(src), "-o", str(dst)]
    else:
        fmt = MAGICK_FMT.get(kind)
        spec = f"{fmt}:{src}[0]" if fmt else f"{src}[0]"
        cmd = ["convert", "-limit", "time", "300", spec, "-auto-orient",
               "-thumbnail", f"{size}x{size}", str(dst)]
    try:
        return subprocess.run(cmd, capture_output=True, timeout=120).returncode == 0
    except subprocess.TimeoutExpired:
        return False


def sheet(num, folder, out, cols, size, big_mb, draw, only=None):
    print(f"===== {folder.name}")
    meta = load_meta(folder)
    imgdir = folder / "images"
    files = sorted(p.name for p in imgdir.iterdir()) if imgdir.is_dir() else []
    digests = {}
    for f in files:
        digests.setdefault(hashlib.md5((imgdir / f).read_bytes()).hexdigest(), []).append(f)
    dup_of = {f: g[0] for g in digests.values() if len(g) > 1 for f in g[1:]}

    tdir = out / f"t{num}"
    if draw:
        shutil.rmtree(tdir, ignore_errors=True)
        tdir.mkdir(parents=True)
    for f in sorted(set(files) | set(meta), key=contributor_rank):
        if only and only not in f:
            continue  # dup check above still sees the whole folder
        m = meta.get(f, {})
        flags = []
        if f not in files:
            flags.append("NO-IMG")
        if not m:
            flags.append("NO-JSON")
        elif not licence_ok(m.get("license")):
            flags.append("LICENCE")
        if f in dup_of:
            flags.append(f"DUP of {dup_of[f]}")
        if f in files:
            p = imgdir / f
            mb = p.stat().st_size / 2**20
            if mb > big_mb:
                flags.append(f"BIG {mb:.0f} MB")
            kind = mime(p)
            want = EXT_MIME.get(p.suffix.lower())
            if want and not kind.startswith(want):
                flags.append(f"TYPE {kind}")
            if draw and not thumbnail(p, tdir / f"{f}.png", size, kind):
                flags.append("NO-THUMB")
        flag = f"!!{','.join(flags)} " if flags else ""
        print(f"  {flag}{f:24} {(m.get('license') or '')[:16]:16} "
              f"{(m.get('title') or '')[:60]} | {(m.get('notes') or '')[:40]}")
    if draw:
        thumbs = sorted(tdir.glob("*.png"), key=lambda p: contributor_rank(p.name))
        if thumbs:
            dst = out / f"{num}.jpg"
            subprocess.run(["montage", "-label", "%t", *map(str, thumbs), "-tile", f"{cols}x",
                            "-geometry", "+3+3", "-pointsize", "11", str(dst)],
                           capture_output=True)
            print(f"  sheet: {dst}")


def main():
    ap = argparse.ArgumentParser(description="QC-pack contact sheets + triage listing.")
    ap.add_argument("nums", nargs="+", help="radical numbers or ranges (211-214)")
    ap.add_argument("--pack", type=Path, default=DEFAULT_PACK)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--cols", type=int, default=6)
    ap.add_argument("--size", type=int, default=220, help="thumbnail edge in px")
    ap.add_argument("--big", type=float, default=8, help="flag files over this many MB")
    ap.add_argument("--no-sheet", action="store_true", help="listing only, no thumbnails")
    ap.add_argument("--only", metavar="SUBSTR", help="list and draw only files whose name contains this (e.g. lmar-2026-12); duplicates are still checked against the whole folder")
    args = ap.parse_args()

    briefs = load_brief(args.pack, args.out)
    for num in parse_nums(args.nums):
        folder = next(iter(sorted(args.pack.glob(f"{num} *"))), None)
        if not folder:
            print(f"===== {num}: no pack folder")
        else:
            sheet(num, folder, args.out, args.cols, args.size, args.big, not args.no_sheet, args.only)
        for line in briefs.get(num, []):
            print(f"  brief: {line}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Bulk-import the Kangxi image pack into the password-gated draft gallery.

Every image the maintainer did NOT reject in the QC viewer comes in, tagged with its
tier (keep / sentence / pool). Judgement calls (lead image, register tags, sentence vs
pool splits) are made later on the draft pages themselves; this step is mechanical:

  - rasters re-encoded as WebP, short edge ≤ 800px (data/imaging.py's settings), with
    the format sniffed from the BYTES — the pack holds PNGs/WebPs saved as .svg;
  - true SVGs copied as-is;
  - each file named by a hash of its source bytes, so byte-identical duplicates
    collapse onto one file and every image keeps a stable id for annotations;
  - licence strings normalised (CC-BY-SA-3.0-US, creativecommons.org URLs, PD-PRC-…),
    then the usual PD / CC0 / CC BY / CC BY-SA rule; anything else is refused + listed.

    python3 data/kangxi-import.py                       # dry-run: counts + refusals
    python3 data/kangxi-import.py --apply               # convert + write gallery.json

Out: draft/kangxi/gallery.json (tracked; regenerated on every run — never hand-edit,
annotations live in their own file) and draft/kangxi/img/ (git-ignored, shipped by
scripts/deploy.sh's rsync, like the audio banks). Contributor names stay out of the
served gallery: the hash → pack-path map goes beside the pack (import-map.json), which
is local and git-ignored. Re-runs skip files already converted.
"""
import argparse
import hashlib
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import imaging
import paths

PACK = paths.DATA / ".cache" / "qc" / "kangxi_radical_imagery"
OUT = paths.ROOT / "draft" / "kangxi"
TIERS = ("keep", "sentence", "pool")      # display order; "rej" never comes in


def normalise_licence(lic):
    """Rewrite the odd spellings contributors used into the canonical 'CC BY-SA 3.0' form."""
    s = (lic or "").strip()
    m = re.match(r"https?://creativecommons\.org/licenses/([a-z-]+)/([\d.]+)", s, re.I)
    if m:
        return f"CC {m[1].upper()} {m[2]}"
    m = re.match(r"^CC-(BY(?:-SA)?)-(\d\.\d)(?:-(\w+))?$", s.split(",")[0], re.I)
    if m:
        return f"CC {m[1].upper()} {m[2]}" + (f" {m[3].upper()}" if m[3] else "")
    if re.match(r"^PD-", s):
        return f"Public Domain ({s})"
    return s


def licence_ok(lic):
    """PD / CC0 / CC BY / CC BY-SA at any version (same rule as referents-from-qc.py)."""
    up = (lic or "").strip().upper()
    if up.startswith("PUBLIC DOMAIN") or up == "PD" or up.startswith("PD ") or up.startswith("CC0"):
        return True
    return any(up == o or up.startswith(o + " ") for o in ("CC BY", "CC BY-SA"))


def sniff(path):
    """The real format from the first bytes: png / jpeg / gif / webp / tiff / svg, or None."""
    b = path.read_bytes()[:256]
    if b.startswith(b"\x89PNG"):
        return "png"
    if b.startswith(b"\xff\xd8"):
        return "jpeg"
    if b.startswith(b"GIF8"):
        return "gif"
    if b[:4] == b"RIFF" and b[8:12] == b"WEBP":
        return "webp"
    if b[:4] in (b"II*\x00", b"MM\x00*"):
        return "tiff"
    if b.lstrip().startswith(b"<"):
        return "svg"
    return None


def convert(src, fmt, dest):
    if dest.exists():
        return
    if fmt == "svg":
        shutil.copyfile(src, dest)
        return
    subprocess.run(["convert", f"{fmt}:{src}[0]", "-auto-orient",
                    "-resize", f"{imaging.SHORT_EDGE}x{imaging.SHORT_EDGE}^>", "-strip",
                    "-quality", str(imaging.QUALITY), str(dest)], check=True)


def main():
    ap = argparse.ArgumentParser(description="Bulk-import the Kangxi pack into draft/kangxi/.")
    ap.add_argument("decisions", nargs="*", help="qc-decisions exports (default: every "
                    "qc-decisions-*.json in the pack — the QC export + commons-candidates.py's)")
    ap.add_argument("--apply", action="store_true", help="convert images + write gallery.json")
    ap.add_argument("-j", "--jobs", type=int, default=8, help="parallel conversions")
    args = ap.parse_args()

    files_in = args.decisions or sorted(PACK.glob("qc-decisions-*.json"))
    rows = [r for f in files_in for r in paths.read_json(f)["decisions"]]
    radicals, files, refused, unreadable, dups = {}, {}, [], [], 0
    for d in rows:
        if d.get("decision") not in TIERS:
            continue
        lic = normalise_licence(d.get("license"))
        if not licence_ok(lic):
            refused.append(d)
            continue
        src = PACK / d["path"]
        fmt = sniff(src)
        if not fmt:
            unreadable.append(d)
            continue
        hid = hashlib.sha1(src.read_bytes()).hexdigest()[:12]
        name = hid + (".svg" if fmt == "svg" else ".webp")
        files.setdefault(name, (src, fmt))
        r = radicals.setdefault(d["num"], {
            "num": d["num"], "glyph": d.get("glyph", ""), "slug": d.get("slug", ""),
            "meaning": d.get("kmean", ""), "keyword": d.get("keyword", ""), "images": []})
        seen = next((im for im in r["images"] if im["id"] == hid), None)
        if seen:   # byte-identical twin in the same radical: keep the stronger tier
            dups += 1
            if TIERS.index(d["decision"]) < TIERS.index(seen["tier"]):
                seen["tier"] = d["decision"]
            continue
        r["images"].append({
            "id": hid, "file": f"img/{name}", "tier": d["decision"], "title": d.get("title", ""),
            "credit": d.get("credit", ""), "license": lic, "source": d.get("source", ""),
            "note": d.get("notes", "")})
    for r in radicals.values():
        r["images"].sort(key=lambda im: TIERS.index(im["tier"]))   # stable: pack order within a tier

    n = sum(len(r["images"]) for r in radicals.values())
    tally = {t: sum(im["tier"] == t for r in radicals.values() for im in r["images"]) for t in TIERS}
    print(f"{n} images ({' · '.join(f'{k} {v}' for k, v in tally.items())}) across {len(radicals)} radicals"
          f" · {len(files)} files · {dups} in-radical duplicates collapsed")
    for d in refused:
        print(f"  ✗ refused licence: {d['num']} {d['file']} [{d['decision']}] {d.get('license')!r}", file=sys.stderr)
    for d in unreadable:
        print(f"  ✗ unreadable bytes: {d['num']} {d['file']}", file=sys.stderr)
    if not args.apply:
        print("(dry-run — re-run with --apply)")
        return 0

    if not shutil.which("convert"):
        raise SystemExit("ImageMagick `convert` not found — sudo apt install imagemagick")
    img = OUT / "img"
    img.mkdir(parents=True, exist_ok=True)
    todo = [(s, f, img / name) for name, (s, f) in files.items() if not (img / name).exists()]
    print(f"converting {len(todo)} new file(s) ({len(files) - len(todo)} already done)…", flush=True)
    with ThreadPoolExecutor(args.jobs) as ex:
        for i, _ in enumerate(ex.map(lambda t: convert(*t), todo), 1):
            if i % 250 == 0:
                print(f"  {i}/{len(todo)}", flush=True)
    paths.write_json(OUT / "gallery.json",
                     {"radicals": [radicals[k] for k in sorted(radicals)]})
    paths.write_json(PACK / "import-map.json",
                     {name: str(src.relative_to(PACK)) for name, (src, _) in sorted(files.items())})
    print(f"wrote {OUT / 'gallery.json'} + {len(files)} files in {img}")
    return 1 if (refused or unreadable) else 0


if __name__ == "__main__":
    sys.exit(main())

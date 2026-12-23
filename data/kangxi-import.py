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
    python3 data/kangxi-import.py --twins [--apply]     # only drop same-source twins from
                                                        # the gallery.json as it stands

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


def collect(rows):
    """The gallery's radicals from the pack's decision rows, plus the files to convert,
    the rows refused (licence) or unreadable, and how many in-radical twins collapsed."""
    radicals, files, refused, unreadable, dups = {}, {}, [], [], 0
    # The radical's glyph comes from data/kangxi.json, not the pack: contributors typed
    # some as the full character (采 for 釆, 虎 for 虍, 靑 for 青).
    glyphs = {k["num"]: k["glyph"] for k in paths.read_json(paths.DATA / "kangxi.json")["radicals"]}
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
        r = radicals.setdefault(d["num"], {
            "num": d["num"], "glyph": glyphs.get(d["num"], d.get("glyph", "")), "slug": d.get("slug", ""),
            "meaning": d.get("kmean", ""), "keyword": d.get("keyword", ""), "images": []})
        entry = {
            "id": hid, "file": f"img/{name}", "tier": d["decision"], "title": d.get("title", ""),
            "credit": d.get("credit", ""), "license": lic, "source": d.get("source", ""),
            "note": d.get("notes", "")}
        # A twin in the same radical: the same bytes, or the same source fetched twice at
        # different sizes (other bytes, same imaging.source_key). One stays: the copy with
        # the stronger tier, the first one on a tie. (The gallery lists the stronger tier
        # first, so on gallery.json this is "the first of each source" — see --twins.)
        key = imaging.source_key(d.get("source", ""))
        at = next((i for i, im in enumerate(r["images"]) if im["id"] == hid
                   or (key and imaging.source_key(im["source"]) == key)), None)
        if at is not None:
            dups += 1
            if TIERS.index(d["decision"]) < TIERS.index(r["images"][at]["tier"]):
                if r["images"][at]["id"] == hid:
                    r["images"][at]["tier"] = d["decision"]
                else:
                    r["images"][at] = entry
                    files.setdefault(name, (src, fmt))
            continue
        files.setdefault(name, (src, fmt))
        r["images"].append(entry)
    for r in radicals.values():
        r["images"].sort(key=lambda im: TIERS.index(im["tier"]))   # stable: pack order within a tier
    return radicals, files, refused, unreadable, dups


def drop_twins(apply):
    """collect()'s twin rule on gallery.json as it stands, for a gallery that has drifted
    from what a full re-import would write (hand-kept meanings, per-radical additions).
    Within a radical the first image of each source stays: the gallery lists the
    stronger tier first, so that is the copy a re-import keeps too."""
    path = OUT / "gallery.json"
    doc = paths.read_json(path)
    dropped = 0
    for r in doc["radicals"]:
        keys, kept = set(), []
        for im in r["images"]:
            key = imaging.source_key(im.get("source", ""))
            if key and key in keys:
                dropped += 1
                print(f"  - {r['num']} {r['glyph']} {im['id']} [{im['tier']}] {im['title'][:60]}")
                continue
            keys.add(key)
            kept.append(im)
        r["images"] = kept
    print(f"{dropped} same-source twin(s)" + ("" if apply else " (dry-run: --apply writes)"))
    if apply and dropped:
        paths.write_json(path, doc)
    return 0


def convert_all(files, jobs):
    """Convert the (src, fmt) files not yet in draft/kangxi/img/."""
    if not shutil.which("convert"):
        raise SystemExit("ImageMagick `convert` not found — sudo apt install imagemagick")
    img = OUT / "img"
    img.mkdir(parents=True, exist_ok=True)
    todo = [(s, f, img / name) for name, (s, f) in files.items() if not (img / name).exists()]
    print(f"converting {len(todo)} new file(s) ({len(files) - len(todo)} already done)…", flush=True)
    with ThreadPoolExecutor(jobs) as ex:
        for i, _ in enumerate(ex.map(lambda t: convert(*t), todo), 1):
            if i % 250 == 0:
                print(f"  {i}/{len(todo)}", flush=True)


def add_new(radicals, files, refused, unreadable, args):
    """--add: merge collect()'s radicals into gallery.json without removing anything.
    An image matches one already there by id or by source (imaging.source_key); a match
    keeps its id (notes.json points at it) and only moves up to a stronger tier."""
    path = OUT / "gallery.json"
    doc = paths.read_json(path)
    have = {r["num"]: r for r in doc["radicals"]}
    added, raised, used = 0, 0, {}
    for n in sorted(radicals):
        new = radicals[n]
        r = have.get(n)
        if r is None:
            r = have[n] = dict(new, images=[])
            doc["radicals"].append(r)
        for im in new["images"]:
            key = imaging.source_key(im["source"])
            old = next((o for o in r["images"] if o["id"] == im["id"]
                        or (key and imaging.source_key(o.get("source", "")) == key)), None)
            if old is None:
                r["images"].append(im)
                used[im["file"][4:]] = files[im["file"][4:]]
                added += 1
                print(f"  + {n} {r['glyph']} {im['id']} [{im['tier']}] {im['title'][:60]}")
            elif TIERS.index(im["tier"]) < TIERS.index(old["tier"]):
                print(f"  ↑ {n} {r['glyph']} {old['id']} {old['tier']} → {im['tier']} {old['title'][:50]}")
                old["tier"] = im["tier"]
                raised += 1
        r["images"].sort(key=lambda im: TIERS.index(im["tier"]))
    doc["radicals"].sort(key=lambda r: r["num"])
    for d in refused:
        print(f"  ✗ refused licence: {d['num']} {d['file']} [{d['decision']}] {d.get('license')!r}", file=sys.stderr)
    for d in unreadable:
        print(f"  ✗ unreadable bytes: {d['num']} {d['file']}", file=sys.stderr)
    print(f"{added} added · {raised} raised to a stronger tier · nothing removed")
    if not args.apply:
        print("(dry-run — re-run with --apply)")
        return 0
    convert_all(used, args.jobs)
    paths.write_json(path, doc)
    imap = PACK / "import-map.json"
    m = paths.read_json(imap) if imap.exists() else {}
    m.update({name: str(src.relative_to(PACK)) for name, (src, _) in used.items()})
    paths.write_json(imap, dict(sorted(m.items())))
    print(f"wrote {path} + {len(used)} files")
    return 1 if (refused or unreadable) else 0


def main():
    ap = argparse.ArgumentParser(description="Bulk-import the Kangxi pack into draft/kangxi/.")
    ap.add_argument("decisions", nargs="*", help="qc-decisions exports (default: every "
                    "qc-decisions-*.json in the pack — the QC export + commons-candidates.py's)")
    ap.add_argument("--apply", action="store_true", help="convert images + write gallery.json")
    ap.add_argument("-j", "--jobs", type=int, default=8, help="parallel conversions")
    ap.add_argument("--twins", action="store_true", help="drop same-source twins from the "
                    "committed gallery.json in place, leaving everything else as it is")
    ap.add_argument("--add", metavar="FROM-TO", help="additive: only these radicals, and only "
                    "images the committed gallery.json lacks (a twin already there keeps its id and "
                    "takes the stronger tier); nothing is removed, so hand edits and notes ids survive")
    args = ap.parse_args()
    if args.twins:
        return drop_twins(args.apply)

    files_in = args.decisions or sorted(PACK.glob("qc-decisions-*.json"))
    rows = [r for f in files_in for r in paths.read_json(f)["decisions"]]
    if args.add:
        lo, _, hi = args.add.partition("-")
        lo, hi = int(lo), int(hi or lo)
        rows = [r for r in rows if lo <= r["num"] <= hi]
    radicals, files, refused, unreadable, dups = collect(rows)
    if args.add:
        return add_new(radicals, files, refused, unreadable, args)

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

    convert_all(files, args.jobs)
    img = OUT / "img"
    paths.write_json(OUT / "gallery.json",
                     {"radicals": [radicals[k] for k in sorted(radicals)]})
    paths.write_json(PACK / "import-map.json",
                     {name: str(src.relative_to(PACK)) for name, (src, _) in sorted(files.items())})
    print(f"wrote {OUT / 'gallery.json'} + {len(files)} files in {img}")
    return 1 if (refused or unreadable) else 0


if __name__ == "__main__":
    sys.exit(main())

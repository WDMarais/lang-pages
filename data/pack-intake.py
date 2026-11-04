#!/usr/bin/env python3
"""Add a contributor's /author/ export to the QC pack, so qc-viewer can review it.

An export is metadata only ({slug: {label, images:[…]}}, no bytes), and a contributor
often re-exports everything they've ever linked. This keeps only what the pack hasn't
seen, and files it the way qc-viewer reads a pack: one JSON per contributor batch in
the radical's `<num> <slug>/` folder, the bytes in its `images/`.

  - an image whose `source` is already anywhere in the pack (any contributor, any
    decision) is dropped, as is a repeat within the export (`dogs` = `dog`);
  - a licence that fails the rule (PD / CC0 / CC BY / CC BY-SA) is refused and listed;
  - a slug with no pack folder is listed, not guessed;
  - the batch gets its own contributor tag (default `<contributor>-<YYYY-MM>`), so the
    viewer's contributor filter shows just the new images. Files are renamed
    `<slug>-<tag>-NN.<ext>`, so they can't collide with an earlier batch's.

    python3 data/pack-intake.py EXPORT.json               # plan only
    python3 data/pack-intake.py EXPORT.json --apply       # write JSONs + fetch bytes
    python3 data/pack-intake.py EXPORT.json --tag lmar-2026-11 --apply

Then `python3 data/qc-viewer.py` and open the viewer, filtered to the tag.
Re-running is safe: images already filed under the tag count as seen.
"""
import argparse
import datetime
import glob
import importlib.util
import json
import os
import pathlib
import re
import sys

import paths

PACK = paths.DATA / ".cache" / "qc" / "kangxi_radical_imagery"


def _load(name, file):
    spec = importlib.util.spec_from_file_location(name, paths.DATA / file)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


qcv = _load("qc_viewer", "qc-viewer.py")
fri = _load("fetch_referent_images", "fetch-referent-images.py")


def pack_index(pack):
    """(slug → folder, every source URL already in the pack)."""
    folders, seen = {}, set()
    for d in glob.glob(os.path.join(pack, "*", "")):
        name = os.path.basename(d.rstrip("/"))
        if not name[:1].isdigit() or " " not in name:
            continue
        folders.setdefault(name.split(" ", 1)[1], pathlib.Path(d))
        for jf in glob.glob(os.path.join(d, "*.json")):
            if jf.endswith("-meta.json"):
                continue
            for key, entry in json.load(open(jf, encoding="utf-8")).items():
                if key.startswith("_") or not isinstance(entry, dict):
                    continue
                seen |= {im.get("source") for im in entry.get("images", []) if im.get("source")}
    return folders, seen


def plan(export, folders, seen, tag):
    """{slug: [image…]} to file, plus the refused / unmapped / duplicate tallies."""
    keep, refused, unmapped, dup = {}, [], {}, 0
    batch_seen = set()
    for slug, entry in export.items():
        if slug.startswith("_") or not isinstance(entry, dict):
            continue
        for im in entry.get("images", []):
            src = im.get("source")
            if src in seen or src in batch_seen:
                dup += 1
                continue
            batch_seen.add(src)
            lic, _ = qcv.derive_license(im)
            if not qcv.licence_ok(lic):
                refused.append((slug, im.get("title") or im.get("file"), lic))
                continue
            if slug not in folders:
                unmapped[slug] = unmapped.get(slug, 0) + 1
                continue
            keep.setdefault(slug, []).append(im)
    for slug, ims in keep.items():
        for i, im in enumerate(ims, 1):
            ext = os.path.splitext(im.get("file") or "")[1].lower() or ".jpg"
            im["_orig_file"], im["file"] = im.get("file"), f"{slug}-{tag}-{i:02d}{ext}"
    return keep, refused, unmapped, dup


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("export", help="the /author/ export JSON")
    ap.add_argument("--pack", default=str(PACK), help="QC pack dir (folder per radical)")
    ap.add_argument("--tag", default="", help="contributor tag for this batch "
                                              "(default <contributor>-<YYYY-MM>)")
    ap.add_argument("--apply", action="store_true", help="write the JSONs and fetch the bytes")
    args = ap.parse_args(argv)

    export = paths.read_json(args.export)
    who = export.get("_contributor") or "unattributed"
    tag = args.tag or f"{who}-{datetime.date.today():%Y-%m}"
    if not re.fullmatch(r"[a-z0-9-]+", tag):
        raise SystemExit(f"tag {tag!r} must be lower-case letters, digits and hyphens")
    folders, seen = pack_index(args.pack)
    keep, refused, unmapped, dup = plan(export, folders, seen, tag)

    total = sum(len(v) for v in keep.values())
    print(f"{args.export}: contributor {who} → batch tag {tag}")
    print(f"  {dup} already in the pack (or repeated in the export), skipped")
    for slug, ims in sorted(keep.items(), key=lambda kv: int(folders[kv[0]].name.split()[0])):
        print(f"  NEW  {folders[slug].name:<22} {len(ims):>3}")
    print(f"  {total} new image(s) over {len(keep)} radical(s)")
    for slug, title, lic in refused:
        print(f"  REFUSED  {slug}: {title}  [{lic or 'no licence'}]")
    for slug, n in unmapped.items():
        print(f"  NO FOLDER  {slug} ({n} image(s)) — not filed")
    if not args.apply:
        print("plan only — re-run with --apply to write and fetch")
        return 0

    failed = 0
    for slug, ims in keep.items():
        folder = folders[slug]
        label = export[slug].get("label", slug)
        entry = {"_contributor": tag,
                 slug: {"label": label,
                        "images": [{k: v for k, v in im.items() if k != "_orig_file"}
                                   for im in ims]}}
        jf = folder / f"{slug}-{tag}.json"
        if jf.exists():   # a re-run: keep what was filed, add only the newly unseen
            old = paths.read_json(jf)
            have = {im["file"] for im in old[slug]["images"]}
            entry[slug]["images"] = old[slug]["images"] + [
                im for im in entry[slug]["images"] if im["file"] not in have]
        jf.write_text(json.dumps(entry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        failed |= fri.main([str(jf), "--dest", str(folder / "images")])
    print(f"\n==> filed {total} image(s) under {tag}. Next: python3 data/qc-viewer.py")
    return failed


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

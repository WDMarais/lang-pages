#!/usr/bin/env python3
"""Audit the shipped referent images for one file shipped twice, and the store
(shared/referents/, not in git) against data/referents.json: a listed file missing on
disk is an error, an unlisted file on disk a note.

Across ALL of data/referents.json (not per fold run), every pair of images is checked
for the same source (imaging.source_key — so `Sheep,_Lake` and `Sheep%2C_Lake` are
one file) and identical bytes. Those are errors. The perceptual hash is a fold-time
check only (referents-from-qc.py, overridable per row): over the whole store it mostly
matches look-alike colour layouts (a sparrow on a grey rail vs a pig's snout). A repeat
author inside one referent is listed for a spot-check only: one photographer often
has several good, different shots.

    python3 data/referent-dupes.py

Exit: 0 clean · 1 duplicates or missing files.
"""
import hashlib
import itertools
import json
import sys
from collections import defaultdict

import imaging
import paths

REFDIR = paths.ROOT / "shared" / "referents"


def main():
    referents = json.load(open(paths.DATA / "referents.json", encoding="utf-8"))
    listed = [(slug, im) for slug, e in referents.items() for im in e.get("images", [])]
    # The bytes aren't in git (deploy.sh rsyncs them), so nothing else ties the store
    # to referents.json: a listed file missing here would 404 on the site.
    missing = [im["file"] for _, im in listed if not (REFDIR / im["file"]).exists()]
    unlisted = sorted({f.name for f in REFDIR.iterdir()} - {im["file"] for _, im in listed})
    images = [(slug, im) for slug, im in listed if (REFDIR / im["file"]).exists()]
    digests = [hashlib.sha256((REFDIR / im["file"]).read_bytes()).hexdigest() for _, im in images]

    dupes = []
    for (i, (_, a)), (j, (_, b)) in itertools.combinations(enumerate(images), 2):
        why = []
        if a.get("source") and imaging.source_key(a["source"]) == imaging.source_key(b.get("source", "")):
            why.append("same source")
        if digests[i] == digests[j]:
            why.append("identical bytes")
        if why:
            dupes.append((a["file"], b["file"], ", ".join(why)))

    authors = defaultdict(list)
    for slug, im in images:
        if im.get("credit"):
            authors[(slug, im["credit"])].append(im["file"])
    repeats = {k: v for k, v in authors.items() if len(v) > 1}

    print(f"{len(images)} images in {len(referents)} referents · {len(dupes)} duplicate pair(s)")
    for a, b, why in dupes:
        print(f"  ✗ {a} = {b}  [{why}]")
    for f in missing:
        print(f"  ✗ {f}: listed in referents.json, not in {REFDIR.relative_to(paths.ROOT)}/")
    for f in unlisted:
        print(f"  · {f}: on disk, not in referents.json (would ship unused)")
    if repeats:
        print(f"\n· same author more than once in a referent — spot-check ({len(repeats)}):")
        for (slug, credit), files in sorted(repeats.items()):
            print(f"    r:{slug} · {credit}: {' '.join(files)}")
    return 1 if dupes or missing else 0


if __name__ == "__main__":
    sys.exit(main())

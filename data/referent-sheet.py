#!/usr/bin/env python3
"""Contact sheet of referent photos, for drafting their sentences (data/captions.py).

    python3 data/referent-sheet.py ant spider snail          # each key's lead (images[0])
    python3 data/referent-sheet.py --page chong 1-24         # a page's keys, by position
    python3 data/referent-sheet.py ant --all                 # every photo of the keys

Prints one line per photo (n, key, file, sentence ids if any) and writes a numbered
sheet to data/.cache/referent-sheets/<name>.jpg (git-ignored); labels match the listing.
Clips (*.svg) are listed but left off the sheet. Needs ImageMagick (`montage`).
"""
import argparse
import subprocess

import paths
from paths import DATA, read_json

OUT = DATA / ".cache" / "referent-sheets"
PICS = paths.ROOT / "shared" / "referents"


def span(spec, n):
    if not spec:
        return range(n)
    a, _, b = spec.partition("-")
    return range(int(a) - 1, int(b or a))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("keys", nargs="*")
    ap.add_argument("--page", help="take keys from <page>/sections.json; keys arg = a 1-based range")
    ap.add_argument("--all", action="store_true", help="every photo, not just the lead")
    a = ap.parse_args()
    refs = read_json(DATA / "referents.json")
    if a.page:
        page = read_json(paths.ROOT / a.page / "sections.json")
        allkeys = [it["key"] for s in page["sections"] for it in s["items"]]
        rng = span(a.keys[0] if a.keys else "", len(allkeys))
        keys, start = [allkeys[i] for i in rng], rng.start   # numbered by page position
        name = f"{a.page}-{a.keys[0] if a.keys else 'all'}"
    else:
        keys, name, start = a.keys, "-".join(a.keys)[:60], 0
    tiles, n = [], start
    for k in keys:
        ims = (refs.get(k) or {}).get("images", [])
        if not ims:
            print(f"   -  {k}: no photos")
            continue
        for im in ims if a.all else ims[:1]:
            n += 1
            sent = ",".join(im.get("sentence", [])) or "-"
            print(f"{n:4}  {k:16} {im['file']:34} {sent}")
            if not im["file"].endswith(".svg"):
                tiles += ["-label", f"{n} {k}", str(PICS / im["file"])]
    if not tiles:
        return
    OUT.mkdir(parents=True, exist_ok=True)
    out = OUT / f"{name}.jpg"
    subprocess.run(["montage", *tiles, "-tile", "6x", "-geometry", "300x300+4+4",
                    "-pointsize", "20", str(out)], check=True)
    print(out)


if __name__ == "__main__":
    main()

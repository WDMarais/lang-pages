#!/usr/bin/env python3
"""Re-file referent photos from one referent to another.

A photo kept under the wrong referent (a Kangxi pick filed under the modern gloss:
干's shields under r:dry, 歹's skulls under r:death) moves to the right one: its
entry leaves FROM in data/referents.json and joins TO, and its file in
shared/referents/ is renamed to TO's numbering. Both referents' files are then
renumbered 01, 02 … so no gaps are left. FROM is dropped when it ends up empty.

  python3 data/refile-images.py dry shield --files dry-02 dry-03   # plan only
  python3 data/refile-images.py death bone-remains --apply         # all of death's photos
  python3 data/refile-images.py bitter pungent --label "pungent" --apply

Then python3 data/build.py.
"""
import argparse
import json
import sys

import paths

REFS = paths.DATA / "referents.json"
IMG = paths.ROOT / "shared" / "referents"


def stem(f):
    return f.rsplit(".", 1)[0]


def renumber(slug, images):
    """[(old file, entry)] with each entry's file set to slug-NN.ext, in order. A drawn
    clip (data/clips.py: <slug>-clip.svg) keeps its name: clips.py owns it."""
    out, i = [], 0
    for im in images:
        if im["file"].endswith("-clip.svg"):
            out.append((im["file"], im))
            continue
        i += 1
        ext = im["file"].rsplit(".", 1)[1]
        out.append((im["file"], {**im, "file": f"{slug}-{i:02d}.{ext}"}))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("--files", nargs="+", help="file stems to move (default: all of SRC's)")
    ap.add_argument("--label", help="label for DST when it is new (default: slug with spaces)")
    ap.add_argument("--apply", action="store_true", help="write referents.json and rename files")
    a = ap.parse_args()

    refs = json.loads(REFS.read_text())
    if a.src not in refs:
        sys.exit(f"no referent {a.src!r} in {REFS.name}")
    src = refs[a.src].get("images", [])
    want = set(a.files) if a.files else {stem(im["file"]) for im in src}
    unknown = want - {stem(im["file"]) for im in src}
    if unknown:
        sys.exit(f"not under {a.src}: {', '.join(sorted(unknown))}")
    moving = [im for im in src if stem(im["file"]) in want]
    staying = [im for im in src if stem(im["file"]) not in want]
    dst = refs.get(a.dst, {"label": a.label or a.dst.replace("-", " "), "images": []})

    renames = renumber(a.dst, dst["images"] + moving) + renumber(a.src, staying)
    for old, im in renames:
        if old != im["file"]:
            print(f"  {old} → {im['file']}")
    print(f"{a.src}: {len(src)} → {len(staying)}; {a.dst}: {len(dst['images'])} → {len(dst['images']) + len(moving)}"
          + ("" if a.dst in refs else f" (new, label {dst['label']!r})"))
    if not a.apply:
        print("plan only; re-run with --apply")
        return

    # Two passes through temporary names, so a rename never lands on a file still to move.
    moves = [(IMG / old, IMG / im["file"]) for old, im in renames if old != im["file"]]
    for old, new in moves:
        old.rename(old.with_name(new.name + ".refile"))
    for _, new in moves:
        new.with_name(new.name + ".refile").rename(new)

    n = len(dst["images"]) + len(moving)
    dst["images"] = [im for _, im in renames[:n]]
    refs[a.dst] = dst
    if staying:
        refs[a.src]["images"] = [im for _, im in renames[n:]]
    else:
        del refs[a.src]
    REFS.write_text(json.dumps(dict(sorted(refs.items())), ensure_ascii=False, indent=2) + "\n")
    print(f"wrote {REFS.name}; now python3 data/build.py")


if __name__ == "__main__":
    main()

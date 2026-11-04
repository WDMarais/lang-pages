#!/usr/bin/env python3
"""Fold draft Kangxi picks into the referent image store, in one command.

Wraps the three-step fold: referents-from-draft.py (picks → decision rows) →
referents-from-qc.py (licence guard, dedupe, WebP, referents.json) → build.py.
Every keep is folded unless --total caps it (the keeps left out are named). Then
the ★ lead from draft/kangxi/notes.json becomes its referent's FIRST image — the one
that stands alone for it (graph node, 义 bay) — even when it was folded in an earlier
batch behind other images.

    python3 data/fold.py 25 131 186            # dry-run: the fold plan, nothing written
    python3 data/fold.py 25 131 186 --apply    # fold, put ★ first, build
    python3 data/fold.py 103 --as bolt-of-cloth --apply   # a modern-sense set, not 疋's foot

Exit: 0 · 1 a radical is not in the gallery, or the fold needs attention
(unresolved referent / refused licence — referents-from-qc.py says which).
"""
import argparse
import importlib.util
import json
import os
import subprocess
import sys
import tempfile

import imaging
import paths

REFS = paths.DATA / "referents.json"


def draft_module():
    """referents-from-draft.py, for its rows (hyphenated filename)."""
    spec = importlib.util.spec_from_file_location("draft", paths.DATA / "referents-from-draft.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def stars(draft, nums, referent=None):
    """(num, glyph, referent slug, ★ source key) for each radical in `nums` with a ★."""
    gallery = {r["num"]: r for r in paths.read_json(draft.DRAFT / "gallery.json")["radicals"]}
    notes = paths.read_json(draft.DRAFT / "notes.json").get("radicals", {})
    d2g = draft.fold_module().denotes_by_glyph()
    out = []
    for n in nums:
        rad, rn = gallery[n], notes.get(str(n), {})
        im = next((im for im in rad["images"] if im["id"] == rn.get("lead")), None)
        if im and rn.get("ceiling") != "sentence" and draft.lead_ok(draft.tier(im, rn), ""):
            rid = f"r:{referent}" if referent else d2g.get(rad["glyph"], f"r:{rad['slug']}")
            out.append((n, rad["glyph"], rid[2:], imaging.source_key(im["source"])))
    return out


def star_first(starred, apply):
    """Move each ★ to the front of its referent's images; report what moved (or would)."""
    referents = paths.read_json(REFS)
    moved = 0
    for n, glyph, slug, key in starred:
        imgs = referents.get(slug, {}).get("images", [])
        at = next((i for i, im in enumerate(imgs) if imaging.source_key(im.get("source", "")) == key), None)
        if at is None:
            if apply:
                print(f"  ⚠ {n} {glyph}: ★ is not in r:{slug} (skipped by the fold?) — not reordered",
                      file=sys.stderr)
            else:
                print(f"  {n} {glyph}: ★ → first of r:{slug} once folded")
        elif at:
            print(f"  {n} {glyph}: ★ {imgs[at]['file']} → first of r:{slug} (was #{at + 1})")
            imgs.insert(0, imgs.pop(at))
            moved += 1
        else:
            print(f"  {n} {glyph}: ★ already first of r:{slug}")
    if apply and moved:
        paths.write_json(REFS, referents)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("nums", nargs="+", type=int, help="Kangxi radical numbers")
    ap.add_argument("--total", type=int, help="cap: images per referent, existing included (default: every keep)")
    ap.add_argument("--apply", action="store_true", help="write the fold and build (default: dry-run)")
    ap.add_argument("--as", dest="referent", metavar="SLUG",
                    help="fold into this referent instead of the glyph's (one radical only)")
    ap.add_argument("--no-audio", action="store_true", help="pass --no-audio to build.py")
    args = ap.parse_args()

    if args.referent and len(args.nums) != 1:
        ap.error("--as takes exactly one radical")
    draft = draft_module()
    rows = draft.draft_rows(args.nums, args.total, args.referent)
    if rows is None:
        return 1
    with tempfile.NamedTemporaryFile("w", suffix=".json", encoding="utf-8", delete=False) as f:
        json.dump({"decisions": rows}, f, ensure_ascii=False, indent=2)
    qc = [sys.executable, str(paths.DATA / "referents-from-qc.py"), f.name, "--pack", "draft/kangxi"]
    # A non-zero fold still wrote every row it could resolve, so reorder and build regardless.
    rc = subprocess.run(qc + (["--apply"] if args.apply else []), cwd=paths.ROOT).returncode
    os.unlink(f.name)
    print("\n★ leads:")
    star_first(stars(draft, args.nums, args.referent), args.apply)
    if not args.apply:
        return rc
    build = [sys.executable, str(paths.DATA / "build.py")] + (["--no-audio"] if args.no_audio else [])
    return subprocess.run(build, cwd=paths.ROOT).returncode or rc


if __name__ == "__main__":
    sys.exit(main())

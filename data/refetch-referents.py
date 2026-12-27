#!/usr/bin/env python3
"""Rebuild shared/referents/ from data/referents.json: the recovery path for the image store.

shared/referents/ is not in git (only the laptop and the box hold it). referents.json
lists every file with its source, and a shipped photo is only the source normalised
(data/imaging.py: WebP, short edge <= 800 px, EXIF-rotated, metadata stripped), so a
lost file can be fetched again and normalised the same way. Our own clip art (empty
source, credit lang-pages) is not fetched: data/clips.py regenerates it.

    python3 data/refetch-referents.py                 # plan: which listed files are missing (offline)
    python3 data/refetch-referents.py --apply         # fetch + normalise the missing ones
    python3 data/refetch-referents.py --check 20      # refetch 20 present photos to a temp dir and
                                                      #   compare them with ours (dead links, drift)
    python3 data/refetch-referents.py --check 0 --host flickr   # ... every Flickr one
    python3 data/refetch-referents.py --apply --all --dest /tmp/x   # rebuild everything elsewhere

--only GLOB limits to matching file names. Fetching reuses fetch-referent-images.py's
resolving (Commons Special:FilePath at an 800 px short edge, a Flickr page's og:image
at the _b size), with a User-Agent carrying the site URL, or WIKIMEDIA_CONTACT if set
(Wikimedia's UA policy wants a contact; pass a personal one per command, never saved).
A photo can come back smaller than ours (Flickr's _b render is 1024 px on the long
edge); --check compares pictures by perceptual hash, not bytes.

Exit: 0 nothing missing / all fetched / all checks match; 1 otherwise.
"""
import argparse
import fnmatch
import importlib.util
import os
import pathlib
import random
import sys
import tempfile
import urllib.error
import urllib.parse

import imaging
import paths

REF_JSON = paths.ROOT / "data" / "referents.json"
REFDIR = paths.ROOT / "shared" / "referents"


def load(name):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"),
                                                  paths.ROOT / "data" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


fri = load("fetch-referent-images")


def site_url():
    conf = paths.ROOT / "scripts" / "site.conf"
    for line in conf.read_text(encoding="utf-8").splitlines() if conf.exists() else []:
        key, _, value = line.partition("=")
        if key.strip() == "DOMAIN" and value.strip().strip("\"'"):
            return "https://" + value.strip().strip("\"'")
    return ""


CONTACT = os.environ.get("WIKIMEDIA_CONTACT", "").strip() or site_url()
fri.UA = f"lang-pages-referents/0.1 (educational flashcards; {CONTACT})"


def entries(host=None, only=None):
    """(slug, image) for every listed image, filtered by source host and file glob."""
    for slug, im in fri.images_of(paths.read_json(REF_JSON)):
        name = (im.get("file") or "").strip()
        if only and not fnmatch.fnmatch(name, only):
            continue
        if host and host not in urllib.parse.urlsplit(im.get("source") or "").netloc:
            continue
        yield slug, im


def fetch_shipped(im, dest, tmp):
    """Fetch one image's source and write it to dest in shipped form. Returns a note."""
    kind, payload, note = fri.resolve(im)
    if kind in ("local", "manual"):
        raise ValueError(note)
    data = fri.fetch_first(fri.fetch_urls_for(kind, payload, imaging.SHORT_EDGE))
    raw = pathlib.Path(tmp) / ("raw" + (".svg" if data.lstrip()[:5] in (b"<?xml", b"<svg ") else ""))
    raw.write_bytes(data)
    part = dest.with_name(dest.name + ".part" + dest.suffix)
    imaging.to_shipped(str(raw), part)
    os.replace(part, dest)
    return f"{len(data) // 1024} KB source  [{note}]"


def plan_and_apply(args):
    dest_dir = pathlib.Path(args.dest)
    missing, clips, unsafe = [], [], []
    present = 0
    for slug, im in entries(args.host, args.only):
        name = (im.get("file") or "").strip()
        if not fri.safe_name(name):
            unsafe.append(f"{slug}/{name or '<no file>'}")
        elif (dest_dir / name).exists() and not args.all:
            present += 1
        elif not (im.get("source") or "").strip():
            clips.append(name)
        else:
            missing.append((slug, im))
    print(f"==> {present} present, {len(missing)} to fetch, {len(clips)} own clip(s) to "
          f"regenerate  -> {dest_dir}")
    if clips:
        print(f"    clips: run python3 data/clips.py ({', '.join(clips[:5])}"
              f"{' ...' if len(clips) > 5 else ''})")
    for tag in unsafe:
        print(f"    unsafe or empty file name: {tag}")
    if not args.apply:
        for slug, im in missing[:40]:
            print(f"    would fetch {im['file']}  <- {im.get('source')}")
        if len(missing) > 40:
            print(f"    ... and {len(missing) - 40} more")
        return 1 if missing or unsafe else 0
    dest_dir.mkdir(parents=True, exist_ok=True)
    failed = []
    with tempfile.TemporaryDirectory() as tmp:
        for i, (slug, im) in enumerate(missing, 1):
            try:
                print(f"[{i}/{len(missing)}] {im['file']}  {fetch_shipped(im, dest_dir / im['file'], tmp)}")
            except (urllib.error.URLError, ValueError, OSError, KeyError) as e:
                failed.append((im["file"], im.get("source"), f"{type(e).__name__}: {e}"))
    report(failed, "failed")
    if not failed and missing and dest_dir.resolve() == REFDIR.resolve():
        print("==> next: python3 data/referent-dupes.py")
    return 1 if failed or unsafe else 0


def check(args):
    """Refetch present photos to a temp dir; compare each with ours by perceptual hash."""
    pool = [(s, im) for s, im in entries(args.host, args.only)
            if (im.get("source") or "").strip() and (REFDIR / im.get("file", "")).exists()
            and imaging.shipped_ext(im["file"]) not in imaging.VECTOR]
    sample = pool if args.check == 0 else random.Random(args.seed).sample(pool, min(args.check, len(pool)))
    dead, drift = [], []
    with tempfile.TemporaryDirectory() as tmp:
        for i, (slug, im) in enumerate(sample, 1):
            out = pathlib.Path(tmp) / im["file"]
            try:
                fetch_shipped(im, out, tmp)
            except (urllib.error.URLError, ValueError, OSError, KeyError) as e:
                dead.append((im["file"], im.get("source"), f"{type(e).__name__}: {e}"))
                print(f"[{i}/{len(sample)}] {im['file']}  DEAD")
                continue
            a, b = imaging.phash(REFDIR / im["file"]), imaging.phash(out)
            d = imaging.phash_distance(a, b) if a and b else float("inf")
            ok = d <= imaging.NEAR_DUP
            print(f"[{i}/{len(sample)}] {im['file']}  phash {d:.1f} {'ok' if ok else 'DIFFERENT'}")
            if not ok:
                drift.append((im["file"], im.get("source"), f"phash distance {d:.1f}"))
    print(f"==> checked {len(sample)} of {len(pool)} present photos: "
          f"{len(sample) - len(dead) - len(drift)} match, {len(dead)} dead, {len(drift)} different")
    report(dead, "dead (keep our copy: it is the only one)")
    report(drift, "different from ours")
    return 1 if dead or drift else 0


def report(rows, what):
    if rows:
        print(f"==> {len(rows)} {what}:")
        for name, src, why in rows:
            print(f"    {name}  {src}  ({why})")


def main(argv):
    ap = argparse.ArgumentParser(description="Rebuild shared/referents/ from data/referents.json.")
    ap.add_argument("--apply", action="store_true", help="fetch (default: plan only, offline)")
    ap.add_argument("--all", action="store_true", help="treat every listed photo as missing")
    ap.add_argument("--dest", default=str(REFDIR), metavar="DIR", help="where files land")
    ap.add_argument("--check", type=int, metavar="N",
                    help="refetch N present photos (0 = all) to a temp dir and compare")
    ap.add_argument("--seed", type=int, default=None, help="sample seed for --check")
    ap.add_argument("--host", metavar="TEXT", help="only sources whose host contains TEXT (flickr, wikimedia)")
    ap.add_argument("--only", metavar="GLOB", help="only file names matching GLOB")
    args = ap.parse_args(argv)
    if (args.apply or args.check is not None) and not CONTACT:
        sys.exit("No contact for the User-Agent: set WIKIMEDIA_CONTACT (email or URL).")
    return check(args) if args.check is not None else plan_and_apply(args)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

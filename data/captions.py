#!/usr/bin/env python3
"""Set captions on referent photos in data/referents.json, from a batch file.

A caption is one short sentence about what the photo shows, per language: {cn, jp, en}.
On a Kangxi page it's the example sentence under the lead image, so it should be
literal about the picture and, where it reads naturally, use the glyph itself
(勹 → 毛线包着的自行车 / 毛糸で包まれた自転車). Each language gets its own natural
sentence, not a translation of the other. `en` is for the English toggle only.
Clip captions (data/clips.py CAPTIONS) are not set here: clips.py owns them.

    python3 data/captions.py batch.json            # plan: show what would change
    python3 data/captions.py batch.json --apply    # write referents.json

batch.json maps an image file name to its caption:
    {"lid-01.webp": {"cn": "一个锅盖", "jp": "鍋のふた", "en": "a pot lid"}, ...}

Refuses unknown files, clip files, and captions missing a language. Replacing an
existing caption is shown in the plan, so nothing is overwritten unseen.
"""
import sys

from paths import DATA, read_json, write_json

REFS = DATA / "referents.json"
LANGS = ("cn", "jp", "en")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 1:
        sys.exit(__doc__)
    batch, refs = read_json(args[0]), read_json(REFS)
    where = {im["file"]: im for e in refs.values() for im in e.get("images", [])}
    bad = []
    for f, cap in batch.items():
        if f not in where:
            bad.append(f"{f}: no such image in referents.json")
        elif "-clip" in f:
            bad.append(f"{f}: a clip; its caption lives in data/clips.py CAPTIONS")
        elif not isinstance(cap, dict) or any(not str(cap.get(k, "")).strip() for k in LANGS):
            bad.append(f"{f}: caption needs non-empty {', '.join(LANGS)}")
    if bad:
        sys.exit("captions: refused\n  " + "\n  ".join(bad))
    changed = 0
    for f, cap in batch.items():
        new = {k: cap[k].strip() for k in LANGS}
        old = where[f].get("caption")
        if old == new:
            continue
        changed += 1
        print(f"{f}\n  {'replace ' + str(old) if old else 'new'}\n  → {new['cn']} / {new['jp']} / {new['en']}")
        where[f]["caption"] = new
    if "--apply" in sys.argv:
        if changed:
            write_json(REFS, refs)
        print(f"wrote {changed} caption(s) to data/referents.json; now run python3 data/build.py --no-audio")
    else:
        print(f"{changed} caption(s) would change; re-run with --apply to write")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Give referent photos their sentences: records in data/sentences.json, and the
photo's `sentence` ids in data/referents.json (see sentences_io.py for the shape).

A photo's sentence is one short line per language about what the photo shows. On a
Kangxi page it's the example sentence under the photo, so it should be literal about
the picture and, where it reads naturally, use the glyph itself (勹 → 用毛线包起来的
自行车 / 毛糸で包まれた自転車). Each language gets its own natural sentence, not a
translation of the other. A photo that belongs to one language (a mainland market, a
Japanese shrine) gets only that language's sentence. `en` is for the English toggle. Clip captions
(data/clips.py CAPTIONS) stay inline: clips.py owns them.

    python3 data/captions.py batch.json            # plan: show what would change
    python3 data/captions.py batch.json --apply    # write both files
    python3 data/captions.py --migrate [--apply]   # move inline photo captions into sentences.json

batch.json maps an image file name to its sentences:
    {"lid-01.webp": {"cn": "一个锅盖", "jp": "鍋のふた", "en": "a pot lid"}, ...}

Records get ids <image stem>-<lang>. Refuses unknown files, clips, and a batch entry
with no en or with neither cn nor jp; a changed sentence is shown in the plan, so nothing is overwritten unseen.
New or changed text drops its old `seg`: run `uv run data/sentences.py` next.
"""
import sys

import sentences_io
from paths import DATA, read_json, write_json

REFS = DATA / "referents.json"


def is_clip(f):
    return "-clip" in f


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    refs = read_json(REFS)
    where = {im["file"]: im for e in refs.values() for im in e.get("images", [])}
    if "--migrate" in sys.argv:
        batch = {f: im["caption"] for f, im in where.items() if im.get("caption") and not is_clip(f)}
    elif len(args) == 1:
        batch = read_json(args[0])
    else:
        sys.exit(__doc__)
    bad = []
    for f, cap in batch.items():
        if f not in where:
            bad.append(f"{f}: no such image in referents.json")
        elif is_clip(f):
            bad.append(f"{f}: a clip; its caption lives in data/clips.py CAPTIONS")
        elif (not isinstance(cap, dict) or not str(cap.get("en", "")).strip()
              or not any(str(cap.get(k, "")).strip() for k in sentences_io.LANGS)):
            bad.append(f"{f}: needs en and at least one of {', '.join(sentences_io.LANGS)}")
    if bad:
        sys.exit("captions: refused\n  " + "\n  ".join(bad))

    store = sentences_io.load()
    order = list(store)                      # keep the file's order; new records append
    changed = 0
    for f, cap in batch.items():
        im, stem = where[f], f.rsplit(".", 1)[0]
        ref = {}
        for lang in (x for x in sentences_io.LANGS if str(cap.get(x, "")).strip()):
            sid = f"{stem}-{lang}"
            new = {"id": sid, "lang": lang, "text": cap[lang].strip(), "en": cap["en"].strip()}
            old = store.get(sid)
            if old and (old["text"], old.get("en")) == (new["text"], new["en"]):
                new = old                    # unchanged: keep its checked seg
            else:
                changed += 1
                print(f"{sid}: {'replace ' + old['text'] + ' → ' if old else ''}{new['text']}  ({new['en']})")
                if sid not in store:
                    order.append(sid)
            store[sid] = new
            ref[lang] = sid
        if im.get("sentence") != ref or "caption" in im:
            im["sentence"] = ref
            im.pop("caption", None)          # the sentence store is now the one copy
            changed += 1
    if "--apply" in sys.argv:
        if changed:
            write_json(sentences_io.PATH, {"_doc": "Sentences, one record per language; see data/sentences_io.py.",
                                           "sentences": [store[i] for i in order]})
            write_json(REFS, refs)
        print(f"{changed} change(s) written; now: uv run data/sentences.py, then python3 data/build.py --no-audio")
    else:
        print(f"{changed} change(s) would be made; re-run with --apply to write")


if __name__ == "__main__":
    main()

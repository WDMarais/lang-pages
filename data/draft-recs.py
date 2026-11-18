#!/usr/bin/env python3
"""Pre-fill the agent's tiering recommendations into the draft Kangxi notes.

The `candidate-tiering` run's recommendations, written as data instead of prose: a
batch file keyed by radical, images named by their #number on draft-sheet.py's sheet:

    {"11": {"lead": 8, "tiers": {"8": "keep", "10": "drop"}, "notes": {"10": "a pattern, no way in"},
            "why": "one line for the radical"}}

    python3 data/draft-recs.py batch.json            # plan: what would change
    python3 data/draft-recs.py batch.json --apply    # write draft/kangxi/notes.json + the recs log
    python3 data/draft-recs.py --merge               # take the owner's save, then --agree

--apply sets each tier, note and the ★ lead in notes.json, so the edit-mode page opens
showing the recommendation and the owner only overrides. It also appends the batch, with
#numbers resolved to image ids, to data/.cache/tiering-recs.json (local), so agreement
can be measured afterwards: `--agree` compares every recommendation there with
notes.json as it stands now (after the owner's save is merged with draft-notes.py).
--merge does both in one go: draft-notes.py show, then merge, then --agree.
"""
import argparse
import subprocess
import sys

import paths

DRAFT = paths.ROOT / "draft" / "kangxi"
NOTES = DRAFT / "notes.json"
LOG = paths.DATA / ".cache" / "tiering-recs.json"
TIERS = ("keep", "sentence", "pool", "drop")


def resolve(batch, gallery):
    """#numbers → image ids, per radical; refuses unknown numbers and tiers."""
    out = {}
    for num, rec in batch.items():
        ids = [im["id"] for im in gallery[int(num)]["images"]]
        def pick(i, ids=ids, num=num):
            if not 1 <= int(i) <= len(ids):
                sys.exit(f"{num}: no image #{i}")
            return ids[int(i) - 1]
        for t in rec.get("tiers", {}).values():
            if t not in TIERS:
                sys.exit(f"{num}: unknown tier {t!r}")
        out[num] = {"lead": pick(rec["lead"]) if rec.get("lead") else None,
                    "tiers": {pick(i): t for i, t in rec.get("tiers", {}).items()},
                    "notes": {pick(i): n for i, n in rec.get("notes", {}).items()},
                    "why": rec.get("why", "")}
    return out


def agree():
    log = paths.read_json(LOG) if LOG.exists() else {}
    gallery = {str(r["num"]): {im["id"]: im["tier"] for im in r["images"]}
               for r in paths.read_json(DRAFT / "gallery.json")["radicals"]}
    notes = paths.read_json(NOTES)["radicals"]
    same = total = 0
    for num, rec in log.items():
        n = notes.get(num) or {}
        now = {i: (n.get("images", {}).get(i, {}).get("tier") or t) for i, t in gallery[num].items()}
        diffs = [f"#{list(gallery[num]).index(i) + 1} {t}→{now[i]}" for i, t in rec["tiers"].items() if now[i] != t]
        lead_ok = rec["lead"] in (None, n.get("lead"))
        same += len(rec["tiers"]) - len(diffs)
        total += len(rec["tiers"])
        print(f"{num}: {len(rec['tiers']) - len(diffs)}/{len(rec['tiers'])} tiers"
              + ("" if lead_ok else " · lead changed") + (f"  ({', '.join(diffs)})" if diffs else ""))
    print(f"agreement: {same}/{total} tier calls" + (f" ({same / total:.0%})" if total else ""))
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("batch", nargs="?")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--agree", action="store_true", help="recommendations vs notes.json now")
    ap.add_argument("--merge", action="store_true", help="draft-notes.py show + merge, then --agree")
    args = ap.parse_args()
    if args.merge:
        notes_py = [sys.executable, str(paths.DATA / "draft-notes.py")]
        for action in ("show", "merge"):
            if subprocess.run([*notes_py, action]).returncode:
                return 1
        print()
        return agree()
    if args.agree:
        return agree()
    if not args.batch:
        ap.error("a batch file, --merge or --agree")
    gallery = {r["num"]: r for r in paths.read_json(DRAFT / "gallery.json")["radicals"]}
    recs = resolve(paths.read_json(args.batch), gallery)
    doc = paths.read_json(NOTES)
    for num, rec in recs.items():
        entry = doc["radicals"].setdefault(num, {})
        imgs = entry.setdefault("images", {})
        base = {im["id"]: im["tier"] for im in gallery[int(num)]["images"]}
        changed = 0
        for i, t in rec["tiers"].items():
            cur = imgs.get(i, {}).get("tier", base[i])
            if cur != t:
                changed += 1
            if t == base[i]:
                imgs.get(i, {}).pop("tier", None)
            else:
                imgs.setdefault(i, {})["tier"] = t
        for i, note in rec["notes"].items():
            old = imgs.setdefault(i, {}).get("note")
            if not old:
                imgs[i]["note"] = note
            elif note not in old:
                imgs[i]["note"] = f"{old} · {note}"
        for i in [i for i, a in imgs.items() if not a]:
            del imgs[i]
        if rec["lead"]:
            entry["lead"] = rec["lead"]
        print(f"{num} {gallery[int(num)]['glyph']}: {changed} tier change(s), {len(rec['notes'])} note(s)"
              + (f", ★ {rec['lead']}" if rec["lead"] else ""))
    if not args.apply:
        print("(plan only; --apply writes)")
        return 0
    paths.write_json(NOTES, doc)
    LOG.parent.mkdir(parents=True, exist_ok=True)
    log = paths.read_json(LOG) if LOG.exists() else {}
    log.update(recs)
    paths.write_json(LOG, log)
    print(f"wrote {NOTES.relative_to(paths.ROOT)} and the recs log {LOG.relative_to(paths.ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

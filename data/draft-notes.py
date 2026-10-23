#!/usr/bin/env python3
"""Review, then merge, the draft Kangxi notes the owner saved from edit mode.

Save on a /draft/kangxi/ page (dev server) writes the merged notes to the review inbox,
paths.INBOX/kangxi-notes.json — outside the repo. Nothing reaches the committed
draft/kangxi/notes.json until it has been read:

    python3 data/draft-notes.py show     # what changed vs notes.json, radical by radical
    python3 data/draft-notes.py merge    # write notes.json (stamped `merged`), archive the save

`show` reads tiers against the import (gallery.json) as the page does, prints every
private note (questions and briefs live there), and warns when notes.json changed after
the page loaded it — merging then would undo that change. `merge` refuses in that case
unless --force; hand overrides go into notes.json AFTER the merge, and the page drops
the local edits the save held once it sees the stamp, so the override sticks.

Exit: 0 · 1 nothing in the inbox, or notes.json moved underneath (merge without --force).
"""
import argparse
import importlib.util
import sys

import paths

DRAFT = paths.ROOT / "draft" / "kangxi"
NOTES = DRAFT / "notes.json"
SAVE = paths.INBOX / "kangxi-notes.json"
FIELDS = ("lead", "ceiling", "note")


def draft_module():
    """referents-from-draft.py, for the ★ check it shares with the fold (hyphenated filename)."""
    spec = importlib.util.spec_from_file_location("draft", paths.DATA / "referents-from-draft.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def body(notes):
    """The part of a notes file that carries decisions (no stamps, no copied base)."""
    return {"version": notes.get("version", 1), "radicals": notes.get("radicals", {})}


def changes(old, new, rad):
    """Lines describing one radical's change from `old` to `new` annotations."""
    imported = {im["id"]: im for im in (rad or {}).get("images", [])}
    out = []
    for f in FIELDS:
        a, b = old.get(f) or "", new.get(f) or ""
        if a != b:
            if f == "lead" and b in imported:
                b = f"{b} «{imported[b]['title'][:60]}»"
            out.append(f"  {f}: {a or '—'} → {b or '—'}")
    oi, ni = old.get("images", {}), new.get("images", {})
    for i in sorted(set(oi) | set(ni), key=lambda i: list(imported).index(i) if i in imported else 1e9):
        a, b, im = oi.get(i, {}), ni.get(i, {}), imported.get(i, {})
        ta, tb = a.get("tier") or im.get("tier"), b.get("tier") or im.get("tier")
        bits = [f"{ta} → {tb}"] if ta != tb else []
        if (a.get("note") or "") != (b.get("note") or ""):
            bits.append(f"note: {b.get('note') or '—'}")
        if (a.get("caption") or {}) != (b.get("caption") or {}):
            bits.append(f"caption: {b.get('caption') or '—'}")
        if (a.get("tags") or []) != (b.get("tags") or []):
            bits.append(f"tags: {b.get('tags') or '—'}")
        if bits:
            out.append(f"  {i} «{im.get('title', '?')[:60]}»  " + " · ".join(bits))
    return out


def show(save, current, gallery):
    old, new = current.get("radicals", {}), save.get("radicals", {})
    for n in sorted(set(old) | set(new), key=int):
        rad = gallery.get(int(n))
        lines = changes(old.get(n, {}), new.get(n, {}), rad)
        if lines:
            print(f"{n} {rad['glyph'] if rad else '?'} {rad['meaning'] if rad else ''}")
            print("\n".join(lines))
    notes = [(n, None, r["note"]) for n, r in new.items() if r.get("note")]
    notes += [(n, i, a["note"]) for n, r in new.items() for i, a in r.get("images", {}).items() if a.get("note")]
    if notes:
        print("\nprivate notes in the save:")
        for n, i, t in sorted(notes, key=lambda x: int(x[0])):
            title = next((im["title"][:50] for im in gallery.get(int(n), {}).get("images", []) if im["id"] == i), "")
            print(f"  {n}{' ' + i + ' «' + title + '»' if i else ''}: {t}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("action", choices=("show", "merge"))
    ap.add_argument("--force", action="store_true", help="merge even though notes.json moved underneath")
    args = ap.parse_args()
    if not SAVE.is_file():
        print(f"nothing saved for review at {SAVE}", file=sys.stderr)
        return 1
    save, current = paths.read_json(SAVE), paths.read_json(NOTES)
    gallery = {r["num"]: r for r in paths.read_json(DRAFT / "gallery.json")["radicals"]}
    drift = "base" in save and body(save["base"]) != body(current)
    print(f"save {save.get('saved', '?')}  ({SAVE})")
    if drift:
        print("! notes.json changed after the page loaded it — merging would undo that change:",
              file=sys.stderr)
        for n in sorted(set(save["base"].get("radicals", {})) | set(current.get("radicals", {})), key=int):
            lines = changes(save["base"]["radicals"].get(n, {}), current["radicals"].get(n, {}), gallery.get(int(n)))
            if lines:
                print(f"  {n} " + "\n  ".join(lines), file=sys.stderr)
    for line in draft_module().lead_problems(save, gallery):
        print(f"! {line} — fix the tier or the ★ in the page (the fold won't lead with it)", file=sys.stderr)
    if args.action == "show":
        show(save, current, gallery)
        return 0
    if drift and not args.force:
        print("not merged (--force to merge anyway, then re-apply the change above)", file=sys.stderr)
        return 1
    paths.write_json(NOTES, {"version": save.get("version", 1), "merged": save.get("saved"),
                             "radicals": save["radicals"]})
    done = paths.INBOX / "merged"
    done.mkdir(exist_ok=True)
    stamp = (save.get("saved") or "unstamped").replace(":", "")
    SAVE.replace(done / f"kangxi-notes-{stamp}.json")
    print(f"merged → {NOTES.relative_to(paths.ROOT)}; save archived in {done}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Apply the marks from /review/sentences/ (the dev server's hand check of sentences).

The page saves each mark to the review inbox (sentence-checks.json, outside the repo; see
scripts/sentence_check.py). This reads them back:

    python3 data/apply-sentence-checks.py           # plan: what would be checked, the fix/drop list
    python3 data/apply-sentence-checks.py --apply   # set "checked": true on the ok rows, then
                                                    # drop those marks from the inbox

Only an ok mark is applied, and only if the sentence's text is still the text that was
marked (an edit since then needs a fresh reading). fix and drop rows are printed for a
session to act on; their marks stay in the inbox until the sentence is fixed and marked
ok, or removed. Then run python3 data/build.py.
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import paths  # noqa: E402
import sentence_check  # noqa: E402

SENTS = paths.DATA / "sentences.json"


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--apply", action="store_true", help="write sentences.json and trim the inbox")
    args = ap.parse_args()

    marks = sentence_check.load_checks()
    doc = paths.read_json(SENTS)
    by_id = {s["id"]: s for s in doc["sentences"]}

    ok, todo, stale, gone = [], [], [], []
    for sid, m in sorted(marks.items()):
        s = by_id.get(sid)
        if s is None:
            gone.append(sid)
        elif m.get("text") != s.get("text"):
            stale.append((sid, m))
        elif m.get("mark") == "ok":
            ok.append(s)
        else:
            todo.append((s, m))

    print(f"{len(ok)} ok to mark checked"
          f"{' (' + str(sum(1 for s in ok if s.get('checked'))) + ' already)' if ok else ''}")
    for s, m in todo:
        print(f"  {m.get('mark') or 'note':4}  {s['id']}  {s['text']}")
        if m.get("note"):
            print(f"        {m['note']}")
    for sid, m in stale:
        print(f"  stale {sid}: text changed since marked {m.get('mark') or ''}; read it again")
    for sid in gone:
        print(f"  gone  {sid}: no such sentence now; its mark will be dropped")

    if not args.apply:
        if ok or gone:
            print("plan only: re-run with --apply")
        return
    for s in ok:
        s["checked"] = True
    if ok:
        paths.write_json(SENTS, doc)
    keep = {sid: m for sid, m in marks.items()
            if sid not in {s["id"] for s in ok} and sid not in gone}
    dest = sentence_check.checks_path()
    if dest.is_file():
        tmp = dest.with_suffix(".tmp")
        paths.write_json(tmp, {"picks": keep})
        tmp.replace(dest)
    print(f"marked {len(ok)} checked; {len(keep)} mark(s) left in the inbox."
          f"{' Now run python3 data/build.py.' if ok else ''}")


if __name__ == "__main__":
    main()

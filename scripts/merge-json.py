#!/usr/bin/env python3
"""Git merge driver for the shared JSON sources (.gitattributes: merge=keyed).

Parallel sessions each add their own records to the same few files (sentences.json,
referents.json, words.json, the draft notes and gallery). A line merge conflicts as soon
as two branches append at the end of the same array; this merges by record instead:

- objects merge key by key, recursively;
- arrays of objects that all carry a key field (`id`, `file`, `num`, or the pair
  `surface` + `audience`) merge record by record, the same as objects;
- anything else (a string, a plain array) changed on only one side takes that side.

A record added on one side lands after its neighbour from that side, so a referent's
clips stay ahead of its photos. Only the same value changed two different ways is a
real conflict: then the driver falls back to `git merge-file` and leaves the usual
conflict markers for a hand resolve. The result is written as the files' writers write
it (indent 2, ensure_ascii off, trailing newline).

    git config merge.keyed.name "JSON sources: merge by record"
    git config merge.keyed.driver "python3 scripts/merge-json.py %O %A %B %P"
    (scripts/dev-setup.sh sets this)

    python3 scripts/merge-json.py BASE OURS THEIRS [PATH]   # result written into OURS
Exit: 0 merged · 1 conflict (markers written into OURS).
"""
import json
import subprocess
import sys

KEYS = ("id", "file", "num", ("surface", "audience"))


class Conflict(Exception):
    pass


MISSING = object()


def list_key(*lists):
    """The key field every element of these arrays carries, uniquely, or None."""
    items = [x for xs in lists for x in xs]
    if not items or not all(isinstance(x, dict) for x in items):
        return None
    for k in KEYS:
        fields = k if isinstance(k, tuple) else (k,)
        if all(all(f in x for f in fields) for x in items):
            if all(len({kf(x, fields) for x in xs}) == len(xs) for xs in lists):
                return fields
    return None


def kf(x, fields):
    return tuple(json.dumps(x[f], sort_keys=True) for f in fields)


def merge_order(base, ours, theirs):
    """One key order from three: the side that reordered wins; additions keep their
    place after their predecessor on the side that added them."""
    common_b = [k for k in base if k in ours and k in theirs]
    o_kept = [k for k in ours if k in common_b]
    t_kept = [k for k in theirs if k in common_b]
    if o_kept == common_b and t_kept != common_b:
        first, second = theirs, ours
    else:
        first, second = ours, theirs
    out = list(first)
    seen_b, seen_2 = set(base), set(second)
    for i, k in enumerate(second):
        if k in out:
            continue
        prev = next((second[j] for j in range(i - 1, -1, -1) if second[j] in out), None)
        pos = out.index(prev) + 1 if prev is not None else 0
        # after the other side's own additions at the same spot, not ahead of them
        while pos < len(out) and out[pos] not in seen_b and out[pos] not in seen_2:
            pos += 1
        out.insert(pos, k)
    # Files kept in key order (referents.json: clips.py writes it sorted) stay sorted:
    # the insertion rule above can interleave two sides' additions out of order.
    if all(xs == sorted(xs) for xs in (base, ours, theirs)):
        out.sort()
    return out


def merge_maps(base, ours, theirs):
    """Three dicts (key → value) → merged dict, in merged order."""
    order = merge_order(list(base), list(ours), list(theirs))
    out = {}
    for k in order:
        v = merge(base.get(k, MISSING), ours.get(k, MISSING), theirs.get(k, MISSING))
        if v is not MISSING:
            out[k] = v
    return out


def merge(base, ours, theirs):
    if ours == theirs:
        return ours
    if base == ours:
        return theirs
    if base == theirs:
        return ours
    if MISSING in (ours, theirs):
        raise Conflict("deleted on one side, changed on the other")
    b = base if base is not MISSING else None
    if all(isinstance(x, dict) for x in (ours, theirs)) and isinstance(b, (dict, type(None))):
        return merge_maps(b or {}, ours, theirs)
    if all(isinstance(x, list) for x in (ours, theirs)) and isinstance(b, (list, type(None))):
        b = b or []
        fields = list_key(b, ours, theirs)
        if fields:
            m = merge_maps(*({kf(x, fields): x for x in xs} for xs in (b, ours, theirs)))
            return list(m.values())
    raise Conflict("changed two ways")


def dump(d):
    return json.dumps(d, ensure_ascii=False, indent=2) + "\n"


def main(argv):
    base_p, ours_p, theirs_p = argv[:3]
    path = argv[3] if len(argv) > 3 else ours_p
    try:
        docs = []
        for p in (base_p, ours_p, theirs_p):
            with open(p, encoding="utf-8") as f:
                text = f.read()
            docs.append(json.loads(text) if text.strip() else MISSING)
        result = merge(*docs)
    except (Conflict, json.JSONDecodeError) as e:
        print(f"merge-json: {path}: {e}; falling back to a line merge", file=sys.stderr)
        r = subprocess.run(["git", "merge-file", "-L", "ours", "-L", "base", "-L", "theirs",
                            ours_p, base_p, theirs_p])
        return 1 if r.returncode else 0
    with open(ours_p, "w", encoding="utf-8") as f:
        f.write(dump(result))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

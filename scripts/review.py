#!/usr/bin/env python3
"""Review across the parallel worktrees: which radicals each branch changed, and the picks.

A session no longer hands the user a list of radical numbers to go and find. The dev
server's /review/ page (tools/review/index.html) asks this module what each worktree
changed against main, radical by radical, and shows the new and dropped images, draft
photos, notes and sentences inline, with the session's question beside each one. The
user's picks are saved to a file the session reads back.

What counts as a change (working tree against the merge base with main, so uncommitted
work shows too):
  kangxi/kangxi.json        a card's referent images (clips, photos, captions)
  draft/kangxi/gallery.json a radical's draft photo pool
  draft/kangxi/notes.json   a radical's draft notes (ceiling, tiers)
  data/sentences.json       a sentence whose seg names a radical's glyph

Files, beside each worktree's .port in <main>/.claude/worktrees/ (gitignored):
  <name>.review.json   the session's questions: {"items": {"37": {"q": "...", "options": [...]}}}
  <name>.picks.json    the user's answers:      {"items": {"37": {"pick": "...", "note": "...", "at": "..."}}}

From inside a worktree (the session's side):
    python3 scripts/review.py ask 37 "Drawing or a photo as the lead?" -o drawing -o "a photo"
    python3 scripts/review.py ask 37 --clear      # drop the question
    python3 scripts/review.py changes             # what /review/ will show for this branch
    python3 scripts/review.py picks               # the user's answers so far
"""
import argparse
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def git(cwd, *args, check=True):
    r = subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True)
    if check and r.returncode:
        raise RuntimeError(r.stderr.strip())
    return r.stdout if r.returncode == 0 else None


def main_checkout(cwd=ROOT):
    """The main checkout: the first entry of `git worktree list`."""
    first = git(cwd, "worktree", "list", "--porcelain").split("\n", 1)[0]
    return Path(first.split(" ", 1)[1])


def worktrees(cwd=ROOT):
    """[{name, path, branch, port}] for every worktree except the main checkout."""
    main = main_checkout(cwd)
    out, cur = [], {}
    for line in git(cwd, "worktree", "list", "--porcelain").splitlines() + [""]:
        if line.startswith("worktree "):
            cur = {"path": Path(line[9:])}
        elif line.startswith("branch "):
            cur["branch"] = line[7:].removeprefix("refs/heads/")
        elif not line and cur:
            if cur["path"] != main and cur.get("branch"):
                name = cur["path"].name
                port = main / ".claude" / "worktrees" / f"{name}.port"
                cur.update(name=name, port=int(port.read_text().strip()) if port.exists() else None)
                out.append(cur)
            cur = {}
    return out


def side_file(name, kind, cwd=ROOT):
    return main_checkout(cwd) / ".claude" / "worktrees" / f"{name}.{kind}.json"


def read_json(path, default):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def write_json(path, data):
    tmp = Path(path).with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


# ── the diff ──

def at_base(wt, base, rel):
    text = git(wt, "show", f"{base}:{rel}", check=False)
    return json.loads(text) if text else None


def now(wt, rel):
    return read_json(Path(wt) / rel, None)


def cards_by_kx(doc):
    return {c["kx"]: c for g in (doc or {}).get("groups", []) for c in g["cards"] if c.get("kx")}


def card_images(card):
    """{src: image} across the card's senses, each image tagged with its sense label."""
    out = {}
    for r in card.get("referents", []):
        for im in r.get("images", []):
            out[im["src"]] = {**im, "sense": r.get("label", "")}
    return out


def changes(wt):
    """{num: {...}} for each radical the worktree changed against its merge base with main."""
    wt = Path(wt)
    base = git(wt, "merge-base", "main", "HEAD").strip()
    found = {}

    def entry(num, glyph):
        return found.setdefault(num, {"num": num, "glyph": glyph, "added": [], "removed": [],
                                      "recaptioned": [], "gallery": [], "gallery_removed": 0,
                                      "notes": None, "sentences": []})

    old, new = cards_by_kx(at_base(wt, base, "kangxi/kangxi.json")), cards_by_kx(now(wt, "kangxi/kangxi.json"))
    glyphs = {kx: c["glyph"] for kx, c in {**old, **new}.items()}
    for kx in sorted(set(old) | set(new)):
        a, b = old.get(kx, {}), new.get(kx, {})
        if a == b:
            continue
        ia, ib = card_images(a), card_images(b)
        e = entry(kx, glyphs[kx])
        e["added"] = [ib[s] for s in ib if s not in ia]
        e["removed"] = [ia[s] for s in ia if s not in ib]
        e["recaptioned"] = [ib[s] for s in ib if s in ia and ib[s] != ia[s]]
        order_a, order_b = [s for s in ia if s in ib], [s for s in ib if s in ia]
        e["reordered"] = order_a != order_b
        e["images"] = list(ib.values())   # the card as it now stands, for context

    def by_num(doc):
        return {r["num"]: r for r in (doc or {}).get("radicals", [])}
    ga, gb = by_num(at_base(wt, base, "draft/kangxi/gallery.json")), by_num(now(wt, "draft/kangxi/gallery.json"))
    for num in sorted(set(ga) | set(gb)):
        a, b = ga.get(num, {}), gb.get(num, {})
        if a == b:
            continue
        ids_a = {im["id"] for im in a.get("images", [])}
        ids_b = {im["id"] for im in b.get("images", [])}
        added = [im for im in b.get("images", []) if im["id"] not in ids_a]
        removed = len(ids_a - ids_b)
        if added or removed:
            e = entry(num, b.get("glyph") or a.get("glyph") or glyphs.get(num, "?"))
            e["gallery"], e["gallery_removed"] = added, removed
            e["gallery_total"] = len(ids_b)

    na = (at_base(wt, base, "draft/kangxi/notes.json") or {}).get("radicals", {})
    nb = (now(wt, "draft/kangxi/notes.json") or {}).get("radicals", {})
    for key in sorted(set(na) | set(nb), key=lambda k: int(k) if k.isdigit() else 0):
        if na.get(key) != nb.get(key) and key.isdigit():
            num = int(key)
            entry(num, glyphs.get(num, "?"))["notes"] = {"before": na.get(key), "after": nb.get(key)}

    # A sentence belongs to the radical its id names (ids start with the radical's slug:
    # oneself-01-cn is 己's), else to the changed radicals its seg names (a 己 sentence
    # also marks 人 in 他人, which isn't news for 人), else to every radical it names.
    by_glyph = {}
    for num, g in glyphs.items():
        by_glyph.setdefault(g, num)
    by_slug = {r["slug"]: n for n, r in gb.items() if r.get("slug")}
    for kx, c in new.items():   # and the referent slugs in its image names (oneself-02.webp)
        for src in card_images(c):
            m = re.match(r"([a-z][a-z-]*?)-(\d+|clip)", Path(src).name)
            if m:
                by_slug.setdefault(m.group(1), kx)
    sa = {s["id"]: s for s in (at_base(wt, base, "data/sentences.json") or {}).get("sentences", [])}
    sb = {s["id"]: s for s in (now(wt, "data/sentences.json") or {}).get("sentences", [])}
    changed_before = set(found)
    for sid, s in sb.items():
        if sa.get(sid) == s:
            continue
        slug = re.sub(r"(-\d+)?-(cn|jp)$", "", sid)
        named = {by_glyph[t["g"]] for t in s.get("seg", []) if t.get("g") in by_glyph}
        nums = ({by_slug[slug]} if slug in by_slug else
                (named & changed_before) or named)
        for num in nums:
            entry(num, glyphs[num])["sentences"].append(
                {"id": sid, "lang": s.get("lang"), "text": s.get("text"), "en": s.get("en"),
                 "checked": s.get("checked"), "new": sid not in sa})
    return found


def status(wt):
    """Commits ahead of main and whether the tree has uncommitted changes."""
    ahead = git(wt, "rev-list", "--count", "main..HEAD").strip()
    dirty = bool(git(wt, "status", "--porcelain", "--untracked-files=no").strip())
    return {"ahead": int(ahead), "dirty": dirty}


def snapshot(cwd=ROOT):
    """Everything /review/ shows: per worktree its status, changed radicals, questions, picks."""
    out = []
    for w in worktrees(cwd):
        try:
            ch = changes(w["path"])
            err = None
        except Exception as e:  # one broken worktree mustn't blank the page
            ch, err = {}, str(e)
        qs = read_json(side_file(w["name"], "review", cwd), {}).get("items", {})
        picks = read_json(side_file(w["name"], "picks", cwd), {}).get("items", {})
        nums = sorted(set(ch) | {int(k) for k in qs if k.isdigit()})
        items = []
        for n in nums:
            it = ch.get(n) or {"num": n, "glyph": "?", "unchanged": True}
            it["question"] = qs.get(str(n))
            it["pick"] = picks.get(str(n))
            items.append(it)
        out.append({"name": w["name"], "branch": w["branch"], "port": w["port"],
                    "path": str(w["path"]), "error": err, **status(w["path"]), "items": items})
    return {"worktrees": out}


def save_pick(name, num, pick, note, cwd=ROOT):
    """The /review/ page's POST: one radical's answer, merged into <name>.picks.json."""
    if name not in {w["name"] for w in worktrees(cwd)}:
        raise ValueError(f"no worktree {name!r}")
    path = side_file(name, "picks", cwd)
    doc = read_json(path, {"items": {}})
    if not pick and not note:
        doc["items"].pop(str(num), None)
    else:
        doc["items"][str(num)] = {"pick": pick or "", "note": note or "",
                                  "at": datetime.now().isoformat(timespec="seconds")}
    write_json(path, doc)
    return path


# ── the session's side ──

def this_worktree():
    top = Path(git(Path.cwd(), "rev-parse", "--show-toplevel").strip())
    if top == main_checkout(top):
        sys.exit("run this from inside a worktree (.claude/worktrees/<name>)")
    return top


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("ask", help="set (or --clear) the question for a radical")
    a.add_argument("num", type=int)
    a.add_argument("question", nargs="?")
    a.add_argument("-o", "--option", action="append", default=[], help="a pick button (repeat)")
    a.add_argument("--clear", action="store_true")
    sub.add_parser("changes", help="the radicals this branch changed, as /review/ sees them")
    sub.add_parser("picks", help="the user's answers")
    args = ap.parse_args(argv)

    top = this_worktree()
    name = top.name
    if args.cmd == "ask":
        path = side_file(name, "review", top)
        doc = read_json(path, {"items": {}})
        if args.clear:
            doc["items"].pop(str(args.num), None)
        else:
            if not args.question:
                ap.error("ask needs a question (or --clear)")
            doc["items"][str(args.num)] = {"q": args.question, "options": args.option}
        write_json(path, doc)
        print(f"{path}: {len(doc['items'])} question(s)")
    elif args.cmd == "changes":
        for n, e in sorted(changes(top).items()):
            bits = [f"+{len(e['added'])} img" if e["added"] else "",
                    f"-{len(e['removed'])} img" if e["removed"] else "",
                    f"~{len(e['recaptioned'])} caption" if e["recaptioned"] else "",
                    f"+{len(e['gallery'])} draft photos" if e["gallery"] else "",
                    "notes" if e["notes"] else "",
                    f"{len(e['sentences'])} sentence(s)" if e["sentences"] else ""]
            print(f"{n:3} {e['glyph']}  " + ", ".join(b for b in bits if b))
    elif args.cmd == "picks":
        doc = read_json(side_file(name, "picks", top), {"items": {}})
        if not doc["items"]:
            print("no picks yet")
        for n, p in sorted(doc["items"].items(), key=lambda kv: int(kv[0])):
            print(f"{n:>3}  pick: {p['pick'] or '-'}" + (f"\n     note: {p['note']}" if p["note"] else ""))


if __name__ == "__main__":
    main(sys.argv[1:])

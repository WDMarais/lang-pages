#!/usr/bin/env python3
"""Run a QC-pack tiering round in the agent-skills tiering viewer, with the agent's
recommendations shown, and bring the picks back in the qc-decisions shape kangxi-import reads.

    # build the page: only files whose name contains ONLY, recs from a notes file's REC lines
    python3 data/tiering-bridge.py build lmar-2026-12 data/.cache/qc/decisions/lmar12-tiering.md
    # → <pack>/tiering-lmar-2026-12.html  (open via the dev server, :8765)

    # after "Export decisions" in the page:
    python3 data/tiering-bridge.py import ~/Downloads/kangxi-lmar-2026-12-decisions.json \
        -o data/.cache/qc/decisions/qc-decisions-lmar-12-25.json

REC lines (one per item, in the notes file; NN = the file's trailing number after ONLY):
    REC 109 lead=current keep=02,03 sentence=08 pool=01 rej=12
lead=current means "keep the shipped lead" (no ★ suggestion). The prose under the item's
`## <num> …` heading becomes the item's recommendation note.

The viewer itself lives in agent-skills (anchors/candidate-tiering/tiering-viewer.py; override
with $TIERING_VIEWER). Its export carries rec and pick per candidate; `import` keeps the pick.
"""
import argparse
import importlib.util
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import paths

PACK = paths.ROOT / "data" / ".cache" / "qc" / "kangxi_radical_imagery"
VIEWER = Path(os.environ.get("TIERING_VIEWER", Path.home() / "coding-projects/agent-skills/anchors/candidate-tiering/tiering-viewer.py"))
REC_TIER = {"keep": "keep", "sentence": "sentence", "pool": "pool", "rej": "reject"}
PICK_DECISION = {"keep": "keep", "sentence": "sentence", "pool": "pool", "reject": "rej"}


def qc_viewer():
    spec = importlib.util.spec_from_file_location("qc_viewer", paths.ROOT / "data" / "qc-viewer.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def parse_notes(md):
    """{num: {"lead": NN|None, "tiers": {NN: tier}, "note": prose}} from REC lines + sections."""
    recs, cur, prose = {}, None, {}
    for line in Path(md).read_text(encoding="utf-8").splitlines():
        h = re.match(r"## (\d+)\b", line)
        if h:
            cur = int(h.group(1))
            prose[cur] = []
            continue
        if line.startswith("## "):
            cur = None
            continue
        m = re.match(r"REC (\d+) (.*)", line)
        if m:
            num, r = int(m.group(1)), {"lead": None, "tiers": {}}
            for k, v in re.findall(r"(\w+)=(\S*)", m.group(2)):
                if k == "lead":
                    r["lead"] = None if v in ("", "current") else v
                elif k in REC_TIER:
                    for nn in filter(None, v.split(",")):
                        r["tiers"][nn] = REC_TIER[k]
            recs[num] = r
        elif cur is not None and line.strip():
            prose[cur].append(re.sub(r"^- ", "", line.strip()))
    for num, r in recs.items():
        r["note"] = "\n".join(prose.get(num, []))   # the panel keeps line breaks
    return recs


def build(args):
    qv = qc_viewer()
    radicals = qv.gather(str(PACK))
    man = qv.review_manifest(radicals, PACK.name)
    man["name"] = f"kangxi-{args.only}"
    by_num = {r["num"]: r for r in radicals}
    shipped = paths.read_json(paths.ROOT / "data" / "referents.json")
    items = []
    for it in man["items"]:
        num = int(it["id"])
        cands = [c for c in it["candidates"] if args.only in c["file"]]
        if not cands:
            continue
        slug = by_num[num]["slug"]
        for c in cands:   # pass-through fields the import needs back
            c.update(num=num, slug=slug, glyph=it.get("glyph", ""))
            nn = re.search(rf"-{re.escape(args.only)}-(\d+)\.", c["file"])
            if nn:   # the notes refer to candidates by this number
                c["title"] = f"{nn.group(1)} · {c['title']}"
        ref_id = by_num[num].get("ourRef") or slug
        ref = shipped.get(ref_id) or shipped.get(slug) or {}
        ims = ref.get("images", [])
        if ims:
            it["info"].append(["shipped", f"{len(ims)} images · lead {ims[0]['file']}"])
            rel = os.path.relpath(paths.ROOT / "shared" / "referents", PACK)   # from the page
            it["context"] = {"label": f"shipped r:{ref_id} (★ lead first)",
                             "media": [{"media": f"{rel}/{im['file']}", "title": im["file"].rsplit(".", 1)[0]}
                                       for im in ims]}
        it["candidates"] = cands
        items.append(it)
    man["items"] = items

    recs = {"items": {}}
    for num, r in (parse_notes(args.notes) if args.notes else {}).items():
        it = next((i for i in items if i["id"] == str(num)), None)
        if not it:
            continue
        def cid(nn):
            hit = [c["id"] for c in it["candidates"] if re.search(rf"-{re.escape(args.only)}-{nn}\.", c["file"])]
            if not hit:
                sys.exit(f"REC {num}: no candidate numbered {nn}")
            return hit[0]
        recs["items"][str(num)] = {"note": r["note"], "tiers": {cid(nn): t for nn, t in r["tiers"].items()},
                                   **({"lead": cid(r["lead"])} if r["lead"] else {})}

    tmp = Path(args.workdir)
    tmp.mkdir(parents=True, exist_ok=True)
    mpath, rpath = tmp / f"manifest-{args.only}.json", tmp / f"recs-{args.only}.json"
    mpath.write_text(json.dumps(man, ensure_ascii=False), encoding="utf-8")
    rpath.write_text(json.dumps(recs, ensure_ascii=False), encoding="utf-8")
    out = PACK / f"tiering-{args.only}.html"   # beside the media, so the pack-relative paths resolve
    subprocess.run([sys.executable, str(VIEWER), str(mpath), "--recs", str(rpath), "-o", str(out)], check=True)
    n = sum(len(i["candidates"]) for i in items)
    print(f"{len(items)} items, {n} candidates, recs for {len(recs['items'])}")
    print(f"open: http://localhost:8765/{out.relative_to(paths.ROOT)}")


def do_import(args):
    exp = json.loads(Path(args.export).read_text(encoding="utf-8"))
    rows, undecided, leads = [], 0, []
    for d in exp["decisions"]:
        if not d.get("pick"):
            undecided += 1
        row = {k: v for k, v in d.items() if k not in ("item", "rec", "pick", "agree", "lead", "tags_rec", "tags_pick", "id", "media")}
        row.update(path=d["id"], decision=PICK_DECISION.get(d.get("pick"), "undecided"),
                   tags=d.get("tags_pick", []), comment=d.get("comment", ""), rec=d.get("rec"),
                   title=re.sub(r"^\d+ · ", "", d.get("title", "")))   # build's card-number prefix
        rows.append(row)
        if d.get("lead"):
            leads.append((d["num"], d["file"]))
    out = {"generated": exp.get("generated"), "pack": PACK.name, "from": exp.get("name"), "decisions": rows}
    Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    agree = [d for d in exp["decisions"] if d.get("agree") is not None]
    print(f"wrote {args.out}: {len(rows)} rows, {undecided} undecided; "
          f"agreement {sum(d['agree'] for d in agree)}/{len(agree)} where both rec and pick exist")
    for it in exp.get("items", []):
        if it.get("note"):
            print(f"  note {it['id']}: {it['note']}")
    for num, f in leads:
        print(f"  lead ★ {num}: {f}  (set in draft/kangxi/notes.json after the import)")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build", help="write the viewer page for one batch tag")
    b.add_argument("only", help="substring every candidate file name must contain (e.g. lmar-2026-12)")
    b.add_argument("notes", nargs="?", help="notes file with REC lines")
    b.add_argument("--workdir", default=str(paths.ROOT / "data" / ".cache" / "qc" / "tiering"))
    b.set_defaults(fn=build)
    i = sub.add_parser("import", help="viewer export → qc-decisions rows")
    i.add_argument("export")
    i.add_argument("-o", "--out", required=True)
    i.set_defaults(fn=do_import)
    args = ap.parse_args()
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())

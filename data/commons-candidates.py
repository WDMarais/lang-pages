#!/usr/bin/env python3
"""Search Wikimedia Commons for candidate images for one Kangxi radical, into the QC pack.

The pack's contributor batches left some radicals with nothing usable (言 香 鬯 …) or
too few keeps. This tops a radical up with fresh Commons hits, as UNREVIEWED candidates:
the bytes land in the radical's pack folder and a row per image (tier `pool`) goes into
a sibling decisions file, so data/kangxi-import.py puts them in the draft gallery next to
everything else. Choosing keeps then happens on the draft page (edit mode), and the fold
is referents-from-draft.py as usual — nothing here touches referents.json.

    python3 data/commons-candidates.py 149 "person giving a speech" "speaker at podium" -n 6
    python3 data/commons-candidates.py 186 "incense smoke" --dry-run
    python3 data/kangxi-import.py --apply          # then: candidates show up as pool

Each query's hits are taken in Commons' rank order; -n is spread across the queries.
Only free licences pass (fetch-referent.py's rule), rasters + SVG only, and a source
already in the pack, its decisions or referents.json is skipped. The UA contact is
fetch-referent.py's (the site URL, or WIKIMEDIA_CONTACT if set).
"""
import argparse
import importlib.util
import json
import re
import sys
import urllib.request

import imaging
import paths

PACK = paths.DATA / ".cache" / "qc" / "kangxi_radical_imagery"
OUT = PACK / "qc-decisions-commons.json"
WIDTH = 1200   # kangxi-import downsizes to its own short edge; this just leaves room
EXT = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp", "image/svg+xml": "svg"}


def fetch_referent():
    """fetch-referent.py's Commons helpers (search, licence rule, UA) — hyphenated name."""
    spec = importlib.util.spec_from_file_location("fr", paths.DATA / "fetch-referent.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def radical(num):
    """The radical's glyph, slug, meaning and keyword, as the pack's existing rows carry them."""
    sym = next((d for d in (json.loads(p.read_text(encoding="utf-8"))
                            for p in (paths.DATA / "symbols").glob("*.json"))
                if d.get("kangxi") == num), None)
    if not sym:
        sys.exit(f"no symbol with kangxi {num}")
    rows = paths.read_json(PACK / "qc-decisions-2026-10-12.json")["decisions"]
    row = next((r for r in rows if r["num"] == num), {})
    meaning = sym["readings"]["cn"].get("gloss", "")
    slug = row.get("slug") or re.sub(r"[^a-z]+", "-", meaning.split(";")[0].lower()).strip("-")
    return {"num": num, "glyph": sym["glyph"], "slug": slug,
            "kmean": row.get("kmean", meaning), "keyword": row.get("keyword", "")}


def known_sources():
    """Every source already in play: pack decisions (all files) and folded referents."""
    seen = set()
    for f in PACK.glob("qc-decisions-*.json"):
        seen |= {imaging.source_key(r.get("source", "")) for r in paths.read_json(f)["decisions"]}
    for ent in paths.read_json(paths.DATA / "referents.json").values():
        if isinstance(ent, dict):
            seen |= {imaging.source_key(im.get("source", "")) for im in ent.get("images", [])}
    return seen - {""}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("num", type=int, help="Kangxi radical number")
    ap.add_argument("queries", nargs="+", help="Commons search queries")
    ap.add_argument("-n", type=int, default=6, help="candidates to add in all")
    ap.add_argument("--dry-run", action="store_true", help="list hits, download nothing")
    args = ap.parse_args()

    fr = fetch_referent()
    fr.require_contact()
    rad = radical(args.num)
    folder = next(PACK.glob(f"{args.num} *"), PACK / f"{args.num} {rad['slug']}")
    (folder / "images").mkdir(parents=True, exist_ok=True)
    out = paths.read_json(OUT) if OUT.exists() else {"decisions": []}
    seen = known_sources()
    taken = sum(r["num"] == args.num for r in out["decisions"])
    per_query = -(-args.n // len(args.queries))   # ceil
    added = 0
    for q in args.queries:
        got = 0
        for title in fr.search(q, limit=20):
            if got >= per_query or added >= args.n:
                break
            d = fr.api(action="query", titles=title, prop="imageinfo",
                       iiprop="url|extmetadata|mime", iiurlwidth=WIDTH)
            ii = (next(iter(d.get("query", {}).get("pages", {}).values()), {}).get("imageinfo") or [None])[0]
            if not ii or ii.get("mime") not in EXT:
                continue
            src = ii.get("descriptionurl", "")
            if imaging.source_key(src) in seen:
                continue
            meta = ii.get("extmetadata", {})
            lic = (meta.get("LicenseShortName") or {}).get("value", "")
            if not fr.is_free(lic):
                continue
            seen.add(imaging.source_key(src))
            taken += 1
            name = f"{rad['slug']}-commons-{taken:02d}.{EXT[ii['mime']]}"
            label = fr.plain(title).removeprefix("File:")
            print(f"  + {name}  «{label}»  [{lic}]  ({q})")
            got += 1
            added += 1
            if args.dry_run:
                continue
            url = ii["url"] if ii["mime"] == "image/svg+xml" else (ii.get("thumburl") or ii["url"])
            with urllib.request.urlopen(urllib.request.Request(url, headers=fr.UA), timeout=30) as r:
                (folder / "images" / name).write_bytes(r.read())
            out["decisions"].append({
                **rad, "by": "commons", "file": name,
                "path": f"{folder.name}/images/{name}", "license": lic, "decision": "pool",
                "title": label.rsplit(".", 1)[0],
                "credit": fr.plain((meta.get("Artist") or {}).get("value", "")) or "Wikimedia Commons",
                "source": src, "notes": f"commons search: {q}"})
    if not args.dry_run:
        paths.write_json(OUT, out)
    print(f"{args.num} {rad['glyph']}: {added} candidate(s){' (dry run)' if args.dry_run else ''}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

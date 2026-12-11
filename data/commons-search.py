#!/usr/bin/env python3
"""Search Wikimedia Commons for candidate photos, per key, without downloading them.

A spec maps each key to its search queries; this writes, per key, the free-licensed hits
(title, a 480px thumbnail URL, source page, licence, credit) to a JSON file a review page
reads. Nothing is downloaded and nothing touches referents.json: the page shows the
thumbnails straight from Commons, and only the photos picked there get fetched for real
(fetch-referent.py "File:…", which records the credit and licence).

    python3 data/commons-search.py data/jie-mian-pictures.json data/.cache/jie-mian/candidates.json -n 6
    python3 data/commons-search.py SPEC OUT --only cut-01 paste-01     # redo some keys, keep the rest

Spec: {"_note": …, "_exclude": [title fragments never to show], "<key>": ["query", …], …}.
A query "Category:<name>" takes that category's files instead of a word search. -n is the number of hits kept per
key, taken from its queries in turn. Licence rule, Commons API and User-Agent are
fetch-referent.py's, so it needs WIKIMEDIA_CONTACT too.
"""
import argparse
import importlib.util
import json
import sys
from pathlib import Path

import paths

RASTER = {"image/jpeg", "image/png", "image/webp"}


def fetch_referent():
    """fetch-referent.py's Commons helpers (search, licence rule, UA): a hyphenated name."""
    spec = importlib.util.spec_from_file_location("fr", paths.DATA / "fetch-referent.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def members(fr, category, limit):
    """The files in a Commons category (not its subcategories), in the category's order.
    A word search misses most of a themed set (posters titled by their slogans); the
    category holds it whole."""
    d = fr.api(action="query", list="categorymembers", cmtitle=category,
               cmtype="file", cmlimit=limit)
    return [m["title"] for m in d.get("query", {}).get("categorymembers", [])]


def candidates(fr, queries, n, exclude=()):
    """Up to n free raster hits across the queries, round-robin, no repeats, none whose
    title holds an `exclude` fragment (Commons' word match is loose: "box" finds cameras)."""
    pools = [members(fr, q, n * 4) if q.startswith("Category:") else fr.search(q, limit=n * 2)
             for q in queries]
    seen, out = set(), []
    for rank in range(max(map(len, pools), default=0)):
        for q, pool in zip(queries, pools):
            if len(out) >= n or rank >= len(pool) or pool[rank] in seen:
                continue
            title = pool[rank]
            seen.add(title)
            if any(x.lower() in title.lower() for x in exclude):
                continue
            ii = fr.info(title)
            if not ii or ii.get("mime") not in RASTER:
                continue
            meta = ii.get("extmetadata", {})
            lic = (meta.get("LicenseShortName") or {}).get("value", "")
            if not fr.is_free(lic):
                continue
            out.append({"title": title, "query": q, "thumb": ii.get("thumburl") or ii.get("url"),
                        "source": ii.get("descriptionurl", ""), "license": lic,
                        "credit": fr.plain((meta.get("Artist") or {}).get("value", "")) or "Wikimedia Commons"})
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("spec")
    ap.add_argument("out")
    ap.add_argument("-n", type=int, default=6)
    ap.add_argument("--only", nargs="*", help="keys to (re)search; the others are kept from OUT")
    ap.add_argument("--delay", type=float, default=2.0, help="seconds between Commons requests (default 2)")
    a = ap.parse_args()
    fr = fetch_referent()
    fr.DELAY = a.delay   # fetch-referent's api() sleeps this long after each request
    fr.require_contact()
    raw = json.loads(Path(a.spec).read_text(encoding="utf-8"))
    spec = {k: v for k, v in raw.items() if not k.startswith("_")}
    exclude = raw.get("_exclude", [])
    out_path = Path(a.out)
    have = json.loads(out_path.read_text(encoding="utf-8")) if out_path.exists() else {}
    for key, queries in spec.items():
        if a.only is not None and key not in a.only:
            continue
        have[key] = candidates(fr, queries, a.n, exclude)
        print(f"{key}: {len(have[key])}", file=sys.stderr)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(have, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {out_path}", file=sys.stderr)


if __name__ == "__main__":
    main()

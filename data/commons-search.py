#!/usr/bin/env python3
"""Search Wikimedia Commons for candidate photos, per key, without downloading them.

A spec maps each key to its search queries; this writes, per key, the free-licensed hits
(title, a 480px thumbnail URL, source page, licence, credit) to a JSON file a review page
reads. Nothing is downloaded and nothing touches referents.json: the page shows the
thumbnails straight from Commons, and only the photos picked there get fetched for real
(fetch-referent.py "File:…", which records the credit and licence).

    python3 data/commons-search.py data/jie-mian-pictures.json data/.cache/jie-mian/candidates.json -n 6
    python3 data/commons-search.py SPEC OUT --only cut-01 paste-01     # redo some keys, keep the rest
    python3 data/commons-search.py SPEC OUT --only … --categories-only  # while search refuses bots

Spec: {"_note": …, "_exclude": [title fragments never to show], "<key>": ["query", …], …}.
A query "Category:<name>" takes that category's files instead of a word search. -n is the number of hits kept per
key, taken from its queries in turn. Licence rule, Commons API and User-Agent are
fetch-referent.py's: the contact is the site URL unless WIKIMEDIA_CONTACT overrides it.
"""
import argparse
import importlib.util
import json
import sys
import time
from pathlib import Path

import paths

RASTER = {"image/jpeg", "image/png", "image/webp"}


def fetch_referent():
    """fetch-referent.py's Commons helpers (search, licence rule, UA): a hyphenated name."""
    spec = importlib.util.spec_from_file_location("fr", paths.DATA / "fetch-referent.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


SUBCATS = 8   # subcategories read when a category's own files run short


def members(fr, category, limit):
    """The files in a Commons category, in the category's order, then (when those run
    short of `limit`) the files of its direct subcategories, taken in turn so one
    subcategory doesn't fill the lot. One level only: deeper drifts off the topic.
    A word search misses most of a themed set (posters titled by their slogans); the
    category holds it whole, and many categories hold no files of their own, only
    subcategories (Category:Volume knobs)."""
    def listing(title, kind, n):
        d = checked(fr.api(action="query", list="categorymembers", cmtitle=title,
                           cmtype=kind, cmlimit=n), title)
        return [m["title"] for m in d.get("query", {}).get("categorymembers", [])]

    out = listing(category, "file", limit)
    if len(out) < limit:
        pools = [listing(sub, "file", limit) for sub in listing(category, "subcat", SUBCATS)]
        for rank in range(max(map(len, pools), default=0)):
            out += [pool[rank] for pool in pools if rank < len(pool) and pool[rank] not in out]
    return out[:limit]


def checked(d, what):
    """The API answers some failures with HTTP 200 and an `error` body, which reads as
    no hits; say so rather than let a key come back silently empty."""
    if "error" in d:
        print(f"  ! {what}: API error {d['error'].get('code')}: {d['error'].get('info')}", file=sys.stderr)
    return d


def candidates(fr, queries, n, exclude=()):
    """Up to n free raster hits across the queries, round-robin, no repeats, none whose
    title holds an `exclude` fragment (Commons' word match is loose: "box" finds cameras)."""
    pools = [members(fr, q, n * 4) if q.startswith("Category:") else search(fr, q, n * 2)
             for q in queries]
    seen, out = set(), []
    dropped = {"excluded": 0, "no info": 0, "not raster": 0, "not free": 0}
    for rank in range(max(map(len, pools), default=0)):
        for q, pool in zip(queries, pools):
            if len(out) >= n or rank >= len(pool) or pool[rank] in seen:
                continue
            title = pool[rank]
            seen.add(title)
            if any(x.lower() in title.lower() for x in exclude):
                dropped["excluded"] += 1
                continue
            ii = fr.info(title)
            if not ii or ii.get("mime") not in RASTER:
                dropped["not raster" if ii else "no info"] += 1
                continue
            meta = ii.get("extmetadata", {})
            lic = (meta.get("LicenseShortName") or {}).get("value", "")
            if not fr.is_free(lic):
                dropped["not free"] += 1
                continue
            out.append({"title": title, "query": q, "thumb": ii.get("thumburl") or ii.get("url"),
                        "source": ii.get("descriptionurl", ""), "license": lic,
                        "credit": fr.plain((meta.get("Artist") or {}).get("value", "")) or "Wikimedia Commons"})
    if len(out) < n:   # short: show where the hits went, so an empty key says why
        hits = ", ".join(f"{q!r} {len(pool)}" for q, pool in zip(queries, pools))
        why = ", ".join(f"{k} {v}" for k, v in dropped.items() if v)
        print(f"  hits: {hits}" + (f"; dropped: {why}" if why else ""), file=sys.stderr)
    return out


BUSY_WAITS = (20, 60, 120)   # seconds; Commons' search backend sheds load site-wide


def search(fr, query, limit):
    """fr.search, but an API error is reported instead of reading as no hits, and a
    "search too busy" answer (CirrusSearch's load shedding, not our pace) is retried."""
    for wait in (*BUSY_WAITS, None):
        d = fr.api(action="query", list="search", srsearch=query, srnamespace=6, srlimit=limit)
        if d.get("error", {}).get("code") != "cirrussearch-too-busy-error" or wait is None:
            break
        print(f"  … {query!r}: search too busy, retrying in {wait}s", file=sys.stderr)
        time.sleep(wait)
    return [h["title"] for h in checked(d, query).get("query", {}).get("search", [])]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("spec")
    ap.add_argument("out")
    ap.add_argument("-n", type=int, default=6)
    ap.add_argument("--only", nargs="*", help="keys to (re)search; the others are kept from OUT")
    ap.add_argument("--delay", type=float, default=2.0, help="seconds between Commons requests (default 2)")
    ap.add_argument("--categories-only", action="store_true",
                    help="skip word searches (Commons' search can refuse bots for hours; "
                         "category lookups don't go through it). Re-run without it later.")
    a = ap.parse_args()
    fr = fetch_referent()
    fr.DELAY = a.delay   # fetch-referent's api() sleeps this long after each request
    fr.require_contact()
    raw = json.loads(Path(a.spec).read_text(encoding="utf-8"))
    spec = {k: v for k, v in raw.items() if not k.startswith("_")}
    exclude = raw.get("_exclude", [])
    out_path = Path(a.out)
    have = json.loads(out_path.read_text(encoding="utf-8")) if out_path.exists() else {}
    out_path.parent.mkdir(parents=True, exist_ok=True)

    def save():
        # Written after every key, so an interrupted run keeps what it found; a re-run with
        # --only <the missing keys> finishes it.
        tmp = out_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(have, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        tmp.replace(out_path)

    for key, queries in spec.items():
        if a.only is not None and key not in a.only:
            continue
        if a.categories_only:
            queries = [q for q in queries if q.startswith("Category:")]
            if not queries:
                print(f"{key}: no category, skipped", file=sys.stderr)
                continue
        have[key] = candidates(fr, queries, a.n, exclude)
        save()
        print(f"{key}: {len(have[key])}", file=sys.stderr)
    save()
    print(f"wrote {out_path}", file=sys.stderr)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Write a QC-pack submission JSON from hand-picked Wikimedia Commons files.

Our own fill-ins (images the maintainer fetches rather than a contributor) enter the
pack the same way a contributor batch does — a flat submission handed to
`qc-pack.py add` — so they render in the viewer beside everyone else's, tagged with
their own contributor name. This writes that submission: title, credit, licence and
source read off the Commons API, so nothing is retyped by hand.

    python3 data/commons-submission.py 46 mountain \\
        "File:Cape Town Table Mountain 10.jpg" \\
        "Cape Town Table Mountain 07.jpg" --notes "桌山 — sentence under 山" \\
        -o /tmp/own-46.json
    python3 data/qc-pack.py add /tmp/own-46.json --contributor own --fetch

A file whose licence is not PD / CC0 / CC BY / CC BY-SA is refused (reported, not
written), so the submission never carries something the fold would reject.
"""
import argparse
import datetime
import html
import json
import re
import sys
import time
import urllib.parse
import urllib.request

API = "https://commons.wikimedia.org/w/api.php"
UA = "lang-pages commons-submission (+https://github.com/WDMarais/lang-pages)"


def plain(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s or "")).strip()


def is_free(lic):
    """PD / CC0 / CC BY / CC BY-SA only — the same gate as the viewer's licOk."""
    u = (lic or "").strip().upper().replace("-", " ")
    if any(t in u for t in (" NC", " ND")):
        return False
    return u.startswith(("PUBLIC DOMAIN", "PD", "CC0", "NO RESTRICTIONS")) or u.startswith("CC BY")


def meta(title):
    q = urllib.parse.urlencode({"action": "query", "titles": title, "prop": "imageinfo",
                                "iiprop": "extmetadata", "format": "json"})
    req = urllib.request.Request(f"{API}?{q}", headers={"User-Agent": UA})
    time.sleep(0.25)
    with urllib.request.urlopen(req, timeout=30) as r:
        page = next(iter(json.load(r)["query"]["pages"].values()))
    if "imageinfo" not in page:
        return None
    return page["imageinfo"][0].get("extmetadata", {})


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("kangxi", type=int, help="radical number (the pack folder's)")
    ap.add_argument("slug", help="the pack folder's slug, e.g. mountain")
    ap.add_argument("files", nargs="+", help='Commons file names, with or without "File:"')
    ap.add_argument("--notes", default="", help="note stamped on every image (why we picked it)")
    ap.add_argument("--contributor", default="own")
    ap.add_argument("-o", "--out", required=True)
    args = ap.parse_args(argv)

    images, refused = [], 0
    for f in args.files:
        title = f if f.startswith("File:") else f"File:{f}"
        m = meta(title)
        if m is None:
            print(f"✗ not found: {title}")
            refused += 1
            continue
        lic = m.get("LicenseShortName", {}).get("value", "")
        if not is_free(lic):
            print(f"✗ refused ({lic or 'no licence'}): {title}")
            refused += 1
            continue
        name = title[5:]
        images.append({
            "file": name.replace(" ", "_"),
            "title": plain(m.get("ObjectName", {}).get("value")) or name.rsplit(".", 1)[0],
            "credit": plain(m.get("Artist", {}).get("value")).split("\n")[0],
            "license": lic,
            "license_url": m.get("LicenseUrl", {}).get("value", ""),
            "source": "https://commons.wikimedia.org/wiki/" + urllib.parse.quote(title.replace(" ", "_"), safe=":(),'"),
            "retrieved": datetime.date.today().isoformat(),
            "modified": "",
            "notes": args.notes,
        })
        print(f"✓ {lic}: {title}")
    out = {"_contributor": args.contributor,
           args.slug: {"label": args.slug, "kangxi": args.kangxi, "images": images}}
    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    print(f"wrote {len(images)} image(s) → {args.out}")
    return 1 if refused else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

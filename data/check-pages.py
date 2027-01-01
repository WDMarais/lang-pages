#!/usr/bin/env python3
"""Check the site's page list (data/pages.json + addons/lessons/web/pages.json).

Fails when a page on disk has no entry, so a new page can't go missing from the top
bar and the group pages (before the list existed, 10 pages had no link from anywhere).
Fails too when a page lacks the nav.js tag (a template that drops it strips the bar
from every page it builds). Also checks each entry: known group/area, parent exists, picture file exists, deck
file exists, no private page in the public list.

    python3 data/check-pages.py      exit 1 on any error
"""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PUBLIC = ROOT / "data" / "pages.json"
PRIVATE = ROOT / "addons" / "lessons" / "web" / "pages.json"
# Folders whose html is not a site page: build inputs, drafts (own login), vendored code.
SKIP = re.compile(r"^(data|draft|shared|node_modules|graph-api|docs|notes|scripts|addons|\.)")
# Served-path prefix -> checkout folder, as scripts/nginx.conf aliases them.
PRIVATE_DIRS = {"/class/": "addons/lessons/web/"}
NAV_TAG = '<script src="/shared/nav.js" defer></script>'
# A page that only forwards elsewhere needs no bar.
REDIRECT = re.compile(r'http-equiv="refresh"', re.I)


def served(rel):
    """Repo-relative html path -> the URL it is served at."""
    return "/" + (rel[: -len("index.html")] if rel.endswith("index.html") else rel)


def tracked_html(cwd):
    out = subprocess.run(["git", "ls-files", "*.html"], cwd=cwd, capture_output=True, text=True)
    return out.stdout.split()


def main():
    errors = []
    pub = json.loads(PUBLIC.read_text())
    groups = {g["id"] for g in pub["groups"]} | {"home"}
    areas = {a["id"] for a in pub["areas"]}
    entries = [(e, "public") for e in pub["pages"]]
    have_private = PRIVATE.exists()
    if have_private:
        entries += [(e, "private") for e in json.loads(PRIVATE.read_text())["pages"]]
    urls = {}
    for e, side in entries:
        u = e.get("url", "")
        if u in urls:
            errors.append(f"{u}: listed twice")
        urls[u] = e
        if e.get("group") not in groups:
            errors.append(f"{u}: unknown group {e.get('group')!r}")
        if e.get("group") == "topics" and e.get("menu", True) and not e.get("parent") and e.get("area") not in areas:
            errors.append(f"{u}: topics page needs an area")
        if e.get("area") and e["area"] not in areas:
            errors.append(f"{u}: unknown area {e['area']!r}")
        if not e.get("zh"):
            errors.append(f"{u}: no zh title")
        private_url = any(u.startswith(p) for p in ("/class/", "/wk/", "/pd/"))
        if side == "public" and private_url:
            errors.append(f"{u}: private page in the public list (data/pages.json)")
        if side == "private" and not private_url:
            errors.append(f"{u}: public page in the private list")
        img = e.get("img")
        if img and not img.startswith("/class/") and not (ROOT / img.lstrip("/")).exists():
            errors.append(f"{u}: picture {img} not found")
        deck = e.get("deck")
        if deck and not (ROOT / "srs" / "decks" / f"{deck}.json").exists() \
                and not (ROOT / "atoms" / deck / "deck.json").exists() \
                and not (side == "private" and (PRIVATE.parent / "decks" / f"{deck}.json").exists()):
            errors.append(f"{u}: deck {deck!r} not found")
    # Every public entry names a real file (private ones are checked from the folder side).
    for e, side in entries:
        u = e["url"].split("?")[0]
        if side == "public":
            f = ROOT / u.lstrip("/")
            if not (f.is_file() or (f / "index.html").is_file()):
                errors.append(f"{e['url']}: no such page on disk")
    for e, _ in entries:
        p = e.get("parent")
        if p and p not in urls:
            errors.append(f"{e['url']}: parent {p} not listed")

    # Every page on disk has an entry and loads the bar.
    def has_nav(f):
        text = f.read_text(errors="replace")
        return NAV_TAG in text or REDIRECT.search(text)
    for rel in tracked_html(ROOT):
        if SKIP.match(rel):
            continue
        if served(rel) not in urls:
            errors.append(f"{rel}: page has no entry in data/pages.json")
        if not has_nav(ROOT / rel):
            errors.append(f"{rel}: no {NAV_TAG}")
    if have_private:
        for prefix, folder in PRIVATE_DIRS.items():
            for rel in tracked_html(ROOT / folder):
                if served(rel).replace("/", prefix, 1) not in urls:
                    errors.append(f"{folder}{rel}: page has no entry in {PRIVATE.relative_to(ROOT)}")
                if not has_nav(ROOT / folder / rel):
                    errors.append(f"{folder}{rel}: no {NAV_TAG}")

    listed = sum(1 for e, _ in entries if e.get("menu", True))
    for line in errors:
        print("✗ " + line)
    print(f"checked {len(entries)} pages ({listed} in the bar) · {len(errors)} error(s)"
          + ("" if have_private else " · no addons checkout, private list skipped"))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())

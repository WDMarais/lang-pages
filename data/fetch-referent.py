#!/usr/bin/env python3
"""Fetch open-licensed referent images from Wikimedia Commons into the repo.

Referent images are homed on the REFERENT (a meaning), not the glyph, so one
curated asset serves every glyph that denotes it and doubles as the cross-program
label anchor (person/man). This pulls a 480px thumbnail from Commons, keeps only
free licenses (PD / CC0 / CC-BY / CC-BY-SA), records attribution + license +
source, and registers it in data/referents.json under the referent slug.

Multipass by design: cheap-to-fetch-and-check now, curate/replace later.

Usage:
    python3 data/fetch-referent.py <slug> "<search query>" [--label "<label>"] [-n N]
    e.g. python3 data/fetch-referent.py tree "tree isolated white background" -n 2

One chosen file (no search), shipped as WebP, with an optional "cn|jp|en" caption:
    python3 data/fetch-referent.py menu "File:Some menu.jpg" --title --caption "菜单|メニュー|a menu"
"""
import json, os, sys, time, urllib.parse, urllib.request
from paths import ROOT, read_json, write_json

REF_JSON = ROOT / "data" / "referents.json"
IMG_DIR = ROOT / "shared" / "referents"
API = "https://commons.wikimedia.org/w/api.php"
# Wikimedia UA policy wants a descriptive agent + a real contact (email or URL). The
# default is the site's URL, its DOMAIN read from scripts/site.conf (the one place the
# hostname lives; only DOMAIN is read). WIKIMEDIA_CONTACT overrides it per command,
# so a personal email is never committed or saved:
#     WIKIMEDIA_CONTACT="you@example.com" python3 data/…


def site_url():
    conf = ROOT / "scripts" / "site.conf"
    for line in conf.read_text(encoding="utf-8").splitlines() if conf.exists() else []:
        key, _, value = line.partition("=")
        if key.strip() == "DOMAIN" and value.strip().strip("\"'"):
            return "https://" + value.strip().strip("\"'")
    return ""


CONTACT = os.environ.get("WIKIMEDIA_CONTACT", "").strip() or site_url()
UA = {"User-Agent": f"lang-pages-referents/0.1 (educational flashcards; {CONTACT})"}
EXT = {"image/jpeg": "jpg", "image/png": "png"}
DELAY = 0.6  # be polite: serial, spaced requests (volume is tiny anyway)


def require_contact():
    if not CONTACT:
        sys.exit("No contact for the User-Agent: scripts/site.conf has no DOMAIN, so set "
                 "WIKIMEDIA_CONTACT (email or URL) — Wikimedia's UA policy requires one.")


def api(**params):
    params.setdefault("format", "json")
    req = urllib.request.Request(API + "?" + urllib.parse.urlencode(params), headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        out = json.load(r)
    time.sleep(DELAY)
    return out


def is_free(lic):
    """Free-culture only: PD / CC0 / CC-BY / CC-BY-SA. Explicitly reject the
    non-free CC modifiers NonCommercial (-nc) and NoDerivatives (-nd), plus
    fair-use / all-rights-reserved. GFDL-only is skipped (attribution too onerous
    for our use)."""
    norm = (lic or "").strip().lower()
    reject = ("-nc", "-nd", "fair use", "all rights")
    accept = ("pdm", "cc0", "public domain", "cc by", "cc-by")
    if not norm or any(t in norm for t in reject):
        return False
    return norm.startswith("pd") or any(t in norm for t in accept)


def search(query, limit=12):
    d = api(action="query", list="search", srsearch=query,
            srnamespace=6, srlimit=limit)
    return [h["title"] for h in d.get("query", {}).get("search", [])]


def info(title):
    d = api(action="query", titles=title, prop="imageinfo",
            iiprop="url|extmetadata|mime", iiurlwidth=480)
    pages = d.get("query", {}).get("pages", {})
    page = next(iter(pages.values()), {})
    ii = (page.get("imageinfo") or [None])[0]
    return ii


def plain(html):
    import re
    return re.sub(r"<[^>]+>", "", html or "").strip()


def fetch(slug, query, label, n):
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    store = read_json(REF_JSON) if REF_JSON.exists() else {}
    ent = store.setdefault(slug, {"label": label or slug, "images": []})
    if label:
        ent["label"] = label
    have = {im["file"] for im in ent["images"]}
    added = 0
    for title in search(query):
        if added >= n:
            break
        ii = info(title)
        if not ii or ii.get("mime") not in EXT:
            continue
        meta = ii.get("extmetadata", {})
        lic = (meta.get("LicenseShortName") or {}).get("value", "")
        if not is_free(lic):
            print(f"  skip (license {lic!r}): {title}")
            continue
        url = ii.get("thumburl") or ii.get("url")
        fname = f"{slug}-{len(ent['images']) + 1:02d}.{EXT[ii['mime']]}"
        if fname in have:
            continue
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=30) as r:
                (IMG_DIR / fname).write_bytes(r.read())
        except Exception as e:
            print(f"  download failed: {title} ({e})")
            continue
        ent["images"].append({
            "file": fname,
            "credit": plain((meta.get("Artist") or {}).get("value", "")) or "Wikimedia Commons",
            "license": lic,
            "source": ii.get("descriptionurl", ""),
        })
        added += 1
        print(f"  + {fname}  «{plain(title)}»  [{lic}]")
    write_json(REF_JSON, store)
    print(f"{slug}: added {added} (total {len(ent['images'])})")


def fetch_title(slug, title, label, caption):
    """Add ONE chosen Commons file (picked by eye, e.g. from a search contact sheet) to
    `slug`, shipped as WebP via imaging.to_shipped. `caption` is "cn|jp|en"."""
    import tempfile
    import imaging
    title = title if title.startswith("File:") else f"File:{title}"
    pages = api(action="query", titles=title, prop="imageinfo", iiprop="url|extmetadata|mime",
                iiurlwidth=1200)["query"]["pages"]       # room for to_shipped's 800px edge
    ii = (next(iter(pages.values()), {}).get("imageinfo") or [None])[0]
    if not ii:
        sys.exit(f"not found on Commons: {title}")
    meta = ii.get("extmetadata", {})
    lic = (meta.get("LicenseShortName") or {}).get("value", "")
    if not is_free(lic):
        sys.exit(f"not a free licence ({lic!r}): {title}")
    store = read_json(REF_JSON) if REF_JSON.exists() else {}
    ent = store.setdefault(slug, {"label": label or slug, "images": []})
    src_url = ii.get("descriptionurl", "")
    if any(im.get("source") == src_url for im in ent["images"]):
        print(f"{slug}: already has {title}")
        return
    photos = [im for im in ent["images"] if not im["file"].endswith(".svg")]
    fname = f"{slug}-{len(photos) + 1:02d}.webp"
    url = ii.get("thumburl") or ii.get("url")
    with tempfile.TemporaryDirectory() as tmp:
        raw = os.path.join(tmp, "src")
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
            open(raw, "wb").write(r.read())
        IMG_DIR.mkdir(parents=True, exist_ok=True)
        imaging.to_shipped(raw, IMG_DIR / fname)
    entry = {"file": fname,
             "credit": plain((meta.get("Artist") or {}).get("value", "")) or "Wikimedia Commons",
             "license": lic, "source": src_url}
    if caption:
        cn, jp, en = (caption.split("|") + ["", "", ""])[:3]
        entry["caption"] = {"cn": cn, "jp": jp, "en": en}
    ent["images"].append(entry)
    write_json(REF_JSON, store)
    print(f"  + {fname}  «{plain(title)}»  [{lic}]")


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 1
    require_contact()
    slug, query = argv[0], argv[1]
    label, n, title, caption = None, 1, None, None
    i = 2
    while i < len(argv):
        if argv[i] == "--label":
            label = argv[i + 1]
            i += 2
        elif argv[i] == "-n":
            n = int(argv[i + 1])
            i += 2
        elif argv[i] == "--title":
            title = True
            i += 1
        elif argv[i] == "--caption":
            caption = argv[i + 1]
            i += 2
        else:
            i += 1
    if title:
        fetch_title(slug, query, label, caption)
    else:
        fetch(slug, query, label, n)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

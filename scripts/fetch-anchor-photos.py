#!/usr/bin/env python3
"""Photos for the atoms decks' anchor words, in place of the emoji stand-ins. LOCAL ONLY.

The /srs/ tab is personal, so these photos aren't licence-checked. That is why they stay
off git and off the box: atoms/<lang>/photos/ is gitignored, and scripts/deploy.sh doesn't
sync it. The public CN/JP side keeps its strict licensing (data/referents.json).

    python3 scripts/fetch-anchor-photos.py fetch [--lang ru] [--n 6]   # candidates per anchor
    python3 scripts/fetch-anchor-photos.py gallery                     # writes draft/atoms/<lang>/
    python3 scripts/fetch-anchor-photos.py apply [--lang ru] [notes.json]

- fetch: searches Openverse (no API key) for each anchor and saves its thumbnails to
  atoms/<lang>/photos/cand/<key>/, from every source it indexes (Flickr and Wikimedia
  included). Openverse is one source among several: other photo sites are still to add. Anchors that already have candidates are skipped, so a dropped run resumes.
  The search term is the emoji's name, or QUERY below when that name is a poor search.
- gallery: the draft gallery (shared/gallery.js, set atoms-<lang>), one item per anchor:
  its authored art in Keep, its photo candidates in Pool. Tier them, ★ a lead, then Save
  (dev server: ~/.lang-pages/inbox/atoms-<lang>-notes.json). draft/atoms/ is gitignored.
- apply: reads those notes and copies each anchor's ★ lead and Keep photos to
  atoms/<lang>/photos/<key>-<id>.<ext>, writes photos/index.json ({key: [files]}, lead
  first; read by /srs/), and installs the notes as draft/atoms/<lang>/notes.json.

Openverse's anonymous limits (its x-ratelimit-* headers) are 20 requests/min and 200/day,
and thumbnails go through the same API. So fetch keeps a gap of GAP seconds between requests,
counts every request (searches, thumbnails, retries) per UTC day in atoms/.openverse-requests.json,
and stops at DAILY_CAP. On a 429 it stops outright. A day's run therefore covers about 25
anchors at --n 6; re-run on later days to finish.

The key is the anchor's audio key (phonetics.sentence_key of the word), so a photo
follows its word across rebuilds.
"""
import argparse
import json
import shutil
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ATOMS = ROOT / "atoms"
API = "https://api.openverse.org/v1/images/"
UA = "lang-pages-fetch/0.1"
GAP = 4.0  # seconds between requests: 15/min, under the 20/min burst limit
DAILY_CAP = 180  # requests per UTC day, under the 200/day sustained limit
LEDGER = ATOMS / ".openverse-requests.json"
EXT = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp", "image/gif": "gif"}

# Search terms where the emoji's name is a poor search (keyed by the anchor word, stress
# and harakat included, as in the deck).
QUERY = {
    "ма́ма": "mother and child", "мак": "poppy flower", "мо́ре": "sea", "вода́": "water",
    "сок": "juice glass", "торт": "cake", "волк": "wolf", "хомя́к": "hamster",
    "дом": "house", "де́рево": "tree", "звезда́": "star", "индю́к": "turkey bird", "рис": "rice",
    "лев": "lion", "флаг": "flag", "экра́н": "screen", "эскимо́": "ice cream bar",
    "жира́ф": "giraffe", "трамва́й": "tram", "цвето́к": "flower", "чай": "cup of tea",
    "часы́": "clock", "щи": "cabbage soup", "щётка": "brush", "сыр": "cheese", "мышь": "mouse",
    "я́блоко": "apple", "подъёмный кран": "construction crane", "объя́тия": "hug", "соль": "salt",
    "ثَعْلَب": "fox", "كِتَاب": "book", "مُثَلَّث": "triangle", "سِكِّين": "knife", "يَد": "hand",
    "بَيْت": "house", "دُبّ": "bear", "أَسَد": "lion", "ذِئْب": "wolf", "رُزّ": "rice",
    "قَمَر": "full moon", "زَرَافَة": "giraffe", "تُفَّاح": "apple", "قَهْوَة": "coffee",
    "وَجْه": "face portrait", "جَمَل": "camel", "نَجْمَة": "star", "لَحْم": "meat",
    "مِلْح": "salt", "شَمْس": "sun", "صُنْدُوق": "wooden box", "قَمِيص": "shirt",
    "ضِفْدَع": "frog", "فَأْر": "mouse", "طَبْل": "drum", "خَيْط": "thread spool",
    "إِصْبَع": "finger", "غُرَاب": "crow", "بِنْت": "girl", "عُصْفُور": "sparrow",
}


def emoji_name(pic):
    names = [unicodedata.name(c, "") for c in pic if ord(c) not in (0xFE0F, 0x200D)]
    return " ".join(n for n in names if n).lower().replace(" face", "")


def anchors(lang_filter):
    for deck_path in sorted(ATOMS.glob("*/deck.json")):
        lang = deck_path.parent.name
        if lang_filter and lang != lang_filter:
            continue
        deck = json.loads(deck_path.read_text(encoding="utf-8"))
        for it in deck["items"]:
            for a in it["anchors"]:
                if a.get("audio"):
                    yield lang, it, a


class OutOfBudget(Exception):
    pass


_last = [0.0]


def spend():
    """Count one request against today's budget and wait out the gap since the last one."""
    day = time.strftime("%Y-%m-%d", time.gmtime())
    led = json.loads(LEDGER.read_text()) if LEDGER.exists() else {}
    if led.get(day, 0) >= DAILY_CAP:
        raise OutOfBudget(f"{led[day]} requests today (cap {DAILY_CAP}); re-run tomorrow (UTC)")
    led = {day: led.get(day, 0) + 1}
    LEDGER.write_text(json.dumps(led))
    wait = _last[0] + GAP - time.monotonic()
    if wait > 0:
        time.sleep(wait)
    _last[0] = time.monotonic()


def get(url, tries=3):
    for i in range(tries):
        spend()
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read(), r.headers.get_content_type()
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError) as e:
            code = getattr(e, "code", None)
            if code == 429:
                raise OutOfBudget(f"Openverse says too many requests (429): {e}") from e
            if code in (400, 401, 403, 404) or i == tries - 1:
                raise
            time.sleep(15 * (i + 1))
    raise RuntimeError("unreachable")


def search(q, n):
    params = {"q": q, "page_size": n, "mature": "false"}
    body, _ = get(API + "?" + urllib.parse.urlencode(params))
    return json.loads(body)["results"]


def cmd_fetch(args):
    todo = list(anchors(args.lang))
    done = errors = 0
    for i, (lang, _it, a) in enumerate(todo, 1):
        out = ATOMS / lang / "photos" / "cand" / a["audio"]
        if (out / "cand.json").exists():
            continue
        q = QUERY.get(a["word"]) or emoji_name(a["pic"])
        try:
            results = search(q, args.n)
        except OutOfBudget as e:
            print(f"  stopping: {e}", file=sys.stderr)
            break
        except Exception as e:  # noqa: BLE001 — report, carry on; a re-run resumes
            print(f"  ! {lang} {a['word']} ({q}): {e}", file=sys.stderr)
            errors += 1
            continue
        out.mkdir(parents=True, exist_ok=True)
        cands = []
        for j, r in enumerate(results, 1):
            try:
                data, ctype = get(r["thumbnail"], tries=1)
            except OutOfBudget:
                break
            except Exception:  # noqa: BLE001 — a missing thumbnail just drops that candidate
                continue
            name = f"{j}.{EXT.get(ctype, 'jpg')}"
            (out / name).write_bytes(data)
            cands.append({"file": name, "source": r.get("source"), "title": r.get("title"),
                          "page": r.get("foreign_landing_url")})
        if not cands:  # nothing came back: leave it unmarked so a re-run tries again
            print(f"  ! {lang} {a['word']} ({q}): no candidates", file=sys.stderr)
            errors += 1
            continue
        (out / "cand.json").write_text(json.dumps({"word": a["word"], "q": q, "cands": cands},
                                                  ensure_ascii=False, indent=1), encoding="utf-8")
        done += 1
        srcs = sorted({c["source"] for c in cands})
        print(f"  [{i}/{len(todo)}] {lang} {a['word']} ({q}): {len(cands)} from {', '.join(srcs)}",
              flush=True)
    print(f"photos: {done} fetched, {errors} error(s)")
    return 1 if errors else 0


ENDONYM = {"ru": "рус", "ar": "عرب"}
SHELL = """<!DOCTYPE html>
<html lang="{lang}">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<meta name="robots" content="noindex">
<title>{lang} anchors · draft</title>
<link rel="stylesheet" href="/shared/base.css">
<link rel="stylesheet" href="/shared/radical-page.css">
<link rel="stylesheet" href="/draft/kangxi/radical.css">
</head>
<body class="bg-cream" data-set="atoms-{lang}">
<main class="kx-wrap">
<header class="kx-head">
  <h1>{endonym} · {n} <span class="kx-draft">draft · local only</span></h1>
</header>
<div id="kx"></div>
</main>
<div id="lb"><img alt=""><div class="lb-cap"></div></div>
<script src="/shared/base.js"></script>
<script src="/shared/gallery.js"></script>
</body>
</html>
"""


def draft_dir(lang):
    return ROOT / "draft" / "atoms" / lang


def cmd_gallery(args):
    by_lang = {}
    for lang, it, a in anchors(args.lang):
        imgs = []
        if a.get("art"):
            imgs.append({"id": "art", "file": f"/atoms/{lang}/{a['art']}", "tier": "keep",
                         "title": "our drawing", "credit": "lang-pages", "license": "ours", "source": ""})
        meta = ATOMS / lang / "photos" / "cand" / a["audio"] / "cand.json"
        cands = json.loads(meta.read_text(encoding="utf-8"))["cands"] if meta.exists() else []
        for x in cands:
            imgs.append({"id": "p" + x["file"].split(".")[0],
                         "file": f"/atoms/{lang}/photos/cand/{a['audio']}/{x['file']}", "tier": "pool",
                         "title": x.get("title") or "", "credit": x.get("source") or "",
                         "license": "personal use", "source": x.get("page") or ""})
        by_lang.setdefault(lang, []).append({
            "num": a["audio"], "glyph": a["word"], "letter": it["glyph"], "translit": a["translit"],
            "pic": a["pic"], "meaning": QUERY.get(a["word"]) or emoji_name(a["pic"]), "images": imgs})
    for lang, rows in by_lang.items():
        d = draft_dir(lang)
        d.mkdir(parents=True, exist_ok=True)
        (d / "gallery.json").write_text(json.dumps({"radicals": rows}, ensure_ascii=False, indent=1),
                                        encoding="utf-8")
        (d / "index.html").write_text(SHELL.format(lang=lang, endonym=ENDONYM.get(lang, lang), n=len(rows)),
                                      encoding="utf-8")
        nphot = sum(1 for r in rows if any(i["id"] != "art" for i in r["images"]))
        print(f"draft/atoms/{lang}/: {len(rows)} anchors, {nphot} with photos "
              f"→ http://localhost:8765/draft/atoms/{lang}/")
    return 0


def chosen(r, notes):
    """The anchor's photos to show, lead first: mirrors effective() in shared/gallery.js."""
    rn = notes.get("radicals", {}).get(r["num"], {})
    ann = rn.get("images", {})
    live = [{**im, "tier": ann.get(im["id"], {}).get("tier") or im["tier"]} for im in r["images"]]
    live = [im for im in live if im["tier"] != "drop"]
    lead = next((im for im in live if im["id"] == rn.get("lead")), None) \
        or next((im for im in live if im["tier"] == "keep"), None)
    keep = [im for im in live if im["tier"] == "keep" and im is not lead]
    return [im for im in ([lead] if lead else []) + keep if im["id"] != "art"]  # art comes from the deck


def cmd_apply(args):
    if args.notes and not args.lang:
        sys.exit("apply: a notes file needs --lang")
    for lang in [args.lang] if args.lang else sorted(ENDONYM):
        gal_path = draft_dir(lang) / "gallery.json"
        src = Path(args.notes) if args.notes else Path.home() / ".lang-pages" / "inbox" / f"atoms-{lang}-notes.json"
        if not gal_path.exists() or not src.exists():
            print(f"{lang}: skipped (no {gal_path if not gal_path.exists() else src})")
            continue
        notes = json.loads(src.read_text(encoding="utf-8"))
        pdir = ATOMS / lang / "photos"
        for old in pdir.glob("*.*"):
            if old.is_file() and old.name not in ("index.json",):
                old.unlink()
        index = {}
        for r in json.loads(gal_path.read_text(encoding="utf-8"))["radicals"]:
            files = []
            for im in chosen(r, notes):
                srcf = ROOT / im["file"].lstrip("/")
                name = f"{r['num']}-{im['id']}{srcf.suffix}"
                shutil.copyfile(srcf, pdir / name)
                files.append(name)
            if files:
                index[r["num"]] = files
        (pdir / "index.json").write_text(json.dumps(index, indent=1), encoding="utf-8")
        base = {k: v for k, v in notes.items() if k not in ("saved", "base")}
        base["merged"] = notes.get("saved", "")
        (draft_dir(lang) / "notes.json").write_text(json.dumps(base, ensure_ascii=False, indent=1),
                                                    encoding="utf-8")
        print(f"{lang}: {len(index)} anchor(s) with photos in atoms/{lang}/photos/index.json")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("fetch")
    f.add_argument("--lang")
    f.add_argument("--n", type=int, default=6)
    g = sub.add_parser("gallery")
    g.add_argument("--lang")
    a = sub.add_parser("apply")
    a.add_argument("--lang")
    a.add_argument("notes", nargs="?")
    args = ap.parse_args()
    return {"fetch": cmd_fetch, "gallery": cmd_gallery, "apply": cmd_apply}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())

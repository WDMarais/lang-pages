#!/usr/bin/env python3
"""Checking sentences by hand: the data behind the dev server's /review/sentences/ page.

data/sentences.py cuts and links every sentence and marks it `"checked": false`; a person
reads the cut, the links and the English and says ok, fix or drop. This module gives the
page what it shows and keeps what the user marks, outside the repo:

    paths.INBOX / sentence-checks.json   {"picks": {id: {"mark": "ok"|"fix"|"drop",
                                                         "note": "...", "text": "...", "at": "..."}}}

`text` is the sentence as it was when marked, so a sentence edited afterwards is not
marked checked on the strength of an older reading. The browser never writes
sentences.json: data/apply-sentence-checks.py does, for the ok rows only.

Groups: one per built deck (srs/decks/<name>.json, its sentence items) and one per `src`
for sentences in no deck (lesson:l07, …). A sentence can sit in several decks.
"""
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "data"))
import paths  # noqa: E402

CHECKS = "sentence-checks.json"
MARKS = ("ok", "fix", "drop", "")


def checks_path():
    return paths.INBOX / CHECKS


def load_checks():
    p = checks_path()
    return paths.read_json(p).get("picks", {}) if p.is_file() else {}


def save_check(sid, mark, note, text):
    if mark not in MARKS:
        raise ValueError(f"mark must be one of {MARKS}")
    picks = load_checks()
    if mark or note:
        picks[sid] = {"mark": mark, "note": note, "text": text,
                      "at": datetime.now().isoformat(timespec="seconds")}
    else:
        picks.pop(sid, None)
    paths.INBOX.mkdir(parents=True, exist_ok=True)
    dest = checks_path()
    tmp = dest.with_suffix(".tmp")
    paths.write_json(tmp, {"picks": picks})
    tmp.replace(dest)
    return dest


def _audio_index(root):
    """(lang, text) -> served clip path, from the sentence bank's manifest."""
    out = {}
    man = root / "audio" / "sent" / "manifest.json"
    if man.is_file():
        for name, v in paths.read_json(man).items():
            out[(name.split("-", 1)[0], v.get("text"))] = f"/audio/sent/{name}"
    return out


def snapshot(root=ROOT):
    sents = paths.read_json(root / "data" / "sentences.json")["sentences"]
    words = paths.read_json(root / "data" / "words.json")
    words = words if isinstance(words, list) else words.get("words", [])
    graph = sorted({w["surface"] for w in words if isinstance(w.get("surface"), str)})

    decks, in_deck = [], {}
    # Public decks, then the private ones behind the /class/ login (the addons checkout).
    deck_files = sorted((root / "srs" / "decks").glob("*.json")) \
        + sorted((root / "addons" / "lessons" / "web" / "decks").glob("*.json"))
    for p in deck_files:
        if p.name == "index.json":
            continue
        d = paths.read_json(p)
        items = d.get("items", [])
        dw = sorted({i["text"] for i in items if i.get("kind") == "word" and i.get("text")})
        ss = []
        for i in items:
            if i.get("kind") != "sentence":
                continue
            sid = i["id"][2:]
            ss.append(sid)
            in_deck.setdefault(sid, []).append({
                "deck": p.stem, "words": i.get("words", []), "others": i.get("others", []),
                "names": i.get("names"), "faces": i.get("faces", []),
                "photo": (i.get("photos") or [{}])[0].get("file"),
                "audio": i.get("audio")})
        decks.append({"name": p.stem, "title": d.get("title", p.stem), "lang": d.get("lang"),
                      "words": dw, "sentences": ss})

    audio = _audio_index(root)
    checks = load_checks()
    rows = []
    for s in sents:
        lang = s.get("lang", "")
        uses = in_deck.get(s["id"], [])
        clip = next((f"/audio/{u['audio']}.mp3" for u in uses if u.get("audio")), None)
        rows.append({
            "id": s["id"], "lang": lang, "text": s.get("text", ""), "en": s.get("en", ""),
            "src": s.get("src", ""), "checked": bool(s.get("checked")),
            "seg": [{k: t[k] for k in ("t", "w", "g", "py") if k in t} for t in s.get("seg", [])],
            "audio": clip or audio.get((lang, s.get("text"))),
            "decks": uses, "check": checks.get(s["id"])})
    srcs = sorted({r["src"] or "-" for r in rows if not r["decks"]})
    return {"decks": decks, "srcs": srcs, "graph": graph, "rows": rows,
            "checksFile": str(checks_path())}

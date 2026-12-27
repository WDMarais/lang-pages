#!/usr/bin/env python3
"""The learner's event log on the box: one append-only JSONL file per signed-in user.

shared/events.js keeps the log in localStorage; when the learner has signed in (owner
login, /api/login), it also sends each event here and merges in what is here, by event id,
so two devices schedule from one log. Signed out, nothing changes: localStorage only.

nginx (scripts/nginx.conf, `location ^~ /api/`) does the login and proxies here with the
user in X-Remote-User. This listens on localhost only and refuses a request without that
header, so it is never reachable unauthenticated. scripts/dev-server.py serves the same
routes locally as user "local".

    GET  /api/events          → {"user", "events": [...]}, in time order
    POST /api/events          {"events": [...]} → {"added", "total"}; ids already held are skipped
    GET  /api/login           sets the page's sync flag, then back to ?next= (default /srs/)
    POST /api/clips/<id>      an own-voice take (shared/clips.js), the body is the audio
    GET  /api/clips/<id>      that take back; stored under <store>/clips/<user>/
                              a recording-delete event {clip} posted to /api/events
                              removes that take's audio (deletes ride the log's sync)
    GET  /api/clips           {count, bytes, quota}: the user's stored takes, for the menu
                              (audio types only, 3 MB each, 500 MB per user, never overwritten)

    python3 scripts/srs-log-server.py [port]     # default 8790; LP_EVENTS_DIR sets the store
"""
import json
import os
import re
import sys
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

STORE = Path(os.environ.get("LP_EVENTS_DIR") or "/var/lib/lang-pages/events")
MAX_BODY = 4 * 1024 * 1024
MAX_EVENT = 16 * 1024
USER = re.compile(r"^[A-Za-z0-9_.-]{1,64}$")
CLIP = re.compile(r"^/api/clips/([a-z0-9]{1,16}-[a-z0-9]{1,16})$")
MAX_CLIP = 3 * 1024 * 1024
# Total clip storage per user (LP_CLIP_QUOTA_MB to change it): a new take past it gets 507.
CLIP_QUOTA = int(os.environ.get("LP_CLIP_QUOTA_MB", "500")) * 1024 * 1024
CLIP_EXT = {"audio/webm": "webm", "audio/ogg": "ogg", "audio/mp4": "m4a", "audio/mpeg": "mp3",
            "audio/wav": "wav"}
EXT_TYPE = {v: k for k, v in CLIP_EXT.items()}
_lock = threading.Lock()


def _file(store, user):
    if not USER.match(user or ""):
        raise PermissionError("no user")
    return store / f"{user}.jsonl"


def read(store, user):
    """Every stored event for user, in time order."""
    path = _file(store, user)
    if not path.exists():
        return []
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            out.append(json.loads(line))
        except ValueError:
            continue   # a torn last line from a crash: skip it, keep the rest
    out.sort(key=lambda e: e.get("t", 0))
    return out


def valid(e):
    return (isinstance(e, dict) and isinstance(e.get("id"), str) and 0 < len(e["id"]) <= 64
            and isinstance(e.get("kind"), str) and isinstance(e.get("t"), (int, float))
            and len(json.dumps(e, ensure_ascii=False)) <= MAX_EVENT)


def append(store, user, events):
    """Append the valid events whose ids aren't stored yet. Returns (added, total)."""
    path = _file(store, user)
    with _lock:
        have = {e.get("id") for e in read(store, user)}
        new = []
        for e in events:
            if valid(e) and e["id"] not in have:
                have.add(e["id"])
                new.append(e)
        if new:
            store.mkdir(parents=True, exist_ok=True)
            with path.open("a", encoding="utf-8") as f:
                for e in new:
                    f.write(json.dumps(e, ensure_ascii=False, separators=(",", ":")) + "\n")
        return len(new), len(have)


LOGIN_PAGE = """<!DOCTYPE html><meta charset="utf-8"><title>Signed in</title>
<script>localStorage.setItem('lp-sync', {user}); location.replace({next});</script>
<p>Signed in as {name}. <a href={next_attr}>Back</a></p>"""


def login_page(user, query):
    nxt = urllib.parse.parse_qs(query).get("next", ["/srs/"])[0]
    if not nxt.startswith("/") or nxt.startswith("//"):
        nxt = "/srs/"   # same-site paths only
    return LOGIN_PAGE.format(user=json.dumps(user), next=json.dumps(nxt), name=user,
                             next_attr=json.dumps(nxt)).encode()


def clip_dir(store, user):
    _file(store, user)   # checks the user name
    return store / "clips" / user


def clip_usage(folder):
    files = [f for f in folder.iterdir() if f.is_file() and not f.name.startswith(".")] \
        if folder.exists() else []
    return len(files), sum(f.stat().st_size for f in files)


def drop_deleted_clips(store, user, events):
    """A recording-delete event removes that take's audio (the id is never reused)."""
    folder = clip_dir(store, user)
    for e in events:
        cid = e.get("clip") if isinstance(e, dict) and e.get("kind") == "recording-delete" else None
        if isinstance(cid, str) and CLIP.match("/api/clips/" + cid) and folder.exists():
            for f in folder.glob(cid + ".*"):
                f.unlink(missing_ok=True)


def clip(h, method, user, store, cid):
    """POST stores a take's audio (once: a clip id is never overwritten), GET serves it."""
    folder = clip_dir(store, user)
    have = sorted(folder.glob(cid + ".*")) if folder.exists() else []
    if method == "GET":
        if not have:
            h.send_error(404)
            return True
        body = have[0].read_bytes()
        h.send_response(200)
        h.send_header("Content-Type", EXT_TYPE.get(have[0].suffix[1:], "application/octet-stream"))
        h.send_header("Cache-Control", "private, max-age=31536000, immutable")
        h.send_header("X-Content-Type-Options", "nosniff")   # served as audio, never sniffed
        h.send_header("Content-Length", str(len(body)))
        h.end_headers()
        h.wfile.write(body)
        return True
    if method == "POST":
        size = int(h.headers.get("Content-Length") or 0)
        ext = CLIP_EXT.get((h.headers.get("Content-Type") or "").split(";")[0].strip().lower())
        if not ext:
            h.send_error(415, "audio only")
            return True
        if not 0 < size <= MAX_CLIP:
            h.send_error(413 if size else 400)
            return True
        data = h.rfile.read(size)
        if not have:
            if clip_usage(folder)[1] + size > CLIP_QUOTA:
                h.send_error(507, "clip storage full")
                return True
            folder.mkdir(parents=True, exist_ok=True)
            tmp = folder / f".{cid}.tmp"
            tmp.write_bytes(data)
            tmp.rename(folder / f"{cid}.{ext}")
        return _json(h, {"clip": cid, "stored": not have})
    h.send_error(405)
    return True


def handle(h, method, user, store):
    """Serve one /api/ request on handler h (shared by this server and the dev server).
    Returns False when the path isn't an /api/ route."""
    path, _, query = h.path.partition("?")
    m = CLIP.match(path)
    if path not in ("/api/events", "/api/login", "/api/clips") and not m:
        return False
    if not USER.match(user or ""):
        h.send_error(401, "no user")
        return True
    if m:
        return clip(h, method, user, store, m.group(1))
    if path == "/api/clips" and method == "GET":
        count, used = clip_usage(clip_dir(store, user))
        return _json(h, {"count": count, "bytes": used, "quota": CLIP_QUOTA})
    if path == "/api/login" and method == "GET":
        body = login_page(user, query)
        h.send_response(200)
        h.send_header("Content-Type", "text/html; charset=utf-8")
        h.send_header("Cache-Control", "no-store")
        h.send_header("Content-Length", str(len(body)))
        h.end_headers()
        h.wfile.write(body)
        return True
    if path == "/api/events" and method == "GET":
        return _json(h, {"user": user, "events": read(store, user)})
    if path == "/api/events" and method == "POST":
        size = int(h.headers.get("Content-Length") or 0)
        if not 0 < size <= MAX_BODY:
            h.send_error(413 if size else 400)
            return True
        try:
            body = json.loads(h.rfile.read(size))
            events = body.get("events") if isinstance(body, dict) else None
            if not isinstance(events, list):
                raise ValueError('no "events" list')
        except ValueError as e:
            h.send_error(400, str(e))
            return True
        added, total = append(store, user, events)
        drop_deleted_clips(store, user, events)
        return _json(h, {"added": added, "total": total})
    h.send_error(405)
    return True


def _json(h, obj):
    out = json.dumps(obj, ensure_ascii=False).encode()
    h.send_response(200)
    h.send_header("Content-Type", "application/json; charset=utf-8")
    h.send_header("Cache-Control", "no-store")
    h.send_header("Content-Length", str(len(out)))
    h.end_headers()
    h.wfile.write(out)
    return True


class Handler(BaseHTTPRequestHandler):
    def _go(self, method):
        if not handle(self, method, self.headers.get("X-Remote-User"), STORE):
            self.send_error(404)

    def do_GET(self):
        self._go("GET")

    def do_POST(self):
        self._go("POST")


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8790
    with ThreadingHTTPServer(("127.0.0.1", port), Handler) as httpd:
        print(f"srs log on 127.0.0.1:{port}, store {STORE}", flush=True)
        httpd.serve_forever()


if __name__ == "__main__":
    main()

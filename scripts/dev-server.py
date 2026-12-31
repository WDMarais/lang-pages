#!/usr/bin/env python3
"""The local dev server: `python3 -m http.server` plus the site's page routes.

Some pages are one template serving many URLs (/kangxi/9/ and /kangxi/人/ both serve
kangxi/radical.html), which nginx does with a rewrite (scripts/nginx.conf). A plain
static server can't, so this mirrors those rules: a path matching a ROUTE that isn't
a real file gets the route's template. Everything else is served as http.server
would. No auth: /draft/ is open locally, as before. Every response says `no-cache`,
like nginx, so an edited file shows on a plain reload.

One write, local only (nginx has no such route, so the live page falls back to a
download): POST /draft/kangxi/notes saves the draft gallery's notes to the review
inbox (paths.INBOX, outside the repo). It never touches draft/kangxi/notes.json —
that is merged after review, by data/draft-notes.py. The other INBOX_FILES routes
(atoms notes) and every pick page's POST /draft/<name>/picks save the same way.

/review/ (local only too) is the branch review across the parallel worktrees: what each
one changed, radical by radical, with the session's questions; picks are POSTed to
/review/picks. The diff and the files are scripts/review.py's. /review/sentences/ is the
hand check of data/sentences.json's unchecked sentences: GET /review/sentences/api, marks
POSTed to /review/sentences/check (scripts/sentence_check.py; data/apply-sentence-checks.py
applies them).

    python3 scripts/dev-server.py            # :8765, the repo root
    python3 scripts/dev-server.py 9000
"""
import functools
import importlib.util
import json
import re
import sys
import urllib.parse
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "data"))
import paths  # noqa: E402  (data/ isn't a package; the one shared path lives there)

sys.path.insert(0, str(ROOT / "scripts"))
import review  # noqa: E402
import sentence_check  # noqa: E402

# The /api/ event-log routes (scripts/srs-log-server.py, behind the owner login on the box);
# here every request is user "local", stored beside the inbox.
_spec = importlib.util.spec_from_file_location("srs_log", ROOT / "scripts" / "srs-log-server.py")
srs_log = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(srs_log)
EVENTS = paths.INBOX.parent / "events"

INBOX_FILES = {
    "/draft/kangxi/notes": "kangxi-notes.json",
    "/draft/atoms/ru/notes": "atoms-ru-notes.json",   # scripts/fetch-anchor-photos.py apply
    "/draft/atoms/ar/notes": "atoms-ar-notes.json",
}
# Pick pages: POST /draft/<name>/picks → <name>-picks.json, for any draft/<name>/ dir
# (the shared Commons pick page, /shared/pick.js; /jie-mian/'s photo + SVG picks).
PICKS_ROUTE = re.compile(r"^/draft/([a-z0-9-]+)/picks$")
# Each inbox body must carry its object: "radicals" (the notes routes) or "picks".
MAX_BODY = 4 * 1024 * 1024

# (pattern, template) — keep in step with the matching locations in scripts/nginx.conf.
ROUTES = [
    (re.compile(r"^/kangxi/[^/.]+/?$"), "/kangxi/radical.html"),
    (re.compile(r"^/draft/kangxi/[0-9]+/?$"), "/draft/kangxi/radical.html"),
    (re.compile(r"^/review/?$"), "/tools/review/index.html"),   # dev only, not in nginx
    (re.compile(r"^/review/sentences/?$"), "/tools/review/sentences.html"),   # dev only
]


# The private checkouts, at the paths nginx aliases them to (no login locally).
ALIASES = [
    ("/class/", "/addons/lessons/web/"),
    ("/wk/", "/addons/wanikani/web/"),
    ("/pd/", "/addons/pandanese/web/"),
]


class Handler(SimpleHTTPRequestHandler):
    def route(self):
        """Point self.path at a route's template when the request names no real file."""
        path, sep, query = self.path.partition("?")
        for served, folder in ALIASES:
            if path.startswith(served):
                path = folder + path[len(served):]
                self.path = path + sep + query
        local = urllib.parse.unquote(path)
        for pattern, template in ROUTES:
            if pattern.match(local) and not (ROOT / local.lstrip("/")).is_file():
                self.path = template + sep + query
                return

    def end_headers(self):
        # Revalidate every file, as nginx's `no-cache` does live. Without a Cache-Control
        # header the browser guesses a freshness window from Last-Modified and keeps
        # serving an old shared/lesson.js after an edit, until a hard reload.
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def send_json(self, obj, code=200):
        out = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(out)))
        self.end_headers()
        self.wfile.write(out)

    def do_GET(self):
        if srs_log.handle(self, "GET", "local", EVENTS):
            return
        if self.path.partition("?")[0] == "/review/api":
            return self.send_json(review.snapshot(ROOT))
        if self.path.partition("?")[0] == "/review/sentences/api":
            return self.send_json(sentence_check.snapshot(ROOT))
        self.route()
        super().do_GET()

    def do_HEAD(self):
        self.route()
        super().do_HEAD()

    def do_POST(self):
        if srs_log.handle(self, "POST", "local", EVENTS):
            return
        if self.path.partition("?")[0] == "/review/picks":
            return self.post_pick()
        if self.path.partition("?")[0] == "/review/sentences/check":
            return self.post_sentence_check()
        route = self.path.partition("?")[0]
        name, key = INBOX_FILES.get(route), "radicals"
        m = PICKS_ROUTE.match(route)
        if m and (ROOT / "draft" / m[1]).is_dir():
            name, key = f"{m[1]}-picks.json", "picks"
        if not name:
            return self.send_error(404)
        size = int(self.headers.get("Content-Length") or 0)
        if not 0 < size <= MAX_BODY:
            return self.send_error(413 if size else 400)
        try:
            body = json.loads(self.rfile.read(size))
            if not isinstance(body, dict) or not isinstance(body.get(key), dict):
                raise ValueError(f'no "{key}" object')
        except ValueError as e:
            return self.send_error(400, str(e))
        paths.INBOX.mkdir(parents=True, exist_ok=True)
        dest = paths.INBOX / name
        tmp = dest.with_suffix(".tmp")
        paths.write_json(tmp, body)
        tmp.replace(dest)
        out = json.dumps({"path": str(dest)}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(out)))
        self.end_headers()
        self.wfile.write(out)


    def post_pick(self):
        size = int(self.headers.get("Content-Length") or 0)
        if not 0 < size <= 64 * 1024:
            return self.send_error(413 if size else 400)
        try:
            b = json.loads(self.rfile.read(size))
            path = review.save_pick(str(b["worktree"]), int(b["num"]), str(b.get("pick") or ""),
                                    str(b.get("note") or ""), ROOT)
        except (ValueError, KeyError, TypeError) as e:
            return self.send_error(400, str(e))
        self.send_json({"path": str(path)})

    def post_sentence_check(self):
        size = int(self.headers.get("Content-Length") or 0)
        if not 0 < size <= 64 * 1024:
            return self.send_error(413 if size else 400)
        try:
            b = json.loads(self.rfile.read(size))
            path = sentence_check.save_check(str(b["id"]), str(b.get("mark") or ""),
                                             str(b.get("note") or ""), str(b.get("text") or ""))
        except (ValueError, KeyError, TypeError) as e:
            return self.send_error(400, str(e))
        self.send_json({"path": str(path)})


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    handler = functools.partial(Handler, directory=str(ROOT))
    with ThreadingHTTPServer(("", port), handler) as httpd:
        print(f"lang-pages dev server on http://localhost:{port}/ (root {ROOT})", flush=True)
        httpd.serve_forever()


if __name__ == "__main__":
    main()

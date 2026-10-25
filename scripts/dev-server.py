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
that is merged after review, by data/draft-notes.py.

    python3 scripts/dev-server.py            # :8765, the repo root
    python3 scripts/dev-server.py 9000
"""
import functools
import json
import re
import sys
import urllib.parse
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "data"))
import paths  # noqa: E402  (data/ isn't a package; the one shared path lives there)

INBOX_FILES = {"/draft/kangxi/notes": "kangxi-notes.json"}
MAX_BODY = 4 * 1024 * 1024

# (pattern, template) — keep in step with the matching locations in scripts/nginx.conf.
ROUTES = [
    (re.compile(r"^/kangxi/[^/.]+/?$"), "/kangxi/radical.html"),
    (re.compile(r"^/draft/kangxi/[0-9]+/?$"), "/draft/kangxi/radical.html"),
]


class Handler(SimpleHTTPRequestHandler):
    def route(self):
        """Point self.path at a route's template when the request names no real file."""
        path, sep, query = self.path.partition("?")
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

    def do_GET(self):
        self.route()
        super().do_GET()

    def do_HEAD(self):
        self.route()
        super().do_HEAD()

    def do_POST(self):
        name = INBOX_FILES.get(self.path.partition("?")[0])
        if not name:
            return self.send_error(404)
        size = int(self.headers.get("Content-Length") or 0)
        if not 0 < size <= MAX_BODY:
            return self.send_error(413 if size else 400)
        try:
            body = json.loads(self.rfile.read(size))
            if not isinstance(body, dict) or not isinstance(body.get("radicals"), dict):
                raise ValueError('no "radicals" object')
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


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    handler = functools.partial(Handler, directory=str(ROOT))
    with ThreadingHTTPServer(("", port), handler) as httpd:
        print(f"lang-pages dev server on http://localhost:{port}/ (root {ROOT})", flush=True)
        httpd.serve_forever()


if __name__ == "__main__":
    main()

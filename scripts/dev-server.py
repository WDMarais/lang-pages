#!/usr/bin/env python3
"""The local dev server: `python3 -m http.server` plus the site's page routes.

Some pages are one template serving many URLs (/kangxi/9/ and /kangxi/人/ both serve
kangxi/radical.html), which nginx does with a rewrite (scripts/nginx.conf). A plain
static server can't, so this mirrors those rules: a path matching a ROUTE that isn't
a real file gets the route's template. Everything else is served as http.server
would. No auth: /draft/ is open locally, as before.

    python3 scripts/dev-server.py            # :8765, the repo root
    python3 scripts/dev-server.py 9000
"""
import functools
import re
import sys
import urllib.parse
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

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

    def do_GET(self):
        self.route()
        super().do_GET()

    def do_HEAD(self):
        self.route()
        super().do_HEAD()


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    handler = functools.partial(Handler, directory=str(ROOT))
    with ThreadingHTTPServer(("", port), handler) as httpd:
        print(f"lang-pages dev server on http://localhost:{port}/ (root {ROOT})", flush=True)
        httpd.serve_forever()


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Verify the live site serves exactly what the given git ref contains — plus the
audio banks, which aren't in git and are checked against the local disk instead.

nginx serves /var/www/lang-pages — a git clone — so a deploy is a pull plus an
rsync of the audio banks (scripts/deploy.sh). When either is skipped, drift is
not always loud: a file added since
the last pull 404s, but a file *modified* since then still returns 200 with
stale bytes. The silent case is the one this catches.

Compares content hashes, not sizes: the CN clips collide on size often enough
that a size check is no check at all (heng2/na4 are both 10656 bytes). The hash
we compare against is the ref's blob objectname, and git's blob hash of the
downloaded bytes must equal it — recomputed locally (no git call per file), which
is exact here because the repo has no .gitattributes filters.

Also asserts a cache-policy invariant, because content drift is not the only silent
deploy bug: a stale-bytes check passes green while browsers still run week-old code
if that code was served `Cache-Control: immutable` under a stable filename (the
2026-07-19 dossier bug). So any mutable app asset — anything NOT under audio/ —
served `immutable` is flagged. This is the one class of drift the byte-hash sweep
is blind to, since it fetches without a prior immutable cache entry of its own.

Also asserts every clip a review deck points at exists: each `audio` key in the ref's
srs/decks/*.json must be a clip in the local bank (audio/<key>.mp3), which the box is
then checked against. A deck built without its clips otherwise ships a card whose audio
404s, with every byte check green (the 2026-12-28 can-ting #hear cards: NOCLIP).

Gentle on the box: keep-alive connections are reused (one per worker thread), so
a full sweep opens ~JOBS connections rather than a fresh TCP+TLS handshake per
file — the actual cost of a 1000-file check against a small instance.

Two modes. The default is the FAST one (seconds): a single SSH call reports the box
checkout's HEAD, its worktree status, and a sha1 of every shipped-from-disk file
(audio banks, draft and referent images), compared here against REF and the local disk — then a
small HTTP sample (gated routes, private paths, one file per top-dir+extension)
checks what nginx actually serves, the cache invariant included. The full HTTP sweep
(--http, ~90s) downloads every file instead; it is what a glob or a localhost HOST uses.

  python3 scripts/check-deploy.py                        # fast: SSH hashes + HTTP sample
  python3 scripts/check-deploy.py --http                 # full sweep: download + hash everything
  python3 scripts/check-deploy.py 'audio/cn/*.mp3'       # any glob (full sweep, matched vs the ref's paths)
  HOST=localhost:8765 python3 scripts/check-deploy.py    # point at the dev server (full sweep)

Env: HOST (default: DOMAIN in scripts/site.conf), REF (default origin/main), JOBS (default 24),
SSH_HOST (default ubuntu@DOMAIN), KEY (default ~/.ssh/wdmarais-dev.pem).
Exit: 0 all match (or only auth-gated paths, reported but unverifiable) · 1 drift
found, a PRIVATE path (course data) served instead of 404'd, or a GATED route
(the add-on pages) answering without a login · 2 no tracked file
matched the patterns.

Ported from the original bash version, whose two bugs were both shell footguns:
ls-tree does not accept glob pathspecs (so patterns are matched in-process), and
it C-quotes non-ASCII paths by default (dropping every CJK-named file) — handled
here by fnmatch and core.quotePath=false respectively.
"""
import fnmatch
import hashlib
import json
import http.client
import os
import subprocess
import sys
import threading
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

# scripts/ -> repo root. Mirrors data/paths.py's idiom; not imported from it,
# since deploy tooling deliberately does not reach into the data pipeline.
ROOT = Path(__file__).resolve().parents[1]

# audio banks + page data + the app code/shell — the code globs are cheap to sweep
# and are what exercises the cache-policy invariant (a mutable asset served immutable).
DEFAULT_PATTERNS = ["audio/*.mp3", "*.json", "*.js", "*.css", "*.html",
                    "*.webp", "*.svg", "*.png", "*.jpg"]
# The site audio banks (audio/{cn,jp,kana,sent}/) are gitignored generated clips, so
# they're checked against the local disk instead of the ref (bank_clips). Lesson-dir
# audio (xi-zhuang/audio/…) is still tracked and matches neither.
BANK = "audio/*.mp3"
BANK_GLOB = "audio/*/*.mp3"
# Deliberately NOT served (nginx 404s them: course data, build input only). The add-ons
# are their own repo cloned at addons/ (gitignored here), so their paths come from that
# checkout — see private_items. Inverted check: these must 404 — a 200 is a leak.
PRIVATE = ["addons/*"]
ADDONS = ROOT / "addons"
# Served, but only behind the owner-only login (the add-on pages, scripts/nginx.conf):
# without credentials each must answer 401. Probed as extra routes, not tracked paths.
GATED = ["wk/", "wk/deck.json", "pd/", "pd/deck.json", "class/", "class/l06-bu-man/cards.json",
         "draft/kangxi/", "draft/kangxi/gallery.json", "draft/kangxi/85/",
         "api/events", "api/login", "api/clips/x-y", "api/clips"]
# Bare route names that must answer 301 to the slashed route (nginx `location =` for the
# alias routes; nginx's own directory redirect for the rest). A 404 here is a typed URL
# that dead-ends.
SLASHLESS = ["wk", "pd", "class", "draft", "author"]
# Page routes nginx serves from one template (scripts/nginx.conf rewrites): each must
# answer 200 with exactly the template's bytes. A number, a glyph, and a glyph without
# the trailing slash — so a missing or broken rewrite shows as MISSING / STALE.
ROUTED = {"kangxi/9/": "kangxi/radical.html", "kangxi/人/": "kangxi/radical.html",
          "kangxi/人": "kangxi/radical.html"}
# Shipped by deploy.sh's rsync from this disk, not by git: the fast mode hashes these
# on both ends. (Draft images are gated, so the HTTP sweep could never verify them.)
DISK_GLOBS = [BANK_GLOB, "draft/kangxi/img/*", "shared/referents/*"]
DEST = "/var/www/lang-pages"
UA = "lang-pages-check-deploy (+https://github.com/WDMarais/lang-pages)"

# One keep-alive connection per worker thread, reused across the files that
# thread handles. Thread-local because http.client connections are not safe to
# share across threads.
_local = threading.local()


def git_blob_sha1(data):
    """The objectname `git hash-object` gives these bytes: sha1 of the blob
    header + content. Equals ls-tree's %(objectname) for an unfiltered blob."""
    h = hashlib.sha1()
    h.update(b"blob %d\0" % len(data))
    h.update(data)
    return h.hexdigest()


def tracked(ref, cwd=ROOT):
    """(objectname, path) for every tracked path in `ref` of the repo at cwd.
    core.quotePath=false so non-ASCII paths arrive as literal UTF-8, not C-quoted
    octal — otherwise every CJK-named file silently misses the globs."""
    proc = subprocess.run(
        ["git", "-c", "core.quotePath=false", "ls-tree", "-r",
         "--format=%(objectname) %(path)", ref],
        cwd=cwd, capture_output=True, text=True, check=True)
    return [tuple(line.split(" ", 1)) for line in proc.stdout.splitlines() if line]


def bank_clips():
    """(objectname, path) for every audio-bank clip on THIS disk. The banks are not in
    git (gen-audio's local cache, shipped by deploy.sh's rsync), so the reference is
    the local file, hashed the way git would — the box must serve these bytes."""
    return [(git_blob_sha1(f.read_bytes()), f.relative_to(ROOT).as_posix())
            for f in sorted(ROOT.glob(BANK_GLOB))]


def expected(ref, patterns):
    """Paths matching a pattern: bank clips from local disk, everything else tracked
    in `ref`. `*` in a pattern spans '/' (fnmatch, like the original bash [[ == ]])."""
    items = [it for it in tracked(ref) if not fnmatch.fnmatchcase(it[1], BANK)]
    return [(obj, path) for obj, path in items + bank_clips()
            if any(fnmatch.fnmatchcase(path, p) for p in patterns)]


def deck_audio_gaps(ref):
    """NOCLIP lines: an `audio` key in one of the ref's review decks (srs/decks/*.json,
    at any depth) with no clip in the local bank. The bank sweep only compares the box
    with this disk, so a clip that was never generated is invisible to it."""
    problems = []
    for _, path in tracked(ref):
        if not fnmatch.fnmatchcase(path, "srs/decks/*.json"):
            continue
        blob = subprocess.run(["git", "show", f"{ref}:{path}"], cwd=ROOT,
                              capture_output=True, check=True).stdout
        keys, todo = set(), [json.loads(blob)]
        while todo:
            o = todo.pop()
            if isinstance(o, dict):
                for k, v in o.items():
                    if k == "audio" and isinstance(v, str):
                        keys.add(v)
                    else:
                        todo.append(v)
            elif isinstance(o, list):
                todo.extend(o)
        problems += [f"NOCLIP     audio/{k}.mp3  ({path} points at it; no such clip here)"
                     for k in sorted(keys) if not (ROOT / "audio" / f"{k}.mp3").exists()]
    # The private decks (addons checkout, behind the /class/ login) use the same bank.
    # A key starting with "/" is a clip of the class page's own, not a bank clip.
    for p in sorted((ROOT / "addons" / "lessons" / "web" / "decks").glob("*.json")):
        deck = json.loads(p.read_text())
        if not isinstance(deck, dict):  # index.json is a list of deck names
            continue
        keys = {it["audio"] for it in deck.get("items", [])
                if isinstance(it.get("audio"), str) and not it["audio"].startswith("/")}
        problems += [f"NOCLIP     audio/{k}.mp3  (addons/{p.relative_to(ROOT / 'addons')} points at it; no such clip here)"
                     for k in sorted(keys) if not (ROOT / "audio" / f"{k}.mp3").exists()]
    return problems


def routed_items(ref):
    """(the template's objectname, route) per ROUTED entry: probe() fetches the route
    and compares it with the template as committed in `ref`."""
    obj = dict((path, o) for o, path in tracked(ref))
    missing = sorted({t for t in ROUTED.values() if t not in obj})
    if missing:
        raise SystemExit(f"ROUTED template(s) not tracked in {ref}: {', '.join(missing)}")
    return [(obj[template], route) for route, template in ROUTED.items()]


def private_items():
    """Every file of the add-ons checkout (its HEAD), as addons/<path> — each must 404.
    Empty when no add-ons are checked out here: then there is nothing to leak-test."""
    if not (ADDONS / ".git").exists():
        return []
    return [(obj, f"addons/{path}") for obj, path in tracked("HEAD", ADDONS)]


def _connection(scheme, host):
    """This thread's live connection, opened on first use and kept for reuse."""
    conn = getattr(_local, "conn", None)
    if conn is not None:
        return conn
    hostname, _, port = host.partition(":")
    if scheme == "https":
        conn = http.client.HTTPSConnection(hostname, int(port) if port else 443, timeout=30)
    else:
        conn = http.client.HTTPConnection(hostname, int(port) if port else 80, timeout=30)
    _local.conn = conn
    return conn


def _drop():
    """Discard this thread's connection (closed/broken); the next call reopens."""
    conn = getattr(_local, "conn", None)
    if conn is not None:
        conn.close()
        _local.conn = None


def probe(scheme, host, ref, item):
    """Fetch one path over the thread's keep-alive connection; return the list of
    problems found for it (empty if clean): a drift line (MISSING / STALE) and/or a
    cache-policy line (IMMUTABLE). One retry, on connection errors only: a server may
    close an idle keep-alive connection mid-sweep, which must not read as drift — but
    a genuinely-down box is not re-hit per file."""
    obj, path = item
    target = "/" + urllib.parse.quote(path, safe="/")
    code = body = cache_control = None
    for attempt in (0, 1):
        try:
            conn = _connection(scheme, host)
            conn.request("GET", target, headers={"User-Agent": UA})
            resp = conn.getresponse()
            cache_control = resp.getheader("Cache-Control") or ""
            body = resp.read()  # drain fully so the connection stays reusable
            code = resp.status
            break
        except (OSError, http.client.HTTPException):
            _drop()
            if attempt == 0:
                time.sleep(0.25)
                continue
            return [f"MISSING    {path}  (HTTP 000)"]
    if any(fnmatch.fnmatchcase(path, p) for p in PRIVATE):
        return [] if code == 404 else [f"EXPOSED    {path}  (HTTP {code}, must be 404)"]
    # Auth-gated paths (the /author/ tool) challenge before nginx serves the file,
    # so an unauthenticated fetch gets 401/403 whether the file is present or not.
    # That is not drift: report it, but don't verify content and don't fail on it.
    if code in (401, 403):
        return [f"PROTECTED  {path}  (HTTP {code}, auth-gated -- content not verified)"]
    if code != 200:
        return [f"MISSING    {path}  (HTTP {code})"]
    problems = []
    if git_blob_sha1(body) != obj:
        src = "the local bank" if fnmatch.fnmatchcase(path, BANK) else ref
        problems.append(f"STALE      {path}  (200, but content differs from {src})")
    # Cache invariant: only the audio banks may be pinned; a mutable app asset served
    # `immutable` never revalidates, so a returning browser runs stale bytes forever.
    if not path.startswith("audio/") and "immutable" in cache_control.lower():
        problems.append(f"IMMUTABLE  {path}  (Cache-Control: {cache_control})")
    return problems


def probe_gated(scheme, host, route):
    """A GATED route must challenge (401) an unauthenticated fetch; anything else —
    200 above all — means the private login isn't guarding it."""
    try:
        conn = _connection(scheme, host)
        conn.request("GET", "/" + route, headers={"User-Agent": UA})
        resp = conn.getresponse()
        resp.read()
        code = resp.status
    except (OSError, http.client.HTTPException):
        _drop()
        code = "000"
    return [] if code == 401 else [f"UNGATED    /{route}  (HTTP {code}, must be 401)"]


def probe_slashless(scheme, host, route):
    """A SLASHLESS route must redirect (301) to `/<route>/`, not 404."""
    try:
        conn = _connection(scheme, host)
        conn.request("GET", "/" + route, headers={"User-Agent": UA})
        resp = conn.getresponse()
        resp.read()
        code, loc = resp.status, resp.getheader("Location", "")
    except (OSError, http.client.HTTPException):
        _drop()
        code, loc = "000", ""
    if code == 301 and urllib.parse.urlsplit(loc).path == f"/{route}/":
        return []
    return [f"NOSLASH    /{route}  (HTTP {code}{' → ' + loc if loc else ''}, must be 301 → /{route}/)"]


def probe_routes(pool, scheme, host):
    """The GATED and SLASHLESS route probes, as problem lines."""
    out = [p for res in pool.map(lambda r: probe_gated(scheme, host, r), GATED) for p in res]
    return out + [p for res in pool.map(lambda r: probe_slashless(scheme, host, r), SLASHLESS) for p in res]


def disk_hashes():
    """{path: sha1} for every shipped-from-disk file here (DISK_GLOBS)."""
    return {f.relative_to(ROOT).as_posix(): hashlib.sha1(f.read_bytes()).hexdigest()
            for g in DISK_GLOBS for f in sorted(ROOT.glob(g)) if f.is_file()}


# One round trip: HEADs, then tracked-file modifications, then sha1sum of the disk-
# shipped files. Sections split on a marker line no path can equal.
REMOTE = f"""set -e; cd {DEST}
git rev-parse HEAD; git -C addons rev-parse HEAD 2>/dev/null || echo none
echo @@; git status --porcelain --untracked-files=no
echo @@; find audio -mindepth 2 -maxdepth 2 -type f -name '*.mp3' -print0 | xargs -0 -r sha1sum
find draft/kangxi/img shared/referents -type f -print0 2>/dev/null | xargs -0 -r sha1sum"""


def box_state(ssh_host, key):
    """(head, addons_head, dirty_lines, {path: sha1}) as the box sees its checkout."""
    proc = subprocess.run(["ssh", "-i", key, "-o", "BatchMode=yes", ssh_host, REMOTE],
                          capture_output=True, text=True, timeout=120)
    if proc.returncode != 0:
        raise SystemExit(f"ssh to {ssh_host} failed ({proc.returncode}): {proc.stderr.strip()}")
    heads, status, sums = proc.stdout.split("@@\n")
    head, addons_head = heads.split()
    files = {}
    for line in sums.splitlines():
        digest, _, path = line.partition("  ")
        files[path] = digest
    return head, addons_head, [ln for ln in status.splitlines() if ln], files


def rev(ref, cwd=ROOT):
    return subprocess.run(["git", "rev-parse", ref], cwd=cwd, capture_output=True,
                          text=True, check=True).stdout.strip()


def sample(items):
    """One item per (top-level dir, extension): enough to see that nginx serves the
    checkout and that each location block's cache policy holds, without the sweep."""
    seen, out = set(), []
    for obj, path in items:
        top = path.split("/", 1)[0] if "/" in path else ""
        key = (top, path.rsplit(".", 1)[-1])
        if key not in seen:
            seen.add(key)
            out.append((obj, path))
    return out


def fast(host, ref, ssh_host, key, jobs):
    """Box-side hashes over one SSH call, plus a small HTTP sample. Problem lines."""
    want_head = rev(ref)
    head, addons_head, dirty, box = box_state(ssh_host, key)
    problems = []
    if head != want_head:
        problems.append(f"BEHIND     checkout at {head[:10]}, {ref} is {want_head[:10]}")
    if (ADDONS / ".git").exists() and addons_head != (want := rev(ref, ADDONS)):
        problems.append(f"BEHIND     addons at {addons_head[:10]}, {ref} is {want[:10]}")
    problems += [f"DIRTY      {ln[3:]}  (modified on the box: {ln[:2].strip()})" for ln in dirty]
    local = disk_hashes()
    for path, digest in local.items():
        if path not in box:
            problems.append(f"MISSING    {path}  (not on the box)")
        elif box[path] != digest:
            problems.append(f"STALE      {path}  (differs from the local disk)")
    problems += [f"EXTRA      {p}  (on the box, not on the local disk)" for p in box if p not in local]

    items = expected(ref, DEFAULT_PATTERNS)
    probes = sample(items) + routed_items(ref) + private_items()
    # A git-shipped file is verified by the checkout as a whole (HEAD == ref, no tracked
    # file modified), not hashed one by one — so it is counted here, not in `local`.
    n_git = len(tracked(ref))
    print(f"==> box {head[:10]} vs {ref}: {n_git} git-shipped files (by HEAD + clean status);"
          f" {len(local)} disk-shipped files hashed; HTTP sample of {len(probes)} files"
          f" (+{len(GATED)} gated, {len(SLASHLESS)} slashless routes) on {host}")
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        problems += [p for res in pool.map(lambda it: probe("https", host, ref, it), probes) for p in res]
        problems += probe_routes(pool, "https", host)
    return problems, n_git + len(local)


def site_domain():
    """DOMAIN from scripts/site.conf — the one place the hostname lives."""
    conf = os.path.join(os.path.dirname(os.path.abspath(__file__)), "site.conf")
    with open(conf, encoding="utf-8") as f:
        for line in f:
            key, sep, value = line.strip().partition("=")
            if sep and key == "DOMAIN":
                return value.strip().strip("\"'")
    raise SystemExit(f"no DOMAIN in {conf}")


def sweep(host, ref, patterns, jobs):
    """The full HTTP sweep: download and hash every matching file. Problem lines."""
    scheme = "http" if host.startswith(("localhost", "127.0.0.1")) else "https"
    items = expected(ref, patterns)
    if not items:
        print(f"no tracked files match: {' '.join(patterns)}", file=sys.stderr)
        sys.exit(2)
    items += routed_items(ref) + private_items()
    print(f"==> checking {len(items)} files on {host} against {ref}"
          f" (+{len(GATED)} gated, {len(SLASHLESS)} slashless routes)")
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        problems = [p for res in pool.map(lambda it: probe(scheme, host, ref, it), items) for p in res]
        problems += probe_routes(pool, scheme, host)
    return problems, len(items)


def main(argv):
    domain = site_domain()
    host = os.environ.get("HOST") or domain
    ref = os.environ.get("REF", "origin/main")
    jobs = int(os.environ.get("JOBS", "24"))
    full = "--http" in argv
    patterns = [a for a in argv if a != "--http"]
    local = host.startswith(("localhost", "127.0.0.1"))

    if full or patterns or local:
        problems, n = sweep(host, ref, patterns or DEFAULT_PATTERNS, jobs)
    else:
        problems, n = fast(host, ref, os.environ.get("SSH_HOST", f"ubuntu@{domain}"),
                           os.environ.get("KEY", os.path.expanduser("~/.ssh/wdmarais-dev.pem")), jobs)

    problems += deck_audio_gaps(ref)

    if not [p for p in problems if not p.startswith("PROTECTED")]:
        print(f"==> ok: {n} files match {ref}, cache policy sane"
              + (f" ({len(problems)} auth-gated, not verified)" if problems else ""))
        return 0

    for line in sorted(problems):
        print(line)
    print()
    # Three classes, three treatments: stale/missing bytes want a pull; an immutable
    # mutable-asset wants the nginx config re-applied; PROTECTED is informational only
    # (auth-gated, content unverifiable) and never a failure on its own.
    protected = [p for p in problems if p.startswith("PROTECTED")]
    drift = [p for p in problems if p.startswith(("MISSING", "STALE", "BEHIND", "EXTRA"))]
    dirty = [p for p in problems if p.startswith("DIRTY")]
    cache = [p for p in problems if p.startswith("IMMUTABLE")]
    exposed = [p for p in problems if p.startswith(("EXPOSED", "UNGATED"))]
    if protected:
        print(f"==> {len(protected)} file(s) auth-gated -- content not verified (not drift)")
    if drift:
        print(f"==> {len(drift)} file(s) drifted -- run:")
        print("    bash scripts/deploy.sh")
    if dirty:
        print(f"==> {len(dirty)} tracked file(s) edited on the box -- the next --ff-only pull may"
              f" refuse; inspect: ssh in, cd {DEST} && git diff")
    if cache:
        print(f"==> {len(cache)} mutable asset(s) served `immutable` -- the box needs:")
        print("    cd /var/www/lang-pages && git pull --ff-only && bash scripts/apply-repo.sh")
    if exposed:
        print(f"==> {len(exposed)} private path(s) served -- re-apply the nginx config "
              "(scripts/nginx.conf: location ^~ /addons/, /wk/, /pd/)")
    if noclip := [p for p in problems if p.startswith("NOCLIP")]:
        print(f"==> {len(noclip)} deck clip(s) never generated -- run, then commit the manifests and deploy:")
        print("    python3 data/build.py")
    if noslash := [p for p in problems if p.startswith("NOSLASH")]:
        print(f"==> {len(noslash)} bare route(s) don't redirect to their slashed page -- the box needs:")
        print("    cd /var/www/lang-pages && git pull --ff-only && bash scripts/apply-repo.sh")
    # Anything but PROTECTED fails — including a problem class added later and not
    # sorted above (we only get here when some non-PROTECTED line exists).
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

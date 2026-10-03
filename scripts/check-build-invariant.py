#!/usr/bin/env python3
"""Characterization check for behaviour-preserving refactors of the authored source.

Rebuilds (no audio, no gate), then requires that the build left every output exactly
as committed. The site reads only generated outputs (graph JSON, card decks, page
data), and those are committed — so "rebuild changes nothing vs HEAD" is the whole
invariant, with no output list to keep in sync.

    python3 scripts/check-build-invariant.py                  # authored = symbols + words
    python3 scripts/check-build-invariant.py data/programs/   # also allow these to differ

A path fails if, after the build, it differs from HEAD (or is new) and is neither
authored nor something you had already edited before the build that the build then
left alone — so the refactor's own code/source edits don't trip it, but any output
the build rewrote does. Start from committed outputs (a clean rebuild must be a no-op).
"""
import hashlib, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AUTHORED = ["data/symbols/", "data/words.json"]


def git(*args):
    # quotepath off: glyph filenames (data/symbols/八.json) come back verbatim, not \345…
    return subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=ROOT,
                          capture_output=True, text=True, check=True).stdout.splitlines()


def dirty():
    """{path: content hash} for every path that differs from HEAD or is untracked."""
    paths = set(git("diff", "--name-only", "HEAD")) | set(
        git("ls-files", "--others", "--exclude-standard"))
    return {p: (hashlib.sha256((ROOT / p).read_bytes()).hexdigest()
                if (ROOT / p).exists() else None) for p in paths}


def main():
    allowed = AUTHORED + sys.argv[1:]
    before = dirty()
    build = subprocess.run([sys.executable, "data/build.py", "--no-audio", "--no-check"],
                           cwd=ROOT, capture_output=True, text=True)
    if build.returncode:
        sys.exit(f"build failed:\n{build.stdout[-2000:]}{build.stderr[-2000:]}")
    drift = sorted(p for p, h in dirty().items()
                   if before.get(p, "∅") != h and not any(p.startswith(a) for a in allowed))
    if drift:
        print("✗ outputs changed:\n" + "\n".join(f"  {d}" for d in drift))
        sys.exit(1)
    print(f"✓ invariant holds — the build changed nothing outside {', '.join(allowed)}")


if __name__ == "__main__":
    main()

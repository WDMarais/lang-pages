# /// script
# dependencies = ["playwright"]
# ///
"""List the English a learner still sees with English hidden (the site default).

English belongs in .en elements (hidden by body.hide-en) with Chinese beside it. This
loads each page in data/pages.json from the local dev server, English hidden, and prints
the visible text nodes that hold English words. Pinyin and romaji (tone marks, or the
reading classes below) don't count, and neither do the tool pages, which are for the
maintainer.

    uv run scripts/en-audit.py                 pages sorted by English words shown
    uv run scripts/en-audit.py /tones/ /kana/  the text nodes on those pages
    LP_CHROME=<browser binary>                 if playwright can't find its own

Needs the dev server (scripts/dev-server.py, :8765).
"""
import json
import os
import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
BASE = os.environ.get("LP_BASE", "http://localhost:8765")
# Maintainer tools and licence text: English there is fine.
TOOLS = re.compile(r"^/(credits|graph|author|tools|ui)/")
# Elements that hold readings, not English.
READING = ",".join([
    "script", "style", "code", "pre", "rt", "[lang=ru]", "[lang=ar]", "[lang=en-x-roman]",
    ".py", ".pinyin", ".wpy", ".sc-reading", ".syl-py", ".bpmf-py", ".m-romaji", ".sec-roma",
    ".gl-cell-r", ".cover-py", ".crib-py", ".taboo-py",
])
JS = r"""(reading) => {
  const out = [];
  const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let n; (n = w.nextNode());) {
    const el = n.parentElement;
    if (!el || el.closest(reading) || !el.checkVisibility()) continue;
    // Words of plain ASCII letters; a tone mark or u-umlaut makes it pinyin.
    const words = n.textContent.split(/[^A-Za-z\u00C0-\u024F']+/)
      .filter(x => x.length >= 3 && /^[A-Za-z']+$/.test(x));
    if (!words.length) continue;
    const cls = typeof el.className === 'string' && el.className ? '.' + el.className.split(' ')[0] : '';
    out.push([words.length, el.tagName.toLowerCase() + cls, n.textContent.trim().replace(/\s+/g, ' ').slice(0, 100)]);
  }
  return out;
}"""


def audit(urls):
    res = {}
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=os.environ.get("LP_CHROME") or None)
        for u in urls:
            pg = b.new_page(viewport={"width": 1366, "height": 900})
            try:
                pg.goto(BASE + u, wait_until="networkidle", timeout=20000)
                pg.wait_for_timeout(500)
                res[u] = pg.evaluate(JS, READING)
            except Exception as e:  # noqa: BLE001 - report and go on
                res[u] = [[0, "error", str(e)[:100]]]
            pg.close()
        b.close()
    return res


def main(argv):
    if argv:
        for u, rows in audit(argv).items():
            print(f"== {u}  ({sum(r[0] for r in rows)} words)")
            for n, tag, text in rows:
                print(f"  {n:3d}  {tag:18s} {text}")
        return 0
    pages = json.loads((ROOT / "data" / "pages.json").read_text())["pages"]
    urls = [p["url"] for p in pages if not TOOLS.match(p["url"])] + ["/kangxi/1/", "/srs/words.html?deck=chong"]
    res = audit(urls)
    total = 0
    for u, rows in sorted(res.items(), key=lambda kv: -sum(r[0] for r in kv[1])):
        n = sum(r[0] for r in rows)
        total += n
        if n:
            print(f"{n:5d} words  {len(rows):4d} nodes  {u}")
    print(f"{total} English words shown on {sum(1 for r in res.values() if r)} of {len(res)} pages")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

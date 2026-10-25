#!/usr/bin/env python3
"""Line our Kangxi radical meanings up against the reference sources in data/refs/.

One row per radical: our meaning (data/kangxi.json), Wiktionary's first senses, the
說文解字 entry, and whether the radical (or its simplified form) is one of GF 0011's
201 modern main radicals. It reads only — the judgement is the reader's. Refresh the
sources first with data/fetch-refs.py.

    python3 data/refs-report.py              # markdown table, all 214
    python3 data/refs-report.py 153 47 5     # just these radicals
"""
import sys

from paths import DATA, read_json

SENSES = 3          # Wiktionary senses shown per radical
SHUOWEN_CHARS = 40  # the 說文 text is trimmed to this; the full entry is in shuowen.json


def refs(name):
    return read_json(DATA / "refs" / f"{name}.json")


def gf_status(glyph, gf_main, uni):
    """'#n' when the glyph, or its simplified form, is GF 0011 main radical n; else '—'."""
    entry = uni.get(glyph) or {}
    forms = [glyph] + [chr(int(u[2:], 16)) for u in entry.get("kSimplifiedVariant", "").split()]
    for f in forms:
        if f in gf_main:
            return f"#{gf_main[f]}" + (f" {f}" if f != glyph else "")
    return "—"


def cell(text):
    return (text or "").replace("|", "\\|").replace("\n", " ")


def main(argv):
    only = {int(a) for a in argv}
    sw, wk, uni = refs("shuowen")["glyphs"], refs("wiktionary")["glyphs"], refs("unihan")["glyphs"]
    gf_main = {r["glyph"]: r["num"] for r in refs("gf0011")["main"]}
    print("| # | | our meaning | Wiktionary | 說文 | GF 0011 |")
    print("|---|---|---|---|---|---|")
    for r in read_json(DATA / "kangxi.json")["radicals"]:
        if only and r["num"] not in only:
            continue
        g = r["glyph"]
        w = wk.get(g) or {}
        s = sw.get(g)
        shuo = ""
        if s:
            text = s["text"] if len(s["text"]) <= SHUOWEN_CHARS else s["text"][:SHUOWEN_CHARS] + "…"
            shuo = (f"{s['form']}：" if s["form"] != g else "") + text
        wiki = "; ".join(w.get("senses", [])[:SENSES]) or ("→ " + " ".join(w["redirects"]) if w.get("redirects") else "")
        print(f"| {r['num']} | {g} | {cell(r['meaning'])} | {cell(wiki)} "
              f"| {cell(shuo)} | {gf_status(g, gf_main, uni)} |")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

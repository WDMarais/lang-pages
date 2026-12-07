"""The Steam client's own interface text as language sheets, for data/game-vocab.py.

Steam keeps its UI strings in steamui/localization/<part>_<lang>-json.js (a webpack chunk
around one JSON.parse('{key: text}')) and in resource/<part>_<lang>.txt (Valve KeyValues,
"key" "text"). This writes <out>/<ZH|EN>/<part>-labels.txt and <part>-text.txt in the
`<entries><entry name=…>` format game-vocab.py reads. A string of at most LABEL_MAX Hanzi
is a *label* (a button, menu item or setting name); longer ones are sentences. So the
sheets column in words.tsv says whether a word is one the interface puts on its buttons.

The Steam China (_sc_) overrides are left out. Output stays private, like the game text:

    python3 data/steam-sheets.py "/mnt/c/Program Files (x86)/Steam" ~/.lang-pages/games/steam/sheets
    uv run data/game-vocab.py steam ~/.lang-pages/games/steam/sheets/ZH
"""
import html
import json
import re
import sys
from pathlib import Path

LANGS = {"ZH": "schinese", "EN": "english"}
LABEL_MAX = 8
HAN = re.compile(r"[㐀-鿿]")
JS_ESC = re.compile(r"\\(u[0-9a-fA-F]{4}|x[0-9a-fA-F]{2}|.)", re.S)
JS_SIMPLE = {"n": "\n", "t": "\t", "r": "\r", "b": "\b", "f": "\f", "v": "\v", "0": "\0"}


def js_unescape(s):
    def sub(m):
        e = m.group(1)
        if e[0] in "ux" and len(e) > 1:
            return chr(int(e[1:], 16))
        return JS_SIMPLE.get(e, e)
    return JS_ESC.sub(sub, s)


def read_js(path):
    src = path.read_text(encoding="utf-8")
    m = re.search(r"JSON\.parse\('((?:[^'\\]|\\.)*)'\)", src, re.S) or \
        re.search(r"JSON\.parse\(`((?:[^`\\]|\\.)*)`\)", src, re.S)
    return json.loads(js_unescape(m.group(1))) if m else {}


def read_vdf(path):
    src = path.read_text(encoding="utf-8-sig", errors="replace")
    return {k: js_unescape(v) for k, v in re.findall(r'^\s*"([^"]+)"\s+"((?:[^"\\]|\\.)*)"', src, re.M)
            if not k.startswith("[")}


def parts(steam, code):
    """{part: {key: text}} for one language."""
    out = {}
    for f in sorted((steam / "steamui/localization").glob(f"*_{code}-json.js")):
        part = f.name[: -len(f"_{code}-json.js")]
        if not part.endswith("_sc"):
            out[part] = read_js(f)
    for f in sorted((steam / "resource").glob(f"*_{code}.txt")):
        part = f.stem[: -len(f"_{code}")]
        if not part.endswith("_sc") and not part.startswith("filter"):
            out[part] = read_vdf(f)
    return out


def main(steam, out):
    steam, out = Path(steam), Path(out)
    zh = parts(steam, LANGS["ZH"])
    langs = {"ZH": zh, "EN": parts(steam, LANGS["EN"])}
    n = 0
    for lang, ps in langs.items():
        d = out / lang
        d.mkdir(parents=True, exist_ok=True)
        for part, entries in ps.items():
            sheets = {"labels": [], "text": []}
            for k, v in entries.items():
                if not isinstance(v, str):
                    continue
                zv = zh.get(part, {}).get(k, "")   # split EN by the ZH string, so keys stay aligned
                kind = "labels" if len(HAN.findall(zv)) <= LABEL_MAX else "text"
                sheets[kind].append(f'<entry name="{html.escape(k)}">{html.escape(v)}</entry>')
            for kind, rows in sheets.items():
                (d / f"{part}-{kind}.txt").write_text("<entries>\n" + "\n".join(rows) + "\n</entries>\n",
                                                      encoding="utf-8")
                n += len(rows) if lang == "ZH" else 0
    print(f"{n} ZH strings from {len(zh)} parts → {out}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])

#!/usr/bin/env python3
"""Write the draft Kangxi page shells: draft/kangxi/index.html + draft/kangxi/<n>/index.html.

Every shell is the same small page; draft/kangxi/radical.js reads the number from the
URL and renders from gallery.json + the public deck, so the shells only change when this
template does. They live under /draft/, which nginx serves behind the owner-only login.

    python3 data/build-draft.py
"""
import paths

OUT = paths.ROOT / "draft" / "kangxi"

PAGE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<meta name="robots" content="noindex">
<title>{title}</title>
<link rel="preconnect" href="https://cdn.jsdelivr.net">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/lxgw-wenkai-webfont/lxgwwenkai-regular.css">
<link rel="stylesheet" href="/shared/base.css">
<link rel="stylesheet" href="/draft/kangxi/radical.css">
</head>
<body class="bg-cream">
<main class="kx-wrap">
{header}<div id="kx"></div>
</main>
<div id="lb"><img alt=""><div class="lb-cap"></div></div>
<script src="/shared/base.js"></script>
<script src="/shared/vendor/hanzi-writer.min.js"></script>
<script src="/shared/cards3.js"></script>
<script src="/draft/kangxi/radical.js"></script>
</body>
</html>
"""

INDEX_HEADER = """<header class="kx-head">
  <h1>康熙部首 · 214 <span class="kx-draft">draft · private</span></h1>
  <p>Every imported image, per radical. Lead = first touchstone; counts are keep · sentence · pool.</p>
</header>
"""


def main():
    radicals = paths.read_json(paths.DATA / "kangxi.json")["radicals"]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "index.html").write_text(
        PAGE.format(title="康熙部首 · draft", header=INDEX_HEADER), encoding="utf-8")
    for r in radicals:
        d = OUT / str(r["num"])
        d.mkdir(exist_ok=True)
        (d / "index.html").write_text(
            PAGE.format(title=f"{r['glyph']} · {r['num']} · Kangxi draft", header=""), encoding="utf-8")
    print(f"draft/kangxi: index + {len(radicals)} radical shells")


if __name__ == "__main__":
    main()

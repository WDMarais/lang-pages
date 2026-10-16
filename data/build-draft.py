#!/usr/bin/env python3
"""Write the draft Kangxi pages: draft/kangxi/index.html + draft/kangxi/radical.html.

Both are the same small page; draft/kangxi/radical.js renders the index, or — from the
number in the URL — one radical, from gallery.json + the public deck. radical.html is the
template nginx serves for every /draft/kangxi/<n>/ (scripts/dev-server.py locally). They
live under /draft/, which nginx serves behind the owner-only login.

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
<link rel="stylesheet" href="/shared/radical-page.css">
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
</header>
"""


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "index.html").write_text(
        PAGE.format(title="康熙部首 · draft", header=INDEX_HEADER), encoding="utf-8")
    (OUT / "radical.html").write_text(PAGE.format(title="Kangxi draft", header=""), encoding="utf-8")
    print("draft/kangxi: index.html + radical.html (the template for every /draft/kangxi/<n>/)")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Generate the /draft/chong/ clips with edge-tts (the browser's zh-CN voice is often missing).

Collects every Chinese string the page says from its scripts: object keys made of
Chinese characters (part, plan and model names) and quoted strings containing them
(the fact sentences). Writes draft/chong/audio/<n>.mp3 plus manifest.json
({text: file}), which the page reads. Re-running only voices new texts.

A stopgap until the bug words are in the graph and get bank audio from gen-audio.py.

usage: python3 scripts/chong-audio.py
Requires: uv tool install edge-tts
"""
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGE = ROOT / "draft" / "chong"
OUT = PAGE / "audio"
VOICE = "zh-CN-XiaoxiaoNeural"  # gen-audio.py's CN_VOICE
HAN = r"[一-鿿]"


def texts():
    found = []
    for js in ("chong.js",):
        src = (PAGE / js).read_text(encoding="utf-8")
        found += re.findall(rf"^\s*({HAN}+):", src, re.M)
        # quoted Chinese text; skip spans that crossed code (an escaped \' in pinyin)
        found += [s for s in re.findall(r"'([^'\n]*)'", src) if re.search(HAN, s) and not re.search(r"[\[\]:]", s)]
        found += re.findall(rf"\[\s*'({HAN}+)'", src)  # label / hotspot part names
    return list(dict.fromkeys(found))


def main():
    OUT.mkdir(exist_ok=True)
    mpath = OUT / "manifest.json"
    manifest = json.loads(mpath.read_text(encoding="utf-8")) if mpath.exists() else {}
    n = max((int(Path(f).stem) for f in manifest.values()), default=0)
    for text in texts():
        if text in manifest and (OUT / manifest[text]).exists():
            continue
        n += 1
        name = f"{n:03d}.mp3"
        subprocess.run(["edge-tts", "--voice", VOICE, "--text", text,
                        "--write-media", str(OUT / name)], check=True, capture_output=True)
        manifest[text] = name
        print(name, text)
    mpath.write_text(json.dumps(manifest, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

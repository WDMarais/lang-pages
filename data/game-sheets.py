# /// script
# requires-python = ">=3.10"
# dependencies = ["cryptography==44.0.0"]
# ///
"""Decrypt Team Cherry language sheets (Hollow Knight, Silksong) into plain per-language folders.

The games keep their text as TextAssets named <LANG>_<Sheet> (ZH_Belltown, ZH_TW_Belltown,
EN_Belltown …), each base64 of AES-256-ECB. Export them first with AssetRipper (load
<Game>_Data/resources.assets, export primary content); they land in Assets/TextAsset/*.bytes.
This writes <out>/<LANG>/<Sheet>.txt in the plain `<entries><entry name=…>` format the
Hollow Knight LanguageSupport mod uses, so data/game-vocab.py reads either the same way.

The key is not stored here: it is read from the game's own Assembly-CSharp.dll (each
32-character alphanumeric string constant is tried on a sheet; the one that decrypts
wins). Output stays private, like everything under ~/.lang-pages/games/.

    uv run data/game-sheets.py ~/.lang-pages/games/silksong/ripped/Assets/TextAsset \\
        "/mnt/c/…/Hollow Knight Silksong_Data/Managed/Assembly-CSharp.dll" \\
        ~/.lang-pages/games/silksong/sheets
"""
import base64
import re
import sys
from pathlib import Path

from cryptography.hazmat.primitives import padding
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

LANGS = ["ZH_TW", "ZH", "EN", "JA", "KO", "DE", "ES", "FR", "IT", "PT", "RU"]   # ZH_TW before ZH


def key_candidates(dll):
    # user strings in a .NET assembly are UTF-16LE; the key is a 32-char [A-Za-z0-9] one
    found = re.findall(rb"(?<![A-Za-z0-9]\x00)(?:[A-Za-z0-9]\x00){32}(?![A-Za-z0-9]\x00)", Path(dll).read_bytes())
    return sorted({k.decode("utf-16-le").encode() for k in found})


def decrypt(blob, key):
    d = Cipher(algorithms.AES(key), modes.ECB()).decryptor()
    raw = d.update(base64.b64decode(blob)) + d.finalize()
    u = padding.PKCS7(128).unpadder()
    return (u.update(raw) + u.finalize()).decode("utf-8-sig")


def main(src, key_or_dll, out):
    sample = next(Path(src).glob("EN_*.bytes")).read_text(encoding="ascii").strip()
    cands = key_candidates(key_or_dll) if Path(key_or_dll).is_file() else [key_or_dll.encode()]
    key = None
    for k in cands:   # the right one decrypts a sheet into <entries>
        try:
            if "<entr" in decrypt(sample, k)[:200]:
                key = k
                break
        except Exception:
            pass
    if not key:
        sys.exit(f"none of {len(cands)} candidate keys decrypts {src}")
    n = 0
    for f in sorted(Path(src).glob("*.bytes")):
        lang = next((code for code in LANGS if f.stem.startswith(code + "_")), None)
        if not lang:
            continue
        sheet = f.stem[len(lang) + 1:]
        try:
            text = decrypt(f.read_text(encoding="ascii").strip(), key)
        except Exception as e:   # not a sheet (or a plain one): say so, keep going
            print(f"skip {f.name}: {e.__class__.__name__}")
            continue
        d = Path(out) / lang
        d.mkdir(parents=True, exist_ok=True)
        (d / f"{sheet}.txt").write_text(text, encoding="utf-8")
        n += 1
    print(f"{n} sheets → {out}")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    main(*sys.argv[1:])

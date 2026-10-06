"""Shipped-image normalisation: every raster that enters `shared/referents/` becomes a
WebP with its SHORT edge at most 800px (never upscaled), EXIF-rotated and metadata-
stripped. Vectors (.svg) pass through untouched.

Uses ImageMagick's `convert` (a standalone CLI, like edge-tts — not a Python
dependency): `sudo apt install imagemagick`. `WxH^>` = fit the SHORTER edge to the
box, and only ever shrink.
"""
import os
import shutil
import subprocess

SHORT_EDGE = 800
QUALITY = 82
VECTOR = {".svg"}


def shipped_ext(src):
    """The extension a source file ships as: vectors keep theirs, rasters → .webp."""
    ext = os.path.splitext(src)[1].lower()
    return ext if ext in VECTOR else ".webp"


def to_shipped(src, dest, short_edge=SHORT_EDGE, quality=QUALITY):
    """Write `src` to `dest` in shipped form (dest's extension from `shipped_ext`)."""
    if shipped_ext(src) in VECTOR:
        shutil.copyfile(src, dest)
        return
    if not shutil.which("convert"):
        raise SystemExit("ImageMagick `convert` not found — sudo apt install imagemagick")
    subprocess.run(["convert", f"{src}[0]", "-auto-orient",            # [0]: first frame of a GIF
                    "-resize", f"{short_edge}x{short_edge}^>", "-strip",
                    "-quality", str(quality), str(dest)], check=True)

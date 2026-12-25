"""Shipped-image normalisation: every raster that enters `shared/referents/` becomes a
WebP with its SHORT edge at most 800px (never upscaled), EXIF-rotated and metadata-
stripped. Vectors (.svg) pass through untouched.

Also image IDENTITY, so one picture can't ship twice under different spellings:
`source_key` (one spelling per source URL), `title_key`, and `phash` / `phash_distance`
(ImageMagick's perceptual hash, which survives re-encoding and resizing).

Uses ImageMagick's `convert` (a standalone CLI, like edge-tts — not a Python
dependency): `sudo apt install imagemagick`. `WxH^>` = fit the SHORTER edge to the
box, and only ever shrink.
"""
import os
import re
import shutil
import subprocess
import urllib.parse

SHORT_EDGE = 800
QUALITY = 82
VECTOR = {".svg"}
# phash_distance at or under this is the same picture (re-encoded / resized: ~0).
# Different photos of one subject start around 20 (bird-01 vs bird-04: 19.5).
NEAR_DUP = 8.0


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


def source_key(url):
    """One spelling per source image. Percent-encoding (Sheep,_Lake == Sheep%2C_Lake),
    Commons' space/underscore and lower-case first letter, upload.wikimedia.org thumb
    URLs and http/https all collapse; a Flickr photo is its numeric id."""
    u = urllib.parse.unquote(urllib.parse.unquote((url or "").strip()))
    u = re.sub(r"^https?://", "", u).split("#")[0].replace(" ", "_")
    if m := re.search(r"(?:^|/)(?:File|Image):([^?]+)", u, re.I):
        name = m.group(1)
    elif u.startswith("upload.wikimedia.org/"):
        parts = u.split("?")[0].split("/")
        name = parts[parts.index("thumb") + 3] if "thumb" in parts else parts[-1]
    elif m := re.match(r"(?:www\.)?flickr\.com/photos/[^/]+/(\d+)", u):
        return f"flickr:{m.group(1)}"
    else:
        return u.split("?")[0].rstrip("/").lower()
    return f"commons:{name[:1].upper()}{name[1:]}"


def title_key(title):
    """A title compared loosely: case, punctuation and a file extension don't count."""
    t = re.sub(r"\.(jpe?g|png|gif|webp|svg|tiff?)$", "", (title or "").strip(), flags=re.I)
    return re.sub(r"[\W_]+", "", t.lower())


def generic_title(key, *labels):
    """True when a title key is just one of `labels` (a bare "Bamboo" or "sheeps"):
    such a title says nothing about which picture it is, so it is no sign of a repeat."""
    names = {title_key(w) for w in labels if w}
    return key in names | {n + "s" for n in names}


def phash(path):
    """ImageMagick's channel perceptual hash (42 floats), from a 256px thumbnail so a
    large original is as quick as a shipped WebP. None for vectors / unreadable files."""
    if shipped_ext(path) in VECTOR:
        return None
    out = subprocess.run(["convert", f"{path}[0]", "-thumbnail", "256x256",
                          "-define", "identify:moments", "-verbose", "info:-"],
                         capture_output=True, text=True).stdout
    if "Channel perceptual hash:" not in out:
        return None
    sec = out.split("Channel perceptual hash:", 1)[1]
    return [float(v) for pair in re.findall(r"PH\d: ([-\d.e]+), ([-\d.e]+)", sec) for v in pair]


def phash_distance(a, b):
    """Sum of squared differences, as `compare -metric PHASH` scores it (0 = identical)."""
    return sum((x - y) ** 2 for x, y in zip(a, b))

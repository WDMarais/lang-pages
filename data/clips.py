#!/usr/bin/env python3
"""Our own clip art: the source for every shared/referents/<slug>-clip[-variant].svg.

A clip is house-style flat art: a 100×100 viewBox, a rounded background tile and a
few flat colours. It is credited "lang-pages", CC0. A clip covers a referent that has
no honest photo (隶's hand catching a tail, the counting rods of 一 二 十), reduces one
to its essentials beside the photos, or shows it in other guises (八: an octopus, an
octagon, the eight trigrams). Families share helpers so they stay consistent: rod()
for counting rods, stroke() on a 田字格 grid, foot(), paw().

Text in a clip is language-neutral only (the glyph itself, digits), drawn as outlines
by text() from a system font (楷 AR PL KaitiM GB, 宋 Noto Serif CJK, 黑 Noto Sans CJK),
so it looks the same with no font installed. Sentences go in CAPTIONS instead: one
per language, shown under the image and switched by the page's 中/日/E toggle.

CLIPS keys are a referent slug ("eight" → eight-clip.svg) or slug/variant
("eight/octopus" → eight-clip-octopus.svg). The SVG files are generated
(shared/referents/ is not in git); this file is the source. Each run rewrites the ones
whose content changed (so deploy's rsync sends only those) and
syncs data/referents.json: a referent's clips come first, in CLIPS order, before its
photos (the referent is created if needed), and each clip's caption follows CAPTIONS. A
clip dropped from CLIPS leaves referents.json, and with --apply the disk too.

  python3 data/clips.py            # write the SVGs, plan the referents.json changes
  python3 data/clips.py --apply    # ... and write data/referents.json
  rsvg-convert -w 200 shared/referents/eight-clip.svg -o /tmp/eight.png   # preview

Then python3 data/build.py.
"""
import argparse
import json
import logging
import math
import re
import sys

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

import paths

REFS = paths.DATA / "referents.json"
IMG = paths.ROOT / "shared" / "referents"


def svg(bg, body, wide=False):
    """A clip: the rounded background tile, then the body. Drawn in 0–100 either way; a
    wide clip (4:3, the radical page's tile shape) adds a margin of WIDE either side for
    a floor or ground that should run edge to edge (draw those from -WIDE to 100+WIDE)."""
    if not wide:
        return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">\n  <rect width="100" height="100" rx="12" fill="{bg}"/>\n{body}\n</svg>\n'
    x, w = -WIDE, 100 + 2 * WIDE
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x:g} 0 {w:g} 100">\n'
            f'  <rect x="{x:g}" width="{w:g}" height="100" rx="12" fill="{bg}"/>\n{body}\n</svg>\n')


WIDE = 50 / 3   # 133.33 × 100 = 4:3


# Palette (beyond these, a clip may use a colour of its own).
PAPER, INK, GRID = "#F6F1E6", "#24211F", "#D9826B"
BAMBOO, NODE = "#C9A15B", "#8C6A2E"
SKIN, SKIN_D = "#E2A97E", "#B97F57"
BRONZE, BRONZE_D = "#5E8C78", "#3F6655"
# A 田字格 practice square: the stroke radicals sit in it.
grid = (f'  <g fill="none" stroke="{GRID}" stroke-width="1.5">\n'
        f'    <rect x="12" y="12" width="76" height="76"/>\n'
        f'    <path d="M50 12 V88 M12 50 H88" stroke-dasharray="4 3"/>\n  </g>')

# Type styles for text(): name → (font file, index in a .ttc collection, size factor).
# The factor evens out how much of the em box a font's glyphs fill (Arphic's 楷 is small).
FONTS = {
    "kai": ("/usr/share/fonts/truetype/arphic-gkai00mp/gkai00mp.ttf", 0, 1.3),   # 楷 AR PL KaitiM GB
    "song": ("/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc", 2, 1),  # 宋 Noto Serif CJK SC
    "hei": ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", 2, 1),    # 黑 Noto Sans CJK SC
}
_fonts = {}


def text(s, font, cx, cy, size, fill=INK):
    """`s` as filled outlines, its ink centred on (cx, cy), so the clip needs no font to view."""
    path, index, factor = FONTS[font]
    if font not in _fonts:
        logging.getLogger("fontTools").setLevel(logging.ERROR)  # Arphic's glyf table is 4 bytes long
        _fonts[font] = TTFont(path, fontNumber=index, lazy=True)
    f = _fonts[font]
    glyphs, cmap = f.getGlyphSet(), f.getBestCmap()
    k = size * factor / f["head"].unitsPerEm
    names = [cmap[ord(ch)] for ch in s]
    bounds, advance = BoundsPen(glyphs), 0
    for n in names:
        glyphs[n].draw(TransformPen(bounds, (1, 0, 0, 1, advance, 0)))
        advance += glyphs[n].width
    x0, y0, x1, y1 = bounds.bounds
    x, y = cx - (x0 + x1) / 2 * k, cy + (y0 + y1) / 2 * k  # font y runs up, SVG y down
    pen = SVGPathPen(glyphs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
    for n in names:
        glyphs[n].draw(TransformPen(pen, (k, 0, 0, -k, x, y)))
        x += glyphs[n].width * k
    return f'  <path d="{pen.getCommands()}" fill="{fill}"/>'


def stroke(d, filled=True):
    if filled:
        return grid + f'\n  <path d="{d}" fill="{INK}"/>'
    return grid + f'\n  <path d="{d}" fill="none" stroke="{INK}" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/>'


def rod(x, y, w, rot=0, cx=50, cy=50):
    t = f' transform="rotate({rot} {cx} {cy})"' if rot else ""
    return (f'  <g{t}><rect x="{x}" y="{y}" width="{w}" height="8" rx="4" fill="{BAMBOO}"/>'
            f'<rect x="{x+w*0.3:.0f}" y="{y}" width="2" height="8" fill="{NODE}"/>'
            f'<rect x="{x+w*0.7:.0f}" y="{y}" width="2" height="8" fill="{NODE}"/></g>')


def foot(x, y, s=1, op=1, rot=0):
    # a bare footprint, toes toward -y: sole, heel, five toes
    return (f'  <g transform="translate({x} {y}) rotate({rot}) scale({s})" fill="#8A5A3B" opacity="{op}">'
            f'<path d="M-6 -6 Q-7 4 -4 10 Q0 16 4 10 Q6 4 6 -6 Q2 -12 -6 -6 Z"/>'
            f'<circle cx="-6" cy="-12" r="2.8"/><circle cx="-1.5" cy="-14" r="2.3"/><circle cx="2.5" cy="-14" r="2"/>'
            f'<circle cx="6" cy="-12.5" r="1.8"/><circle cx="8.5" cy="-10" r="1.6"/></g>')


# The motion family's walker (入 夂 夊 廴 彳 辵 癶 至): one person in profile, facing
# right, feet at (0, 0), about 34 tall. walker() draws the figure in a static mid-stride
# pose, the one a still view (a thumbnail, rsvg, prefers-reduced-motion) shows;
# walk_css() animates it: the legs and arms swing, and the whole figure goes from
# x0 to x1 over `dur` seconds, then fades and starts again. A clip varies the path, the
# pace (`step`, seconds per stride) and the scene, never the figure.
WALK_TOP, WALK_LEGS, WALK_HAIR = "#5B7DB1", "#3E4A5C", "#2E2622"


def walker(x, y):
    def leg(cls, rot):
        return (f'<g class="{cls}" transform="translate(0 -15) rotate({rot})">'
                f'<path d="M0 0 V14" stroke="{WALK_LEGS}" stroke-width="4.4" stroke-linecap="round"/>'
                f'<path d="M-1 14.5 H4" stroke="#2A2A2A" stroke-width="3" stroke-linecap="round"/></g>')

    def arm(cls, rot):
        return (f'<g class="{cls}" transform="translate(0 -27) rotate({rot})">'
                f'<path d="M0 0 V11" stroke="{WALK_TOP}" stroke-width="3.6" stroke-linecap="round"/>'
                f'<circle cy="12" r="1.9" fill="{SKIN}"/></g>')

    shade = '<ellipse cy="0.5" rx="7" ry="1.6" fill="#24211F" opacity=".15"/>'
    body = (f'<path d="M0 -28 V-15" stroke="{WALK_TOP}" stroke-width="7" stroke-linecap="round"/>'
            f'<circle cx="0.6" cy="-33" r="4.6" fill="{SKIN}"/>'
            f'<path d="M-4.4 -33 Q-4 -38.5 1 -38 Q5 -37.6 5 -35 Q1 -35.6 -1.4 -34 Q-1.6 -31 -3.6 -30 Z" fill="{WALK_HAIR}"/>')
    # far limbs first, near limbs over the body
    return (f'<g transform="translate({x} {y})"><g class="walker">{shade}{arm("arm-far", 20)}{leg("leg-far", -22)}'
            f'{body}{leg("leg-near", 22)}{arm("arm-near", -20)}</g></g>')


def walk_css(x0, x1, dur=6, step=.9, swing=24):
    """The walker's animation, relative to its static pose at walker(x, y): it starts
    x0 - x along and ends x1 - x along, walking for 80% of `dur`, then fades out."""
    return (f'<style>'
            f'.walker{{animation:walk {dur}s linear infinite}}'
            f'@keyframes walk{{0%{{transform:translateX({x0}px);opacity:0}}6%{{opacity:1}}80%{{transform:translateX({x1}px);opacity:1}}'
            f'92%,100%{{transform:translateX({x1}px);opacity:0}}}}'
            f'.leg-near,.arm-far{{animation:swingA {step}s ease-in-out infinite alternate}}'
            f'.leg-far,.arm-near{{animation:swingB {step}s ease-in-out infinite alternate}}'
            f'@keyframes swingA{{from{{transform:translate(0,var(--y)) rotate({swing}deg)}}to{{transform:translate(0,var(--y)) rotate(-{swing}deg)}}}}'
            f'@keyframes swingB{{from{{transform:translate(0,var(--y)) rotate(-{swing}deg)}}to{{transform:translate(0,var(--y)) rotate({swing}deg)}}}}'
            f'.leg-near,.leg-far{{--y:-15px}}.arm-near,.arm-far{{--y:-27px}}'
            f'@media (prefers-reduced-motion:reduce){{.walker,.leg-near,.leg-far,.arm-near,.arm-far{{animation:none}}}}'
            f'</style>')


def doorway_walk():
    """入 (rù; 說文 内也: to go in): a house cut away from the side like a section drawing,
    its front door open, and the walker going through it from the grass outside onto the
    lit floor inside. The wall above the door and the roof are drawn over the walker, so
    they pass under them and are inside. The still pose is just over the threshold."""
    floor_y = 82
    sky, grass, room, floor_c = "#DCEAF2", "#B8C98A", "#F4D9A2", "#C9A577"
    cut, roof_c, frame = "#9C8A72", "#4A5560", "#7A5A3A"
    wx, ww = 46, 5              # the front wall: outer face and thickness, cut through
    back = 100 + WIDE - 6       # the back wall's inner face
    door_top, eave = 36, 24
    outside = f'<rect x="{-WIDE:g}" y="{floor_y}" width="{wx + WIDE:g}" height="{100 - floor_y}" fill="{grass}"/>'
    inside = (f'<rect x="{wx}" y="{eave}" width="{100 + WIDE - wx:g}" height="{floor_y - eave}" fill="{room}"/>'
              f'<rect x="{wx}" y="{floor_y}" width="{100 + WIDE - wx:g}" height="{100 - floor_y}" fill="{floor_c}"/>'
              # lamp light: a pale pool on the floor under a hanging lamp
              f'<ellipse cx="88" cy="{floor_y + 1}" rx="20" ry="3" fill="#FFF3D6" opacity=".7"/>'
              f'<path d="M88 {eave} V40" stroke="#5A4A3A" stroke-width=".8"/>'
              f'<path d="M82 46 Q82 40 88 40 Q94 40 94 46 Z" fill="#3E4A5C"/><ellipse cx="88" cy="46.6" rx="3" ry="1.4" fill="#FFE9A8"/>'
              # a table by the back wall
              f'<rect x="96" y="66" width="16" height="2.6" fill="#8C6A44"/><path d="M98 68 V{floor_y} M110 68 V{floor_y}" stroke="#8C6A44" stroke-width="1.8"/>'
              # the door leaf, swung open inward against the inside of the front wall
              f'<path d="M{wx + ww} {door_top} L{wx + ww + 11} {door_top + 4} V{floor_y + 3} L{wx + ww} {floor_y}Z" fill="#9A6B42"/>'
              f'<circle cx="{wx + ww + 9}" cy="{(door_top + floor_y) / 2 + 3}" r="1" fill="#E2C46A"/>'
              f'<rect x="{back}" y="{eave}" width="6" height="{floor_y - eave}" fill="{cut}"/>')
    # over the walker: the cut wall above the door with its lintel, the threshold, the roof
    front = (f'<rect x="{wx}" y="{eave}" width="{ww}" height="{door_top - eave}" fill="{cut}"/>'
             f'<rect x="{wx - .5}" y="{door_top - 2.2}" width="{ww + 1}" height="2.6" fill="{frame}"/>'
             f'<rect x="{wx - 1}" y="{floor_y - .6}" width="{ww + 2}" height="2" fill="{frame}"/>'
             f'<path d="M{wx - 12} {eave} L{wx + 2} {eave - 12} H{100 + WIDE:g} V{eave} Z" fill="{roof_c}"/>'
             f'<path d="M{wx - 12} {eave} H{100 + WIDE:g}" stroke="#36404A" stroke-width="1.6"/>')
    w = walker(wx + 12, floor_y)
    return svg(sky, "\n".join([walk_css(-62, 34), f'  {outside}{inside}', f'  {w}', f'  {front}']), wide=True)


def paw(x, y):
    return (f'<g transform="translate({x} {y})"><ellipse cx="0" cy="3" rx="5" ry="4"/>'
            f'<circle cx="-6" cy="-3" r="2"/><circle cx="-2" cy="-6" r="2"/><circle cx="2.5" cy="-6" r="2"/><circle cx="6" cy="-3" r="2"/></g>')


def bird(x, y):
    return f'<path transform="translate({x} {y})" d="M0 6 V-2 M0 -2 L-6 -8 M0 -2 V-9 M0 -2 L6 -8"/>'


# 非: one wing; the clip mirrors it.
wing = "M46 28 Q22 26 6 46 Q20 44 24 50 Q10 54 8 66 Q22 58 30 62 Q22 70 22 80 Q36 68 46 70 Z"
feathers = "M44 36 Q28 38 18 46 M44 50 Q30 52 18 62 M44 62 Q34 66 28 74"

# slug → SVG text, written to shared/referents/<slug>-clip.svg.
CLIPS = {
 "one": svg(PAPER, rod(16, 46, 68)),
 "two": svg(PAPER, rod(24, 34, 52) + "\n" + rod(14, 58, 72)),
 "ten": svg(PAPER, rod(14, 46, 72) + "\n" + rod(14, 46, 72, 90) + f'\n  <circle cx="50" cy="50" r="7" fill="{NODE}"/>'),
 "eight": svg(PAPER, f'  <g stroke="{BAMBOO}" stroke-width="6" stroke-linecap="round">' +
   "".join(f'<path d="M{46-10*i} 20 L{34-10*i} 80"/><path d="M{54+10*i} 20 L{66+10*i} 80"/>' for i in range(4)) + '</g>\n'
   f'  <g stroke="{NODE}" stroke-width="2">' + "".join(f'<path d="M{38-10*i} 48 h6"/><path d="M{56+10*i} 48 h6"/>' for i in range(4)) + '</g>'),
 "vertical-stroke": svg(PAPER, stroke("M45 20 Q50 15 56 21 L54 78 Q50 88 46 78 Z")),
 "dot-stroke": svg(PAPER, stroke("M40 34 Q46 30 55 42 Q64 55 57 62 Q50 66 46 57 Q43 48 40 34 Z")),
 "left-falling-stroke": svg(PAPER, stroke("M58 16 Q67 18 65 27 Q57 60 26 83 Q20 86 23 79 Q47 57 52 24 Q53 16 58 16 Z")),
 "vertical-hook": svg(PAPER, stroke("M50 20 V76 Q50 82 44 80 L34 72", filled=False)),
 "second": svg(PAPER, stroke("M30 28 H66 L30 70 Q30 78 40 78 H70 V66", filled=False)),
 "go-slowly": svg("#F1E7D2", "\n".join([foot(40, 18, 1.1, .3, 180), foot(60, 42, 1.1, .55, 180), foot(42, 60, 1.1, .8, 180), foot(58, 76, 1.1, 1, 180)])),
 "tiny": svg("#EAF2FA", f'  <path d="M100 46 H66 Q58 46 58 54 Q58 62 66 62 H100 Z" fill="{SKIN}"/>\n'
   f'  <path d="M64 50 Q61 54 64 58" fill="none" stroke="{SKIN_D}" stroke-width="1.5"/>\n'
   '  <path d="M50 44 q-4 3 0 6 q4 3 0 6 q-4 3 0 6 M50 44 q4 3 0 6 q-4 3 0 6 q4 3 0 6" fill="none" stroke="#C0504D" stroke-width="1.6" stroke-linecap="round"/>'),
 "pattern": svg("#F3EBDD", f'  <path d="M14 100 V58 Q16 34 38 30 L42 20 H58 L62 30 Q84 34 86 58 V100 Z" fill="{SKIN}"/>\n'
   f'  <path d="M42 20 Q50 26 58 20" fill="none" stroke="{SKIN_D}" stroke-width="2"/>\n'
   '  <g stroke="#2B3A55" stroke-width="4" stroke-linecap="round"><path d="M38 50 L62 74 M62 50 L38 74"/></g>\n'
   '  <g fill="#2B3A55"><circle cx="50" cy="48" r="2.5"/><circle cx="50" cy="76" r="2.5"/><circle cx="36" cy="62" r="2.5"/><circle cx="64" cy="62" r="2.5"/></g>'),
 "two-boats-lashed-together": svg("#CFE4EF", '  <g fill="#8A5A3B"><path d="M36 10 Q52 50 36 90 Q20 50 36 10 Z"/><path d="M64 10 Q80 50 64 90 Q48 50 64 10 Z"/></g>\n'
   '  <g fill="#B9844F"><path d="M36 22 Q46 50 36 78 Q26 50 36 22 Z"/><path d="M64 22 Q74 50 64 78 Q54 50 64 22 Z"/></g>\n'
   '  <g fill="#EBDDB0"><rect x="24" y="30" width="52" height="4"/><rect x="22" y="48" width="56" height="4"/><rect x="24" y="66" width="52" height="4"/></g>\n'
   '  <g fill="none" stroke="#FFFFFF" stroke-width="2" opacity=".7"><path d="M8 20 q4 -3 8 0 M80 82 q4 -3 8 0 M10 74 q4 -3 8 0"/></g>'),
 "beard": svg("#EAF2FA", f'  <path d="M16 0 H84 V26 Q84 50 50 52 Q16 50 16 26 Z" fill="{SKIN}"/>\n'
   '  <path d="M38 30 Q50 36 62 30" fill="none" stroke="#9E4A3A" stroke-width="3" stroke-linecap="round"/>\n'
   '  <g fill="none" stroke="#5A4636" stroke-width="5" stroke-linecap="round">'
   '<path d="M30 44 Q26 64 30 86"/><path d="M42 50 Q38 70 42 92"/><path d="M58 50 Q62 70 58 92"/><path d="M70 44 Q74 64 70 86"/></g>'),
 "defiant": svg("#F4E9E1", '  <path d="M58 100 V62 Q58 50 70 50 Q82 50 82 62 V100 Z" fill="#6B7A8F"/>\n'
   '  <circle cx="68" cy="34" r="20" fill="#6B7A8F"/>\n  <path d="M46 34 Q60 22 80 34 Q60 46 46 34 Z" fill="#FFFFFF"/>\n'
   '  <circle cx="52" cy="34" r="5" fill="#24211F"/>\n  <path d="M46 22 L76 26" stroke="#C0504D" stroke-width="4" stroke-linecap="round"/>\n'
   '  <path d="M36 70 L14 70 M22 62 L14 70 L22 78" fill="none" stroke="#C0504D" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>'),
 "speech": svg("#EAF2FA", '  <path d="M10 50 Q26 30 44 42 Q48 50 44 58 Q26 70 10 50 Z" fill="#C8463D"/>\n'
   '  <path d="M16 50 Q28 42 40 48 Q42 50 40 52 Q28 58 16 50 Z" fill="#4A1E1A"/>\n  <path d="M26 52 Q34 48 42 52 Q36 56 26 52 Z" fill="#E88B8B"/>\n'
   '  <g fill="none" stroke="#3A7CA5" stroke-width="5" stroke-linecap="round"><path d="M58 40 Q64 50 58 60"/><path d="M70 32 Q80 50 70 68"/><path d="M82 24 Q96 50 82 76"/></g>'),
 "stemmed-food-vessel": svg("#F1EBDD", f'  <rect x="47" y="14" width="6" height="8" rx="2" fill="{BRONZE_D}"/>\n'
   f'  <path d="M24 34 Q26 20 50 20 Q74 20 76 34 Z" fill="{BRONZE}"/>\n  <path d="M20 36 H80 Q78 56 50 58 Q22 56 20 36 Z" fill="{BRONZE}"/>\n'
   f'  <rect x="22" y="38" width="56" height="5" fill="{BRONZE_D}"/>\n  <rect x="44" y="58" width="12" height="20" fill="{BRONZE}"/>\n'
   f'  <path d="M32 90 Q34 78 44 76 H56 Q66 78 68 90 Z" fill="{BRONZE}"/>\n  <rect x="44" y="64" width="12" height="3" fill="{BRONZE_D}"/>\n'
   '  <path d="M30 28 Q40 23 50 23" fill="none" stroke="#A9C9B4" stroke-width="2" stroke-linecap="round"/>'),
 "morning": svg("#F9DDB8", '  <circle cx="50" cy="58" r="18" fill="#F5B942"/>\n  <rect x="0" y="58" width="100" height="42" fill="#8DAA5B"/>\n'
   '  <g fill="none" stroke="#6E8A43" stroke-width="3"><path d="M50 60 L8 100"/><path d="M50 60 L32 100"/><path d="M50 60 L68 100"/><path d="M50 60 L92 100"/></g>\n'
   '  <path d="M8 40 H30 M68 34 H92" stroke="#FFFFFF" stroke-width="3" stroke-linecap="round" opacity=".8"/>\n'
   '  <path d="M68 92 Q80 72 92 92 Z" fill="#EDE5D6"/><path d="M80 92 V78 M74 92 L77 80 M86 92 L83 80" stroke="#B9AE98" stroke-width="1.5"/>'),
 "distinguish": svg("#EEF3F7", '  <g fill="#6B4E3D">' + "".join(paw(x, y) for x, y in [(26, 22), (40, 38), (26, 54), (40, 70), (26, 86)]) + '</g>\n'
   '  <g fill="none" stroke="#3A7CA5" stroke-width="2.5" stroke-linecap="round">' + "".join(bird(x, y) for x, y in [(66, 18), (76, 34), (66, 50), (76, 66), (66, 82)]) + '</g>'),
 "metal": svg("#2E2A27", '  <path d="M14 58 H62 V80 H14 Z" fill="#8D8478"/>\n  <path d="M20 64 H56 V70 H20 Z" fill="#F08A3C"/>\n'
   '  <path d="M30 28 Q30 18 40 18 Q50 18 50 28 L46 40 Q40 44 34 40 Z" fill="#8D8478"/>\n  <path d="M40 42 Q40 52 38 62" fill="none" stroke="#F08A3C" stroke-width="4" stroke-linecap="round"/>\n'
   '  <g fill="#B8733D"><path d="M66 74 Q68 64 78 64 Q88 64 88 74 Z"/><path d="M70 60 Q72 50 80 50 Q88 50 88 60 Z"/></g>\n'
   '  <g fill="#E0A070"><path d="M70 70 Q72 67 76 67" stroke="#E0A070" stroke-width="2" fill="none"/><path d="M73 56 Q75 53 79 53" stroke="#E0A070" stroke-width="2" fill="none"/></g>'),
 "catch-up-with": svg("#E8F0E0", '  <path d="M100 30 Q62 26 30 44 Q20 50 28 56 Q62 54 100 70 Z" fill="#9C6B3F"/>\n'
   '  <path d="M36 42 Q20 46 22 52 Q24 56 34 56 Q30 50 36 42 Z" fill="#EFE4D2"/>\n'
   f'  <path d="M40 100 L46 64 H66 L64 100 Z" fill="{SKIN}"/>\n  <rect x="44" y="38" width="24" height="28" rx="8" fill="{SKIN}"/>\n'
   f'  <g stroke="{SKIN_D}" stroke-width="2" stroke-linecap="round"><path d="M45 46 H66 M45 53 H66 M45 60 H66"/></g>\n'
   f'  <path d="M44 56 Q38 54 40 48" fill="none" stroke="{SKIN_D}" stroke-width="2"/>'),
 "wrong": svg("#EAF2FA", f'  <path d="{wing}" fill="#7C8A9A"/>\n  <path d="{feathers}" fill="none" stroke="#4F5B6A" stroke-width="2.5" stroke-linecap="round"/>\n'
   f'  <g transform="translate(100 0) scale(-1 1)"><path d="{wing}" fill="#7C8A9A"/><path d="{feathers}" fill="none" stroke="#4F5B6A" stroke-width="2.5" stroke-linecap="round"/></g>'),
 "sacrificial-wine": svg("#F1EBDD", '  <path d="M62 36 L84 10" stroke="#8A5A3B" stroke-width="5" stroke-linecap="round"/>\n'
   f'  <path d="M18 40 H82 Q82 76 50 82 Q18 76 18 40 Z" fill="{BRONZE}"/>\n  <rect x="16" y="36" width="68" height="7" rx="3" fill="{BRONZE_D}"/>\n'
   f'  <path d="M36 88 H64 L60 80 H40 Z" fill="{BRONZE_D}"/>\n'
   '  <g fill="#E8C35A"><circle cx="34" cy="34" r="3"/><circle cx="44" cy="31" r="3"/><circle cx="54" cy="33" r="3"/><circle cx="40" cy="26" r="2.5"/><circle cx="50" cy="25" r="2.5"/></g>\n'
   '  <path d="M38 54 L62 70 M62 54 L38 70" stroke="#A9C9B4" stroke-width="3" stroke-linecap="round"/>'),
}

# The first clips, hand-written before this file existed.
CLIPS.update({
 "fire": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">
  <rect width="100" height="100" rx="12" fill="#2A1512"/>
  <path d="M50 92 C22 80 30 52 44 42 C42 56 55 56 53 46 C60 54 70 60 66 78 C80 68 76 50 68 42 C86 54 82 86 50 92 Z" fill="#E8542A"/>
  <path d="M50 88 C36 80 40 64 49 58 C48 68 57 66 56 58 C65 66 62 82 50 88 Z" fill="#F5B942"/>
</svg>
""",
 "moon": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">
  <rect width="100" height="100" rx="12" fill="#1E2A4A"/>
  <circle cx="50" cy="50" r="30" fill="#E4E7EC"/>
  <circle cx="40" cy="41" r="6" fill="#C6CBD4"/>
  <circle cx="61" cy="55" r="9" fill="#C6CBD4"/>
  <circle cx="47" cy="63" r="4" fill="#C6CBD4"/>
</svg>
""",
 "mountain": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">
  <rect width="100" height="100" rx="12" fill="#DDEAF5"/>
  <path d="M2 88 L30 40 L44 60 L64 24 L98 88 Z" fill="#7C8A9A"/>
  <path d="M30 40 L22 54 L38 54 Z" fill="#FFFFFF"/>
  <path d="M64 24 L55 40 L74 40 Z" fill="#FFFFFF"/>
</svg>
""",
 "sun": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">
  <rect width="100" height="100" rx="12" fill="#EAF2FA"/>
  <g stroke="#E8A33D" stroke-width="6" stroke-linecap="round">
    <line x1="50" y1="9" x2="50" y2="21"/><line x1="50" y1="79" x2="50" y2="91"/>
    <line x1="9" y1="50" x2="21" y2="50"/><line x1="79" y1="50" x2="91" y2="50"/>
    <line x1="21" y1="21" x2="30" y2="30"/><line x1="70" y1="70" x2="79" y2="79"/>
    <line x1="79" y1="21" x2="70" y2="30"/><line x1="30" y1="70" x2="21" y2="79"/>
  </g>
  <circle cx="50" cy="50" r="19" fill="#F5B942"/>
</svg>
""",
 "water": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">
  <rect width="100" height="100" rx="12" fill="#EAF4FA"/>
  <g stroke="#3A7CA5" stroke-width="6" fill="none" stroke-linecap="round">
    <path d="M14 38 q11 -11 22 0 t22 0 t22 0"/>
    <path d="M14 56 q11 -11 22 0 t22 0 t22 0"/>
    <path d="M14 74 q11 -11 22 0 t22 0 t22 0"/>
  </g>
</svg>
""",
})


# ── 八 in other guises: things that come in eights, each with 八 in a different type ──

def badges(pts, r=4.5):
    """Numbered discs 1, 2, … on the things to count, so the eight reads without words."""
    return "\n".join(f'  <circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="#FFFFFF" stroke="{INK}" stroke-width="1"/>\n'
                     + text(str(i + 1), "hei", x, y, r * 1.5) for i, (x, y) in enumerate(pts))


def ring(rad, start, step=45, n=8):
    """n points on a circle about the centre, clockwise from `start` degrees (0 = right)."""
    return [(50 + rad * math.cos(math.radians(start + step * i)), 50 + rad * math.sin(math.radians(start + step * i)))
            for i in range(n)]


def octopus():
    arms = "".join(
        f'<path d="M{30 + i * 40 / 7:.1f} 46 Q{24 + i * 52 / 7:.1f} {70 + (i % 2) * 6} {14 + i * 72 / 7:.1f} {80 + (i % 2) * 8}'
        f' q{-3 if i < 4 else 3} 4 {-7 if i < 4 else 7} 0"/>' for i in range(8))
    return svg("#CFE4EF", f'  <g fill="none" stroke="#D9655B" stroke-width="6" stroke-linecap="round">{arms}</g>\n'
               '  <ellipse cx="50" cy="32" rx="22" ry="20" fill="#D9655B"/>\n'
               '  <g fill="#FFFFFF"><circle cx="42" cy="38" r="4.5"/><circle cx="58" cy="38" r="4.5"/></g>\n'
               f'  <g fill="{INK}"><circle cx="43" cy="39" r="2.2"/><circle cx="59" cy="39" r="2.2"/></g>\n'
               + text("八", "kai", 86, 14, 18) + "\n"
               + badges([(14 + i * 72 / 7, 80 + (i % 2) * 8) for i in range(8)]))


def spider():
    """Hanging on its thread, four legs a side; legs numbered round the body."""
    knees = [(30, 24), (24, 38), (24, 52), (30, 66)]
    feet = [(16, 30), (11, 46), (11, 62), (18, 80)]
    hips = [(46, 42), (44, 45), (44, 48), (46, 51)]
    legs = "".join(f'<path d="M{h[0]} {h[1]} L{k[0]} {k[1]} L{f[0]} {f[1]}"/><path d="M{100 - h[0]} {h[1]} L{100 - k[0]} {k[1]} L{100 - f[0]} {f[1]}"/>'
                   for h, k, f in zip(hips, knees, feet))
    return svg("#EEF0E6", f'  <path d="M50 0 V40" stroke="#9A9A8E" stroke-width="1"/>\n'
               f'  <g fill="none" stroke="#3B3430" stroke-width="3" stroke-linecap="round" stroke-linejoin="round">{legs}</g>\n'
               '  <ellipse cx="50" cy="64" rx="12" ry="14" fill="#3B3430"/>\n  <circle cx="50" cy="46" r="9" fill="#3B3430"/>\n'
               '  <ellipse cx="50" cy="62" rx="4" ry="6" fill="#6E625A"/>\n'
               '  <g fill="#FFFFFF"><circle cx="47" cy="43" r="1.6"/><circle cx="53" cy="43" r="1.6"/></g>\n'
               + text("八", "hei", 86, 11, 13) + "\n"
               + badges(feet + [(100 - x, y) for x, y in reversed(feet)]))


def octagon():
    pts = " ".join(f"{50 + 36 * math.cos(math.radians(22.5 + 45 * i)):.1f},{50 + 36 * math.sin(math.radians(22.5 + 45 * i)):.1f}"
                   for i in range(8))
    return svg(PAPER, f'  <polygon points="{pts}" fill="#F5D27A" stroke="{NODE}" stroke-width="3" stroke-linejoin="round"/>\n'
               + text("八", "song", 50, 50, 36) + "\n" + badges(ring(43, -90)))  # just outside each side


# Trigrams clockwise from the top in the Fuxi (先天) order, lines listed inner → outer
# (bottom → top): 1 a solid yang line, 0 a broken yin line.
TRIGRAMS = ["111", "011", "010", "001", "000", "100", "101", "110"]  # 乾 巽 坎 艮 坤 震 离 兑


def bagua():
    bars = []
    for i, lines in enumerate(TRIGRAMS):
        g = []
        for j, yang in enumerate(lines):
            y = 50 - 23 - j * 5.5
            g.append(f'<rect x="41" y="{y:.1f}" width="18" height="3.4"/>' if yang == "1" else
                     f'<rect x="41" y="{y:.1f}" width="7.5" height="3.4"/><rect x="51.5" y="{y:.1f}" width="7.5" height="3.4"/>')
        bars.append(f'<g transform="rotate({45 * i} 50 50)">{"".join(g)}</g>')
    taiji = (f'  <circle cx="50" cy="50" r="13" fill="#FFFFFF" stroke="{INK}" stroke-width="1.5"/>\n'
             f'  <path d="M50 37 A13 13 0 0 1 50 63 A6.5 6.5 0 0 1 50 50 A6.5 6.5 0 0 0 50 37 Z" fill="{INK}"/>\n'
             f'  <circle cx="50" cy="43.5" r="2" fill="{INK}"/><circle cx="50" cy="56.5" r="2" fill="#FFFFFF"/>')
    return svg("#F1EBDD", f'  <g fill="{INK}">{"".join(bars)}</g>\n{taiji}\n' + text("八", "hei", 88, 12, 14))


def die():
    top, right, bottom, left, c = (50, 8), (88, 50), (50, 92), (12, 50), (42, 54)

    def face(a, z, fill):
        return f'<path d="M{a[0]} {a[1]} L{z[0]} {z[1]} L{c[0]} {c[1]} Z" fill="{fill}"/>'
    return svg(PAPER, '  <g stroke="#FFFFFF" stroke-width="1.5" stroke-linejoin="round">'
               + face(top, left, "#5B9BC4") + face(top, right, "#3A7CA5") + face(left, bottom, "#2E6688")
               + face(right, bottom, "#24557A") + '</g>\n'
               + text("8", "hei", 60, 37, 20, "#FFFFFF") + "\n" + text("4", "hei", 59, 67, 11, "#B7D3E6"))  # 4 borders 8 on the live d8


def star_anise():
    pod = ('<path d="M50 50 Q60 33 50 13 Q40 33 50 50 Z" fill="#8A4B2A"/>'
           '<ellipse cx="50" cy="30" rx="3.2" ry="6" fill="#D9A066"/>')
    pods = "".join(f'<g transform="rotate({45 * i} 50 50)">{pod}</g>' for i in range(8))
    return svg("#F3EBDD", f'  {pods}\n  <circle cx="50" cy="50" r="5" fill="#6B3A20"/>\n' + text("八", "kai", 91, 91, 11) + "\n"
               + badges(ring(43, -90)))  # just past each pod tip


def rod_board(hi):
    """Rod numerals 1–9 (縦式: n upright rods; from 6, one rod across the top stands
    for five), `hi` highlighted."""
    cells = []
    for n in range(1, 10):
        x0, y0 = 11 + (n - 1) % 3 * 27, 11 + (n - 1) // 3 * 27
        on = n == hi
        fill = BAMBOO if on else "#C9BFA9"
        cells.append(f'<rect x="{x0}" y="{y0}" width="24" height="24" rx="3" fill="{"#F5D27A" if on else "#EEE6D4"}"/>')
        ups = n if n <= 5 else n - 5
        w = ups * 3 + (ups - 1) * 1.6
        top = y0 + (8 if n > 5 else 5)
        cells += [f'<rect x="{x0 + 12 - w / 2 + k * 4.6:.1f}" y="{top}" width="3" height="{19 - (top - y0) + 2}" rx="1.5" fill="{fill}"/>'
                  for k in range(ups)]
        if n > 5:
            cells.append(f'<rect x="{x0 + 4}" y="{y0 + 4}" width="16" height="3" rx="1.5" fill="{fill}"/>')
    return svg(PAPER, "  " + "".join(cells))


def type_styles(glyph):
    """`glyph` in the three everyday type styles: 楷, 宋, 黑."""
    return svg(PAPER, f'  <path d="M36 22 V78 M64 22 V78" stroke="{GRID}" stroke-width="1" stroke-dasharray="3 3"/>\n'
               + "\n".join(text(glyph, f, x, 50, 26) for f, x in [("kai", 19), ("song", 50), ("hei", 81)]))


# ── 一 二 十 in other guises, the same way ──

FINGERS = [(-8.6, 19), (-2.9, 21), (2.9, 19), (8.6, 15)]  # index → little: x, length


def hand(x, y, up, s=1.0, flip=False, fan=0):
    """A raised hand, wrist at (x, y), thumb on the left (flip: on the right). `up` is
    the set of raised fingers, 0 = thumb … 4 = little; the others fold down. `fan`
    spreads the raised fingers by that many degrees apiece. Returns (svg, tips): the
    raised fingertips in absolute coordinates, thumb first."""
    sx = -s if flip else s
    parts = [f'<rect x="-10" y="-2" width="20" height="14" fill="{SKIN_D}"/>',
             '<path d="M-13 -22 Q-13 -26 -9 -26 H9 Q13 -26 13 -22 V-6 Q13 0 6 0 H-6 Q-13 0 -13 -6 Z"/>']
    tips = []
    if 0 in up:
        parts.append('<rect x="-15" y="-26" width="6" height="16" rx="3" transform="rotate(-35 -12 -10)"/>')
        tips.append((-19.5, -20.7))
    else:
        parts.append(f'<rect x="-11" y="-17" width="13" height="6" rx="3" stroke="{SKIN_D}" stroke-width="1"/>')
    for i, (fx, n) in enumerate(FINGERS, 1):
        if i in up:
            a = fan * (i - 2.5)
            t = f' transform="rotate({a} {fx} -22)"' if a else ""
            parts.append(f'<rect x="{fx - 2.7}" y="{-24 - n}" width="5.4" height="{n + 2}" rx="2.7"{t}/>')
            reach = n + 2 - 3
            tips.append((fx + reach * math.sin(math.radians(a)), -22 - reach * math.cos(math.radians(a))))
        else:
            parts.append(f'<rect x="{fx - 2.7}" y="-29" width="5.4" height="8" rx="2.7" stroke="{SKIN_D}" stroke-width="1"/>')
    g = f'  <g transform="translate({x} {y}) scale({sx} {s})" fill="{SKIN}">{"".join(parts)}</g>'
    return g, [(x + sx * tx, y + s * ty) for tx, ty in tips]


def raised(n, glyph, font):
    """n fingers up (index first), each numbered."""
    g, tips = hand(50, 90, set(range(1, n + 1)), 1.8, fan=10 if n > 1 else 0)
    return svg("#EAF2FA", g + "\n" + text(glyph, font, 86, 14, 16) + "\n" + badges(tips, 5))


def ten_fingers():
    """Both hands open, thumbs in; counted little finger to little finger."""
    left, lt = hand(24, 90, {0, 1, 2, 3, 4}, 1.1, flip=True, fan=8)
    right, rt = hand(76, 90, {0, 1, 2, 3, 4}, 1.1, fan=8)
    return svg("#EAF2FA", left + "\n" + right + "\n" + text("十", "kai", 50, 14, 18) + "\n"
               + badges(lt[::-1] + rt, 3.6))


def die_face(glyph, font):
    """The one face of a die: a big red pip, as on Chinese and Japanese dice."""
    dots = '<circle cx="50" cy="50" r="11" fill="#C8102E"/>'
    return svg(PAPER, '  <rect x="18" y="20" width="66" height="66" rx="12" fill="#D9D2C2"/>\n'
               f'  <rect x="16" y="16" width="66" height="66" rx="12" fill="#FFFFFF" stroke="#BDB4A2" stroke-width="1.5"/>\n'
               f'  <g transform="translate(-1 -1)">{dots}</g>\n' + text(glyph, font, 90, 92, 11))


def wheel(cx, cy, r):
    spokes = "".join(f'<path d="M{cx} {cy} L{cx + r * math.cos(math.radians(a)):.1f} {cy + r * math.sin(math.radians(a)):.1f}"/>'
                     for a in range(0, 360, 30))
    return (f'  <g stroke="#9A9A8E" stroke-width="0.8">{spokes}</g>\n'
            f'  <circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{INK}" stroke-width="4"/>')


def unicycle():
    return svg("#E6EEF2", wheel(50, 70, 20) + "\n"
               '  <path d="M50 70 V30" stroke="#C0504D" stroke-width="4" stroke-linecap="round"/>\n'
               f'  <ellipse cx="50" cy="26" rx="11" ry="4" fill="{INK}"/>\n'
               f'  <path d="M42 76 L58 64" stroke="{INK}" stroke-width="2.5" stroke-linecap="round"/>\n'
               + text("一", "song", 14, 14, 14) + "\n" + badges([(50, 70)], 4.5))


def bicycle():
    frame = "M26 66 L46 68 L40 38 Z M40 38 L68 40 L46 68 M68 40 L74 66"
    return svg("#E6EEF2", wheel(26, 66, 17) + "\n" + wheel(74, 66, 17) + "\n"
               f'  <path d="{frame}" fill="none" stroke="#3A7CA5" stroke-width="3.5" stroke-linejoin="round" stroke-linecap="round"/>\n'
               f'  <ellipse cx="39" cy="34" rx="8" ry="3" fill="{INK}"/>\n'
               f'  <path d="M68 40 L67 32 L76 30" fill="none" stroke="{INK}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>\n'
               + text("二", "hei", 14, 14, 14) + "\n" + badges([(26, 66), (74, 66)], 4.5))


def chopsticks():
    def stick(x1, y1, x2, y2, w1, w2):
        dx, dy = x2 - x1, y2 - y1
        n = math.hypot(dx, dy)
        px, py = -dy / n, dx / n
        pts = [(x1 + px * w1 / 2, y1 + py * w1 / 2), (x2 + px * w2 / 2, y2 + py * w2 / 2),
               (x2 - px * w2 / 2, y2 - py * w2 / 2), (x1 - px * w1 / 2, y1 - py * w1 / 2)]
        return '<polygon points="' + " ".join(f"{a:.1f},{b:.1f}" for a, b in pts) + '"/>'
    return svg("#F3EBDD", '  <rect x="62" y="58" width="16" height="7" rx="3.5" fill="#B7C9D6"/>\n'
               f'  <g fill="#8A4B2A">{stick(14, 28, 88, 68, 5.5, 2.5)}{stick(10, 40, 86, 74, 5.5, 2.5)}</g>\n'
               + text("二", "kai", 86, 16, 16) + "\n" + badges([(14, 28), (10, 40)], 4.5))


def ten_rods():
    """10 as rod numerals: one rod across in the tens place (tens are 横式), the
    units place left empty, since rods had no zero."""
    return svg(PAPER, '  <rect x="14" y="33" width="34" height="34" rx="4" fill="#F5D27A"/>\n'
               '  <rect x="52" y="33" width="34" height="34" rx="4" fill="none" stroke="#B9AE98" stroke-width="1.5" stroke-dasharray="4 3"/>\n'
               f'  <rect x="19" y="48" width="24" height="4" rx="2" fill="{BAMBOO}"/>')


def bowling():
    """Ten pins from above, numbered as bowlers do: 1 at the front, 7–10 at the back."""
    pins = [(50 + (j - k / 2) * 13, 76 - 14 * k) for k in range(4) for j in range(k + 1)]
    rings = "".join(f'<circle cx="{x:.1f}" cy="{y}" r="6"/>' for x, y in pins)
    return svg("#E9D3A6", '  <g stroke="#D4B97F" stroke-width="1"><path d="M20 0 V100 M35 0 V100 M65 0 V100 M80 0 V100"/></g>\n'
               f'  <g fill="#C0504D">{rings}</g>\n'
               '  <circle cx="50" cy="98" r="9" fill="#2B3A55"/>\n'
               + text("十", "hei", 88, 12, 14) + "\n" + badges(pins, 4.2))


# One scene, a different focus per number: the counted group in colour, the rest
# greyed and blurred, so you count what you look at, not everything in view. The "two"
# group is two different members of a kind (a red and a green apple), so it reads as
# two, never as a matched pair (双).
# Out of focus = washed toward pale grey, solid (not see-through), barely blurred: still
# clearly a pear, just not the one being counted.
DIM = ('  <defs><filter id="dim"><feColorMatrix type="saturate" values="0"/>'
       '<feComponentTransfer><feFuncR type="linear" slope=".45" intercept=".5"/>'
       '<feFuncG type="linear" slope=".45" intercept=".5"/><feFuncB type="linear" slope=".45" intercept=".5"/>'
       '</feComponentTransfer><feGaussianBlur stdDeviation=".5"/></filter></defs>')


def focus_scene(bg, ground, groups, focus, glyph, font, r=4.5):
    """`groups` maps a name to (svg, badge points); `focus` names the one in colour, or
    lists several (each group's badges count from 1)."""
    lit = [focus] if isinstance(focus, str) else focus
    out = [DIM, f"  {ground}"]
    for name, (g, _) in groups.items():
        out.append(f"  <g{'' if name in lit else ' filter=\"url(#dim)\"'}>{g}</g>")
    return svg(bg, "\n".join(out) + "\n" + text(glyph, font, 86, 14, 16) + "\n"
               + "\n".join(badges(groups[name][1], r) for name in lit))


def apple(cx, cy, fill, dark):
    body = (f"M{cx} {cy - 11} C{cx + 6} {cy - 16} {cx + 15} {cy - 12} {cx + 15} {cy - 1} "
            f"C{cx + 15} {cy + 10} {cx + 7} {cy + 15} {cx} {cy + 12} C{cx - 7} {cy + 15} {cx - 15} {cy + 10} "
            f"{cx - 15} {cy - 1} C{cx - 15} {cy - 12} {cx - 6} {cy - 16} {cx} {cy - 11} Z")
    return (f'<path d="{body}" fill="{fill}" stroke="{dark}" stroke-width="1"/>'
            f'<path d="M{cx} {cy - 11} q0 -6 3 -9" fill="none" stroke="#6B4423" stroke-width="2" stroke-linecap="round"/>'
            f'<ellipse cx="{cx + 7}" cy="{cy - 16}" rx="4.5" ry="2.2" fill="#5E8C3A" transform="rotate(-25 {cx + 7} {cy - 16})"/>'
            f'<ellipse cx="{cx - 7}" cy="{cy - 4}" rx="3" ry="5" fill="#FFFFFF" opacity=".3"/>')


def pear(cx, cy):
    body = (f"M{cx} {cy - 21} C{cx + 5} {cy - 21} {cx + 6} {cy - 13} {cx + 8} {cy - 6} "
            f"C{cx + 16} {cy + 2} {cx + 15} {cy + 17} {cx} {cy + 17} C{cx - 15} {cy + 17} {cx - 16} {cy + 2} "
            f"{cx - 8} {cy - 6} C{cx - 6} {cy - 13} {cx - 5} {cy - 21} {cx} {cy - 21} Z")
    return (f'<path d="{body}" fill="#D4C64A" stroke="#9C9030" stroke-width="1"/>'
            f'<path d="M{cx} {cy - 21} q1 -5 4 -7" fill="none" stroke="#6B4423" stroke-width="2" stroke-linecap="round"/>'
            f'<ellipse cx="{cx - 6}" cy="{cy + 4}" rx="3" ry="6" fill="#FFFFFF" opacity=".3"/>')


def balls(focus, glyph, font):
    """One oval rugby ball (CN 橄榄球, "olive ball"), two round ones: tennis and football."""
    rugby = ('<g transform="rotate(-20 25 62)"><ellipse cx="25" cy="62" rx="17" ry="10.5" fill="#A0522D" stroke="#6E3519" stroke-width="1"/>'
             '<path d="M13 62 H37" stroke="#FFFFFF" stroke-width="1.6"/>'
             '<path d="M19 59.5 V64.5 M23 59.5 V64.5 M27 59.5 V64.5 M31 59.5 V64.5" stroke="#FFFFFF" stroke-width="1.2"/></g>')
    tennis = ('<circle cx="55" cy="65" r="9" fill="#D4E03A" stroke="#A5AE24" stroke-width="1"/>'
              '<path d="M49.5 58.5 Q55 65 49.5 71.5 M60.5 58.5 Q55 65 60.5 71.5" fill="none" stroke="#FFFFFF" stroke-width="1.6"/>')
    pent = "l4.3 3.1 -1.6 5 h-5.4 l-1.6 -5 Z"
    football = (f'<circle cx="80" cy="60" r="14" fill="#FFFFFF" stroke="{INK}" stroke-width="1.2"/>'
                f'<g fill="{INK}"><path d="M80 54.5 {pent}"/><path d="M68.5 52 l3.5 2.6 -1.3 4.2 h-3.1 Z"/>'
                '<path d="M91.5 52 l-3.5 2.6 1.3 4.2 h3.1 Z"/><path d="M74.5 71.5 l2 -3.8 h4 l-0.8 5.5 Z"/>'
                '<path d="M85.5 71.5 l-2 -3.8 h-4 l0.8 5.5 Z"/></g>')
    groups = {"one": (rugby, [(25, 44)]), "two": (tennis + football, [(55, 50), (80, 40)])}
    return focus_scene("#E3EEF6", '<rect x="0" y="74" width="100" height="26" fill="#7DB35A"/>'
                       '<path d="M0 74 H100" stroke="#5E9A3E" stroke-width="2"/>', groups, focus, glyph, font)


# Scene A's goods, each about 11 wide and 12 tall, standing on a shelf at y `b`.
def shrunk(g, cx, cy, s):
    return f'<g transform="translate({cx} {cy}) scale({s})">{g}</g>'


def orange(cx, b):
    return (f'<circle cx="{cx}" cy="{b - 5.5}" r="5.5" fill="#F28C28" stroke="#C26A12" stroke-width=".6"/>'
            f'<ellipse cx="{cx + 1.5}" cy="{b - 11}" rx="2" ry="1" fill="#5E8C3A"/>')


def small_tin(cx, b, band):
    return (f'<rect x="{cx - 5}" y="{b - 12}" width="10" height="12" fill="#B8BEC4" stroke="#868D95" stroke-width=".6"/>'
            f'<rect x="{cx - 5}" y="{b - 9}" width="10" height="6" fill="{band}"/>'
            f'<ellipse cx="{cx}" cy="{b - 12}" rx="5" ry="1.4" fill="#D5DADF" stroke="#868D95" stroke-width=".6"/>')


def eggplant(cx, b):
    return (f'<ellipse cx="{cx}" cy="{b - 5}" rx="4.6" ry="5.2" fill="#5B2A6E" stroke="#3D1A4A" stroke-width=".6"/>'
            f'<path d="M{cx - 3.5} {b - 9.5} Q{cx} {b - 7} {cx + 3.5} {b - 9.5} L{cx} {b - 11.5} Z" fill="#5E8C3A"/>'
            f'<path d="M{cx} {b - 11.5} v-1.8" stroke="#5E8C3A" stroke-width="1.2"/>')


def onion(cx, b):
    return (f'<path d="M{cx} {b - 12} Q{cx + 1} {b - 9} {cx + 5} {b - 6} Q{cx + 6} {b - 1} {cx} {b} '
            f'Q{cx - 6} {b - 1} {cx - 5} {b - 6} Q{cx - 1} {b - 9} {cx} {b - 12} Z" fill="#9C3D6B" stroke="#6E2649" stroke-width=".6"/>'
            f'<path d="M{cx - 2.5} {b - 6} Q{cx} {b - 2} {cx + 2.5} {b - 6}" fill="none" stroke="#C77399" stroke-width=".6"/>')


def lemon(cx, b):
    return (f'<ellipse cx="{cx}" cy="{b - 4}" rx="5.2" ry="4" fill="#F2D43A" stroke="#C2A41A" stroke-width=".6"/>'
            f'<circle cx="{cx - 5.4}" cy="{b - 4}" r="1" fill="#F2D43A"/><circle cx="{cx + 5.4}" cy="{b - 4}" r="1" fill="#F2D43A"/>')


def bottle(cx, b, glass, label):
    return (f'<path d="M{cx - 3.5} {b} V{b - 7} Q{cx - 3.5} {b - 9} {cx - 1.5} {b - 10} V{b - 13} H{cx + 1.5} '
            f'V{b - 10} Q{cx + 3.5} {b - 9} {cx + 3.5} {b - 7} V{b} Z" fill="{glass}"/>'
            f'<rect x="{cx - 3.5}" y="{b - 6}" width="7" height="3.5" fill="{label}"/>'
            f'<rect x="{cx - 1.8}" y="{b - 14}" width="3.6" height="1.6" fill="#C0504D"/>')


def potato(cx, b):
    return (f'<path d="M{cx - 5.5} {b - 3} Q{cx - 6} {b - 8} {cx - 1} {b - 8} Q{cx + 5.5} {b - 9} {cx + 5.5} {b - 4} '
            f'Q{cx + 5.5} {b} {cx} {b} Q{cx - 5} {b + .3} {cx - 5.5} {b - 3} Z" fill="#C49A5A" stroke="#8C6A2E" stroke-width=".6"/>'
            f'<g fill="#8C6A2E"><circle cx="{cx - 2}" cy="{b - 5}" r=".5"/><circle cx="{cx + 2}" cy="{b - 3}" r=".5"/></g>')


# Scene A (1–5): one fixed pantry, five shelves of five slots. A gap splits each shelf
# into groups, so there are two groups each of 1–4 and one of 5, all different goods;
# the card for n lights every group of n. Two groups lit, of different things, say "n of
# something" rather than "this pear".
#
# The scene is data, a clip one view of it: PANTRY lists the objects, a focus is a
# filter over them, and shelves() draws the scene with the matching groups lit. The
# same scene can then serve other foci (a kind, a colour, a shelf) without new art.

# kind → draw(x, shelf y, colour); colour is None for goods that come in one colour.
GOODS = {
    "orange": lambda x, b, c: orange(x, b),
    "tin": small_tin,
    "pear": lambda x, b, c: shrunk(pear(0, 0), x, b - 5.2, .3),
    "eggplant": lambda x, b, c: eggplant(x, b),
    "onion": lambda x, b, c: onion(x, b),
    "lemon": lambda x, b, c: lemon(x, b),
    "apple": lambda x, b, c: shrunk(apple(0, 0, *c), x, b - 5.6, .38),
    "bottle": lambda x, b, c: bottle(x, b, *c),
    "potato": lambda x, b, c: potato(x, b),
}

# (group, kind, shelf, colours or a count), groups left to right along each shelf.
PANTRY_GROUPS = [
    ("5", "orange", 0, 5),
    ("4a", "tin", 1, ["#C0504D", "#3A7CA5", "#E0A43A", "#5E8C3A"]),
    ("1a", "pear", 1, 1),
    ("1b", "eggplant", 2, 1),
    ("4b", "onion", 2, 4),
    ("3a", "lemon", 3, 3),
    ("2a", "apple", 3, [("#C8302E", "#8E1F1C"), ("#8CBF4A", "#5E8C3A")]),  # red, green
    ("2b", "bottle", 4, [("#4A2A1A", "#F6F1E6"), ("#3E6B3A", "#F2D43A")]),  # soy sauce, vinegar
    ("3b", "potato", 4, 3),
]
SHELF_Y = [37, 52, 67, 82, 97]

# kind → its words: CN noun (counted with 个), JP noun and counter, EN singular / plural,
# and an optional EN note for when it is lit.
WORDS = {
    "orange": ("橙子", "オレンジ", "つ", "orange", "oranges"),
    "tin": ("罐头", "缶詰", "つ", "tin", "tins"),
    "pear": ("梨", "梨", "つ", "pear", "pears"),
    "eggplant": ("茄子", "ナス", "つ", "aubergine", "aubergines"),
    "onion": ("洋葱", "玉ねぎ", "つ", "onion", "onions"),
    "lemon": ("柠檬", "レモン", "つ", "lemon", "lemons"),
    "apple": ("苹果", "りんご", "つ", "apple", "apples"),
    "bottle": ("瓶子", "瓶", "本", "bottle", "bottles", "Japanese counts bottles with 本"),
    "potato": ("土豆", "じゃがいも", "つ", "potato", "potatoes"),
}


def count_caption(n):
    """'n of each lit kind' in all three languages, for the count-n focus."""
    kinds = list(dict.fromkeys(o["kind"] for o in PANTRY if o["count"] == n))
    cn_n = "两" if n == 2 else NUMERALS[n]
    cn = "，".join(f"{cn_n}个{WORDS[k][0]}" for k in kinds)
    jp = "、".join(f"{WORDS[k][1]}が{NUMERALS[n]}{WORDS[k][2]}" for k in kinds)
    en = ", ".join(f"{NUMBERS[n]} {WORDS[k][3 if n == 1 else 4]}" for k in kinds)
    notes = [WORDS[k][5] for k in kinds if len(WORDS[k]) > 5]
    if n == 2:
        cn += "：数东西说“两个”，不说“二个”"
        notes.insert(0, "counting things, Chinese says 两个, not 二个")
    return {"cn": cn, "jp": jp, "en": en + (f" ({'; '.join(notes)})" if notes else "")}


def pantry_objects(slot=14.5, gap=9):
    """Every object in the pantry, with its group, kind, colour, shelf, slot and place."""
    objs = []
    for shelf, b in enumerate(SHELF_Y):
        row = [g for g in PANTRY_GROUPS if g[2] == shelf]
        x = 50 - (5 * slot + gap * (len(row) - 1)) / 2 + slot / 2
        slot_no = 0
        for group, kind, _, colours in row:
            colours = colours if isinstance(colours, list) else [None] * colours
            for i, c in enumerate(colours):
                objs.append({"group": group, "count": len(colours), "kind": kind, "colour": c, "shelf": shelf,
                             "slot": slot_no, "x": round(x + slot * i, 2), "b": b})
                slot_no += 1
            x += slot * len(colours) + gap
    return objs


PANTRY = pantry_objects()


def shelves(focus, glyph, font):
    """The pantry with every group that holds an object matching `focus` lit."""
    groups = {}
    for o in PANTRY:
        g, pts = groups.setdefault(o["group"], ("", []))
        groups[o["group"]] = (g + GOODS[o["kind"]](o["x"], o["b"], o["colour"]), pts + [(o["x"] + 4, o["b"] - 11)])
    lit = list(dict.fromkeys(o["group"] for o in PANTRY if focus(o)))
    boards = "".join(f'<rect x="5" y="{b}" width="90" height="2.5"/>' for b in SHELF_Y)
    rack = ('<g fill="#B08D62"><rect x="5" y="24" width="2.5" height="76"/><rect x="92.5" y="24" width="2.5" height="76"/></g>'
            f'<g fill="#C9A77C">{boards}</g>')
    return focus_scene("#EAF2EC", rack, groups, lit, glyph, font, r=2.8)


def carton(n, glyph, font):
    """A 10-egg carton (the standard pack in Japan), 2 rows of 5, seen from above. The
    top row fills first, so 6 = a full row + 1, as on a ten-frame, and reads without
    numbers; 0 is the empty box."""
    cells = [(18 + 16 * (i % 5), 49 + 22 * (i // 5)) for i in range(10)]
    tray = ('  <rect x="5" y="34" width="90" height="52" rx="5" fill="#C9C2B4" stroke="#9A9282" stroke-width="1"/>\n'
            '  <path d="M5 60 H95" stroke="#A9A190" stroke-width="1.5"/>\n'
            + "".join(f'  <ellipse cx="{x}" cy="{y}" rx="7" ry="8.5" fill="#B3AB9B"/>\n' for x, y in cells))
    eggs = "".join(f'  <ellipse cx="{x}" cy="{y - .8}" rx="6.2" ry="7.8" fill="#F8F2E6" stroke="#B8AC94" stroke-width=".7"/>'
                   f'<ellipse cx="{x - 2}" cy="{y - 3.5}" rx="1.8" ry="2.6" fill="#FFFFFF"/>\n' for x, y in cells[:n])
    return svg("#F3ECE0", tray + eggs + text(glyph, font, 86, 14, 16))


def mooncake_divided():
    """八's original sense, "divide" (說文 別也，象分別相背之形): a mooncake cut in two,
    the halves leaning apart so the gap between them is 八, a cleaver (刀) below, the
    way 分 stacks 八 over 刀. Seen from above: scalloped rim, an embossed ring and flower."""
    cx, cy, r = 50, 42, 25
    rim = "".join(f'<circle cx="{cx + r * math.cos(math.radians(a)):.1f}" cy="{cy + r * math.sin(math.radians(a)):.1f}" r="3.6"/>'
                  for a in range(0, 360, 20))
    petals = "".join(f'<ellipse cx="{cx}" cy="{cy - 6}" rx="3" ry="5.5" transform="rotate({a} {cx} {cy})"/>' for a in range(0, 360, 60))
    cake = (f'<g fill="#B8732E">{rim}</g><circle cx="{cx}" cy="{cy}" r="{r}" fill="#D4924A"/>'
            f'<circle cx="{cx}" cy="{cy}" r="{r - 6}" fill="none" stroke="#B8732E" stroke-width="1.6"/>'
            f'<g fill="#B8732E">{petals}</g><circle cx="{cx}" cy="{cy}" r="2.6" fill="#D4924A"/>'
            # the cut face: lotus paste with a slice of salted yolk
            f'<rect x="{cx - 1.4}" y="{cy - r - 4}" width="2.8" height="{2 * r + 8}" fill="#7A4A26"/>'
            f'<rect x="{cx - 1.4}" y="{cy - 6}" width="2.8" height="12" fill="#F2B33A"/>')
    top = cy - r - 4

    def half(side, dx, rot):
        return (f'  <g transform="translate({dx} 0) rotate({rot} {cx} {top})">'
                f'<g clip-path="url(#{side})">{cake}</g></g>')
    defs = (f'  <defs><clipPath id="l"><rect x="0" y="0" width="{cx}" height="100"/></clipPath>'
            f'<clipPath id="r"><rect x="{cx}" y="0" width="{100 - cx}" height="100"/></clipPath></defs>')
    knife = ('  <path d="M24 78 H66 V88 Q44 92 26 89 Q22 84 24 78 Z" fill="#B8BEC4"/>'
             '<path d="M26 89 Q44 92 66 88" fill="none" stroke="#868D95" stroke-width="1"/>'
             '<rect x="24" y="78" width="42" height="1.6" fill="#D5DADF"/>'
             '<rect x="66" y="80.5" width="18" height="5.5" rx="2.5" fill="#8A5A3B"/>'
             '<circle cx="71" cy="83.25" r=".9" fill="#D5DADF"/><circle cx="78" cy="83.25" r=".9" fill="#D5DADF"/>')
    return svg("#F3ECE0", "\n".join([defs, half("l", -2, 13), half("r", 2, -13), knife]))


# Openings: one box geometry for the whole family (匚 凵 冂 囗 …), seen straight on in the
# page plane so "open on the right" means something. Only the open side and the dressing
# change; the walls keep one size and thickness so the family lines up side by side.
BOX = (24, 26, 76, 78)   # outer x0, y0, x1, y1
WALL = 7


def walls(open_side, fill):
    """The three (or four) walls of BOX, leaving `open_side` ("top"/"right"/"bottom"/None) out."""
    x0, y0, x1, y1 = BOX
    sides = {"top": (x0, y0, x1 - x0, WALL), "bottom": (x0, y1 - WALL, x1 - x0, WALL),
             "left": (x0, y0, WALL, y1 - y0), "right": (x1 - WALL, y0, WALL, y1 - y0)}
    return "".join(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}"/>'
                   for k, (x, y, w, h) in sides.items() if k != open_side)


def side_box():
    """匚's original sense (說文 受物之器，象形): a square container for keeping things, here a
    wooden crate on its side with its open face to the right, as the glyph draws it. No
    back panel: the opening shows the wall behind, so the open side reads as open. Two
    scrolls lie on the floor of the crate, the lower one sticking out of the opening."""
    x0, y0, x1, y1 = BOX
    wood, wood_d = "#B9844F", "#8A5A3B"
    grain = (f'<path d="M{x0 + 4} {y0 + 3.5} H{x1 - 6} M{x0 + 10} {y1 - 3.5} H{x1 - 12} '
             f'M{x0 + 3.5} {y0 + 12} V{y1 - 14}" stroke="{wood_d}" stroke-width="1" fill="none"/>')
    # the hollow: a soft shadow under the lid and along the closed end
    shade = (f'<path d="M{x0 + WALL} {y0 + WALL} H{x1} V{y0 + WALL + 6} H{x0 + WALL + 6} V{y1 - WALL} H{x0 + WALL} Z" '
             f'fill="#24211F" opacity=".12"/>')

    def scroll(y, x_end, paper, cap):
        x = x0 + WALL + 3
        return (f'<rect x="{x}" y="{y}" width="{x_end - x}" height="10" rx="3" fill="{paper}"/>'
                f'<rect x="{x}" y="{y}" width="5" height="10" rx="2" fill="{cap}"/>'
                f'<rect x="{x_end - 5}" y="{y}" width="5" height="10" rx="2" fill="{cap}"/>')
    floor_in = y1 - WALL
    scrolls = scroll(floor_in - 10, x1 + 12, "#EFE3C4", "#7A4A26") + scroll(floor_in - 20, x1 - 10, "#E4D3A6", "#9E4A3A")
    floor = f'  <rect x="{-WIDE:g}" y="{y1}" width="{100 + 2 * WIDE:g}" height="{100 - y1}" fill="#D9CDB8"/>'
    # a cool grey-blue wall behind, so the paper of the scrolls stands off it
    return svg("#D7E0E6", "\n".join([floor, f'  {shade}{scrolls}', f'  {walls("right", wood)}{grain}']), wide=True)


def pit():
    """凵 (kǎn, cf. 坎 pit; 說文 張口也): an opening in the ground, cut away so the soil
    walls show 凵's shape: open at the top. A spade stands in the dug-out heap beside it."""
    x0, y0, x1, y1 = BOX
    soil, soil_d, hollow, grass = "#9C6B3F", "#7A5030", "#3E2A1C", "#7FA650"
    gx, gw = f"{-WIDE:g}", f"{100 + 2 * WIDE:g}"
    ground = (f'  <rect x="{gx}" y="{y0}" width="{gw}" height="{100 - y0}" fill="{soil}"/>'
              f'<rect x="{gx}" y="{y0}" width="{gw}" height="3" fill="{grass}"/>')
    hole = f'<rect x="{x0 + WALL}" y="{y0}" width="{x1 - x0 - 2 * WALL}" height="{y1 - y0 - WALL}" fill="{hollow}"/>'
    # the 凵 walls themselves, a shade darker than the soil around them
    wall = walls("top", soil_d)
    pebbles = "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="#B98A5A"/>'
                      for x, y, r in [(10, 50, 2), (14, 74, 1.6), (88, 60, 2.2), (90, 86, 1.6), (50, 90, 2),
                                      (-6, 62, 1.8), (-2, 88, 2.2), (106, 44, 1.8), (110, 76, 2)])
    heap = '<path d="M74 26 Q84 12 96 26 Z" fill="#B07B4A"/>'
    spade = ('<path d="M83 8 V20" stroke="#8A5A3B" stroke-width="2.4" stroke-linecap="round"/>'
             '<rect x="79.5" y="6" width="7" height="2.4" rx="1" fill="#8A5A3B"/>'
             '<path d="M79 19 H87 V24 Q83 28 79 24 Z" fill="#9AA3AC"/>')
    return svg("#DCEAF2", "\n".join([ground, f'  {wall}{hole}{pebbles}', f'  {heap}{spade}']), wide=True)


def far_gate():
    """冂 (jiōng; 說文 林外謂之冂，象遠界也: beyond the woods is 冂, the far border): a
    boundary gate out past the trees, posts and lintel on BOX, open at the bottom where
    the road runs through it."""
    x0, y0, x1, y1 = BOX
    gx, gw = -WIDE, 100 + 2 * WIDE
    field = f'  <rect x="{gx:g}" y="{y1}" width="{gw:g}" height="{100 - y1}" fill="#B8C98A"/>'
    road = f'<path d="M{x0 + WALL + 4} {y1} H{x1 - WALL - 4} L{x1 + 6} 100 H{x0 - 6} Z" fill="#DCCBA4"/>'
    # the woods on the horizon, behind the gate and seen through it
    trees = "".join(f'<rect x="{x - 1}" y="{y1 - 6}" width="2" height="6" fill="#6B5034"/>'
                    f'<circle cx="{x}" cy="{y1 - 9}" r="{r}" fill="{c}"/>'
                    for i, (x, r) in enumerate([(-10, 6), (-1, 7.5), (10, 6), (19, 7), (33, 6.5), (45, 7.5), (57, 6),
                                                (68, 7), (81, 6.5), (91, 7.5), (102, 6), (112, 7)])
                    for c in [("#5E8A4A", "#4F7A3E")[i % 2]])
    # plain weathered timber, no overhanging beam (that would read as a torii)
    gate = walls("bottom", "#8A6A48")
    grain = (f'<path d="M{x0 + 3.5} {y0 + 10} V{y1 - 6} M{x1 - 3.5} {y0 + 12} V{y1 - 10} M{x0 + 10} {y0 + 3.5} H{x1 - 12}" '
             f'stroke="#6B5034" stroke-width="1" fill="none"/>')
    return svg("#DDEAF0", "\n".join([field, f'  {trees}{road}', f'  {gate}{grain}']), wide=True)


def covered_basket():
    """冖 (mì; 說文 覆也, to cover): a cloth thrown over a basket, its top on BOX's lid line
    and its sides hanging down partway, so the cloth alone makes 冖; the basket shows below."""
    x0, y0, x1, y1 = BOX
    table = f'  <rect x="{-WIDE:g}" y="{y1}" width="{100 + 2 * WIDE:g}" height="{100 - y1}" fill="#9C6B3F"/>'
    basket = f'<rect x="{x0 + 3}" y="{y0 + 6}" width="{x1 - x0 - 6}" height="{y1 - y0 - 6}" rx="3" fill="#D2A764"/>'
    weave = "".join(f'<path d="M{x0 + 3} {y} H{x1 - 3}" stroke="#A97E3F" stroke-width="1.6"/>' for y in range(y0 + 18, y1, 6))
    # the cloth: a band over the top and the two sides hanging straight down, the 冖
    # strokes themselves; the basket's front shows between the hanging sides
    hem, band, inner = y0 + 36, y0 + 12, 8
    shape = (f'M{x0 - 2} {hem} V{y0 + 5} Q{x0 - 2} {y0} {x0 + 4} {y0} H{x1 - 4} Q{x1 + 2} {y0} {x1 + 2} {y0 + 5} '
             f'V{hem} Q{x1 - 1} {hem + 2} {x1 - 3} {hem - 1} Q{x1 - 5} {hem + 2} {x1 - inner} {hem} V{band + 3} '
             f'Q{x1 - inner} {band} {x1 - inner - 3} {band} H{x0 + inner + 3} Q{x0 + inner} {band} {x0 + inner} {band + 3} '
             f'V{hem} Q{x0 + 5} {hem + 2} {x0 + 3} {hem - 1} Q{x0 + 1} {hem + 2} {x0 - 2} {hem} Z')
    cloth = f'<path d="{shape}" fill="#3E5C8A"/>'
    clip = f'<clipPath id="cloth"><path d="{shape}"/></clipPath>'
    dots = ('<g clip-path="url(#cloth)" fill="#E8EEF6">' + "".join(
        f'<circle cx="{x}" cy="{y}" r="1.4"/>' for i, y in enumerate(range(y0 + 4, hem + 4, 7))
        for x in range(x0 + (i % 2) * 4, x1 + 4, 8)) + '</g>')
    return svg("#F1E6D8", "\n".join([f'  <defs>{clip}</defs>', table, f'  {basket}{weave}', f'  {cloth}{dots}']), wide=True)


def sheepfold():
    """囗 (wéi; 說文 回也，象回帀之形: to surround): a sheepfold walled on all four sides,
    seen from above, on BOX with no side open. Bigger than 口, as the radical is drawn.
    Seen a little from the front, so the walls stand up: the far wall shows its inner
    face, the near wall its outer face, and the walls cast shadows (light from top left)
    onto the grass outside and the yard inside."""
    x0, y0, x1, y1 = BOX
    h = 6                       # how much of a wall's face shows
    top, face, face_d, joint = "#B3AEA3", "#8C877D", "#6F6A60", "#7D786E"
    shadow = 'fill="#24211F" opacity=".22"'
    # outside: the fold's shadow falls down and right of it
    cast = f'<path d="M{x1} {y0 + 5} L{x1 + 6} {y0 + 10} V{y1 + h + 6} H{x0 + 6} L{x0} {y1 + h} H{x1} Z" {shadow}/>'
    yard = f'<rect x="{x0}" y="{y0}" width="{x1 - x0}" height="{y1 - y0}" fill="#CDBB8E"/>'
    # inside: the far wall's inner face, then the shadow the far and left walls throw on the yard
    inner = f'<rect x="{x0 + WALL}" y="{y0 + WALL}" width="{x1 - x0 - 2 * WALL}" height="{h}" fill="{face}"/>'
    yard_shade = (f'<path d="M{x0 + WALL} {y0 + WALL + h} H{x1 - WALL} V{y0 + WALL + h + 5} H{x0 + WALL + 5} '
                  f'V{y1 - WALL} H{x0 + WALL} Z" {shadow}/>')
    stones = walls(None, top)
    joints = "".join(f'<path d="M{x} {y0} v{WALL} M{x} {y1 - WALL} v{WALL}" stroke="{joint}" stroke-width="1"/>'
                     for x in range(x0 + 8, x1, 9)) + "".join(
        f'<path d="M{x0} {y} h{WALL} M{x1 - WALL} {y} h{WALL}" stroke="{joint}" stroke-width="1"/>'
        for y in range(y0 + 8, y1, 9))
    # the near wall's outer face, below its top
    near = (f'<rect x="{x0}" y="{y1}" width="{x1 - x0}" height="{h}" fill="{face_d}"/>' + "".join(
        f'<path d="M{x} {y1} v{h}" stroke="#5A564D" stroke-width="1"/>' for x in range(x0 + 4, x1, 9)))

    def sheep(x, y, rot):
        return (f'<g transform="rotate({rot} {x} {y})"><ellipse cx="{x + 1.5}" cy="{y + 2}" rx="6" ry="4.4" {shadow}/>'
                f'<ellipse cx="{x}" cy="{y}" rx="6" ry="4.4" fill="#F7F4EC"/>'
                f'<ellipse cx="{x + 6.5}" cy="{y}" rx="2.4" ry="2" fill="#3A3330"/></g>')
    flock = "".join(sheep(x, y, r) for x, y, r in [(44, 48, 20), (60, 44, -30), (50, 62, 160), (64, 62, 90)])
    tree = (f'<circle cx="108" cy="27" r="11" {shadow}/>'
            '<circle cx="104" cy="22" r="11" fill="#5E8A4A"/><circle cx="101" cy="19" r="5" fill="#76A15C"/>')
    return svg("#A9C47F", "\n".join([f'  {tree}{cast}', f'  {yard}{inner}{yard_shade}{stones}{joints}{near}', f'  {flock}']), wide=True)


def hiding_nook():
    """匸 (xì; 說文 衺徯，有所俠藏也。从乚，上有一覆之: a nook where something is tucked
    away, 乚 with a 一 laid over it): on BOX, the back wall and floor are one L (乚) and a
    separate board lies over the top, overhanging on the left as 匸's top stroke does
    (匚's is one piece with its wall). Open on the right like 匚, but dark inside: a cat
    is hidden in there, only its eyes showing, a trail of yarn leading in from outside."""
    x0, y0, x1, y1 = BOX
    wall, wall_d, board, board_d = "#A7A096", "#857E74", "#8A5A3B", "#6B4128"
    floor = f'  <rect x="{-WIDE:g}" y="{y1}" width="{100 + 2 * WIDE:g}" height="{100 - y1}" fill="#C9B89A"/>'
    dark = f'<rect x="{x0 + WALL}" y="{y0 + WALL}" width="{x1 - x0 - WALL}" height="{y1 - y0 - 2 * WALL}" fill="#2A2420"/>'
    # 乚: the back wall and the floor in one piece
    ell = (f'<path d="M{x0} {y0 + WALL + 1} H{x0 + WALL} V{y1 - WALL} H{x1} V{y1} H{x0} Z" fill="{wall}"/>'
           f'<path d="M{x0 + 3.5} {y0 + 14} V{y1 - 10}" stroke="{wall_d}" stroke-width="1"/>')
    # 一: the board laid over it, its own piece, overhanging left past the wall
    lid = (f'<rect x="{x0 - 7}" y="{y0}" width="{x1 - x0 + 7}" height="{WALL}" rx="1" fill="{board}"/>'
           f'<path d="M{x0 - 4} {y0 + 3.5} H{x1 - 8}" stroke="{board_d}" stroke-width="1"/>'
           f'<rect x="{x0 - 7}" y="{y0 + WALL}" width="{x1 - x0 + 7}" height="1.6" fill="#24211F" opacity=".25"/>')
    # the cat: two eyes in the dark, the ears a shade lighter than the shadow
    cx, cy = x0 + WALL + 15, y1 - WALL - 15
    cat = (f'<path d="M{cx - 9} {cy - 4} L{cx - 7} {cy - 12} L{cx - 3} {cy - 6} H{cx + 3} L{cx + 7} {cy - 12} L{cx + 9} {cy - 4} Z" fill="#352D28"/>'
           f'<ellipse cx="{cx}" cy="{cy}" rx="10" ry="7" fill="#352D28"/>'
           + "".join(f'<ellipse cx="{cx + dx}" cy="{cy - 1}" rx="2.4" ry="1.8" fill="#E8C34A"/>'
                     f'<ellipse cx="{cx + dx}" cy="{cy - 1}" rx=".7" ry="1.6" fill="#1A1512"/>' for dx in (-4, 4)))
    # the yarn outside the opening, its thread running into the nook
    yarn = (f'<path d="M{cx + 10} {y1 - WALL - 2} Q{x1 - 4} {y1 - WALL + 1} {x1 + 4} {y1 + 6} T{x1 + 22} {y1 + 9}" '
            f'stroke="#C8475A" stroke-width="1.2" fill="none"/>'
            f'<circle cx="{x1 + 26}" cy="{y1 + 7}" r="6" fill="#C8475A"/>'
            f'<path d="M{x1 + 21} {y1 + 5} Q{x1 + 26} {y1 + 1} {x1 + 31} {y1 + 6} M{x1 + 21} {y1 + 9} Q{x1 + 26} {y1 + 13} {x1 + 31} {y1 + 8}" '
            f'stroke="#9E3245" stroke-width="1" fill="none"/>')
    return svg("#E7DDCF", "\n".join([floor, f'  {dark}{cat}', f'  {ell}{lid}', f'  {yarn}']), wide=True)


def deep_house():
    """宀 (mián; 說文 交覆深屋也，象形: a deep house, its roof covering it from both sides):
    on BOX, a dark tiled roof across the top with its two sides hanging down like 冖's
    cloth, and the 丶 as the ornament on the ridge. Pale walls stand under it, the front
    cut away to show the lit room inside, where a pig sleeps (家 is 宀 over 豕)."""
    x0, y0, x1, y1 = BOX
    tile, tile_d, plaster, room = "#4A5560", "#36404A", "#EEE7DA", "#F2C77A"
    ground = f'  <rect x="{-WIDE:g}" y="{y1}" width="{100 + 2 * WIDE:g}" height="{100 - y1}" fill="#B8C98A"/>'
    # the house under the roof: plaster end walls, the lit room between them
    house = (f'<rect x="{x0 + 3}" y="{y0 + WALL}" width="{x1 - x0 - 6}" height="{y1 - y0 - WALL}" fill="{plaster}"/>'
             f'<rect x="{x0 + 11}" y="{y0 + WALL + 4}" width="{x1 - x0 - 22}" height="{y1 - y0 - WALL - 4}" fill="{room}"/>'
             f'<rect x="{x0 + 11}" y="{y0 + WALL + 4}" width="{x1 - x0 - 22}" height="5" fill="#24211F" opacity=".12"/>'
             f'<rect x="{x0 + 3}" y="{y1 - 2}" width="{x1 - x0 - 6}" height="2" fill="#B9AE9A"/>')
    # the pig asleep on the floor of the room
    px, py = 50, y1 - 9
    pig = (f'<ellipse cx="{px}" cy="{py}" rx="11" ry="7" fill="#E9A6A0"/>'
           f'<ellipse cx="{px + 10}" cy="{py + 1}" rx="5" ry="4.5" fill="#E9A6A0"/>'
           f'<ellipse cx="{px + 14}" cy="{py + 2}" rx="2" ry="1.6" fill="#D08480"/>'
           f'<path d="M{px + 8} {py - 3} l2 -4 l2 3.5 Z" fill="#D08480"/>'
           f'<path d="M{px + 9} {py} q1.5 1 3 0" stroke="#6B3F3A" stroke-width=".8" fill="none"/>'
           f'<path d="M{px - 11} {py - 2} q-3 -1 -2 -4" stroke="#D08480" stroke-width="1" fill="none"/>'
           + "".join(f'<rect x="{px + dx}" y="{py + 5}" width="2.4" height="2.6" rx="1" fill="#D08480"/>' for dx in (-7, -2, 3, 7)))
    # 冖 as roof: the top across BOX, a little proud of the walls, the sides hanging down
    hang, o = y0 + 28, 4
    roof = (f'<path d="M{x0 - o} {hang} V{y0 + 3} Q{x0 - o} {y0} {x0} {y0} H{x1} Q{x1 + o} {y0} {x1 + o} {y0 + 3} '
            f'V{hang} H{x1 + o - WALL} V{y0 + WALL} H{x0 - o + WALL} V{hang} Z" fill="{tile}"/>')
    rows = "".join(f'<path d="M{x0 - o + 1} {y} H{x1 + o - 1}" stroke="{tile_d}" stroke-width="1"/>' for y in (y0 + 2.5, y0 + 5))
    eaves = "".join(f'<path d="M{x + 1} {y0 + WALL + 3} V{hang - 1}" stroke="{tile_d}" stroke-width="1"/>'
                    for x in (x0 - o + 2, x0 - o + 4.5, x1 + o - WALL + 1.5, x1 + o - WALL + 4))
    # 丶: the ridge ornament, standing on the middle of the roof
    finial = f'<ellipse cx="50.5" cy="{y0 - 3.6}" rx="2.8" ry="4.4" transform="rotate(-30 50.5 {y0 - 3.6})" fill="{tile_d}"/>'
    return svg("#DCEAF2", "\n".join([ground, f'  {house}{pig}', f'  {roof}{rows}{eaves}{finial}']), wide=True)


def wrapping_person():
    """勹 (bāo; 說文 裹也。象人曲形，有所包裹: to wrap; a person curled over, wrapping
    something): a person kneeling in profile, facing left and bowed over a swaddled baby
    on their lap, as in the oracle-bone form. The bowed head is 勹's short 丿, the back
    arches along the top and down the right, and the folded legs run forward along the
    floor as the hook. The arms come down inside the curve and hold the baby."""
    x0, y0, x1, y1 = BOX
    coat, coat_d, coat_l = "#C0504D", "#9A3A38", "#D0706A"
    hair = "#2E2622"
    floor = f'  <rect x="{-WIDE:g}" y="{y1}" width="{100 + 2 * WIDE:g}" height="{100 - y1}" fill="#D9C7A8"/>'
    shadow = f'<ellipse cx="54" cy="{y1 + 1.5}" rx="28" ry="2.6" fill="#24211F" opacity=".16"/>'
    # body: neck front, the back arching over and down, seat on the heels, folded legs
    # forward along the floor to the knee, then up the thigh and the chest to the neck
    body = (f'<path d="M37 38 C40 {y0 + 1} 58 {y0 - 1} 68 {y0 + 6} C75 {y0 + 12} 77 48 74 60 '
            f'C78 66 78 73 75 {y1} L41 {y1} C35 {y1} 35 68 41 67 L58 65 '
            f'C52 58 46 50 42 44 Z" fill="{coat}"/>'
            f'<path d="M41 {y1 - 0.6} H74" stroke="{coat_d}" stroke-width="1.2"/>'
            f'<path d="M43 70.5 Q58 69 70 66" stroke="{coat_d}" stroke-width="1" fill="none" opacity=".7"/>')
    # the baby, swaddled, lying across the lap, its face to the left under the head
    bx, by = 49, 60
    baby = (f'<ellipse cx="{bx}" cy="{by}" rx="12" ry="6.5" fill="#BFD8E8" stroke="#7FA3BC" stroke-width=".9" transform="rotate(-6 {bx} {by})"/>'
            f'<path d="M{bx - 2} {by - 6} Q{bx + 4} {by} {bx} {by + 6}" stroke="#8FB0C7" stroke-width="1.1" fill="none"/>'
            f'<circle cx="{bx - 9}" cy="{by - 0.5}" r="4.6" fill="{SKIN}"/>'
            f'<path d="M{bx - 11.5} {by - 1} q1 .8 2 0" stroke="#6B3F3A" stroke-width=".7" fill="none"/>')
    # the near arm: from the shoulder down round the baby, the hand under its head
    arm = (f'<path d="M49 37 C50 46 48 54 44 {by + 4}" stroke="{coat_l}" stroke-width="5.5" '
           f'stroke-linecap="round" fill="none"/>'
           f'<ellipse cx="{bx - 8}" cy="{by + 4.5}" rx="3.4" ry="2.4" fill="{SKIN}"/>')
    # 丿: the head, bowed down to the left, looking at the baby
    hx, hy = 32, 41
    head = (f'<path d="M36 38 L{hx + 2} {hy - 1}" stroke="{SKIN_D}" stroke-width="5" stroke-linecap="round"/>'
            f'<circle cx="{hx}" cy="{hy}" r="6.8" fill="{SKIN}"/>'
            f'<path d="M{hx - 3} {hy - 6.2} Q{hx + 6} {hy - 9} {hx + 7} {hy - 1} Q{hx + 6} {hy + 4} {hx + 3} {hy + 5} '
            f'Q{hx + 3} {hy - 2} {hx - 3} {hy - 6.2} Z" fill="{hair}"/>'
            f'<circle cx="{hx + 7}" cy="{hy - 6}" r="3.2" fill="{hair}"/>'
            f'<path d="M{hx - 4.5} {hy + 2} q1.4 1 2.8 0" stroke="#6B3F3A" stroke-width=".8" fill="none"/>')
    return svg("#F1E6D8", "\n".join([floor, f'  {shadow}{body}', f'  {baby}{arm}{head}']), wide=True)


def pot_lid():
    """亠 (tóu; not a 說文 radical but a dictionary heading, from 字彙 on): a pot lid, the
    shape Japanese names it after (なべぶた). On BOX, the lid is a flat 一 laid across the
    top and its knob, set a little off-centre and slanting, is the 丶. The pot under it is
    pale and low-contrast so the lid and knob, the 亠 itself, carry the picture; a wisp
    of steam escapes at the rim."""
    x0, y0, x1, y1 = BOX
    pot, pot_d, pot_l = "#D8DEE0", "#B4BEC3", "#EEF2F3"
    lid, lid_d = "#4C565F", "#323A41"
    stove = (f'  <rect x="{-WIDE:g}" y="{y1}" width="{100 + 2 * WIDE:g}" height="{100 - y1}" fill="#D9CDBB"/>'
             f'<rect x="{x0 + 2}" y="{y1 - 1}" width="{x1 - x0 - 4}" height="2.5" rx="1" fill="#BFB29E"/>')
    # the pot: a squat body under the lid, a handle each side
    top = y0 + 16
    body = (f'<path d="M{x0 + 5} {top} H{x1 - 5} V{y1 - 8} Q{x1 - 5} {y1 - 1} {x1 - 12} {y1 - 1} '
            f'H{x0 + 12} Q{x0 + 5} {y1 - 1} {x0 + 5} {y1 - 8} Z" fill="{pot}" stroke="{pot_d}" stroke-width=".8"/>'
            f'<path d="M{x0 + 9} {top + 6} V{y1 - 9}" stroke="{pot_l}" stroke-width="2.4" stroke-linecap="round"/>'
            f'<rect x="{x0 + 5}" y="{top}" width="{x1 - x0 - 10}" height="3.5" fill="{pot_d}"/>'
            f'<rect x="{x0 - 3}" y="{top + 7}" width="9" height="4.5" rx="2.2" fill="{pot_d}"/>'
            f'<rect x="{x1 - 6}" y="{top + 7}" width="9" height="4.5" rx="2.2" fill="{pot_d}"/>')
    # 一: the lid, flat and wider than the pot; 丶: its knob, slanting like the dot
    ly = top - 6
    lid_g = (f'<rect x="{x0 - 1}" y="{ly}" width="{x1 - x0 + 2}" height="6" rx="3" fill="{lid}"/>'
             f'<path d="M{x0 + 3} {ly + 1.6} H{x1 - 6}" stroke="#6E7882" stroke-width="1.1" stroke-linecap="round"/>'
             f'<ellipse cx="50" cy="{ly - 4.5}" rx="3.4" ry="5.6" fill="#8A5A32" transform="rotate(-35 50 {ly - 4.5})"/>'
             f'<path d="M47 {ly + 0.2} H53" stroke="{lid_d}" stroke-width="2"/>')
    steam = (f'<path d="M{x1 - 2} {ly + 2} q4 -4 0 -8 q-4 -4 1 -9" stroke="#B4BEC3" stroke-width="1.6" '
             f'fill="none" stroke-linecap="round" opacity=".8"/>')
    return svg("#F1E6D8", "\n".join([stove, f'  {body}', f'  {steam}{lid_g}']), wide=True)


def pavilion_cap():
    """襾 (yà; 說文 覆也。从冂，上下覆之: to cover): a pavilion seen from the front, its
    flat roof the cover. The roof slab, overhanging BOX, is the top 一; under it the frame
    (two outer columns and the lintel) is the 冂, standing on a stone floor; two lanterns
    hang on cords from the roof, down past the lintel into the frame, as 襾's two inner
    strokes do.
    Written 覀 as a top part (要, 票)."""
    x0, y0, x1, y1 = BOX
    roof, roof_d = "#3F4A54", "#2B333A"
    wood, wood_d = "#8A4B2E", "#6A3720"
    stone, stone_d = "#B9B2A6", "#9A9387"
    grass = f'  <rect x="{-WIDE:g}" y="{y1}" width="{100 + 2 * WIDE:g}" height="{100 - y1}" fill="#A9BE8A"/>'
    shadow = f'<ellipse cx="50" cy="{y1 + 2}" rx="32" ry="2.6" fill="#24211F" opacity=".16"/>'
    # 冂: lintel and the outer columns, on a stone floor
    top = y0 + 12
    frame = (f'<rect x="{x0 + 3}" y="{top}" width="{WALL - 1}" height="{y1 - 5 - top}" fill="{wood}"/>'
             f'<rect x="{x1 - 3 - WALL + 1}" y="{top}" width="{WALL - 1}" height="{y1 - 5 - top}" fill="{wood}"/>'
             f'<rect x="{x0 + 1}" y="{top}" width="{x1 - x0 - 2}" height="5" fill="{wood_d}"/>'
             f'<rect x="{x0 - 1}" y="{y1 - 6}" width="{x1 - x0 + 2}" height="6" rx="1" fill="{stone}"/>'
             f'<path d="M{x0 - 1} {y1 - 3} H{x1 + 1}" stroke="{stone_d}" stroke-width="1"/>')
    # brackets on the outer columns hold the roof up
    brackets = (f'<rect x="{x0 + 2}" y="{y0 + 6}" width="{WALL + 1}" height="{top - y0 - 6}" fill="{wood_d}"/>'
                f'<rect x="{x1 - 3 - WALL}" y="{y0 + 6}" width="{WALL + 1}" height="{top - y0 - 6}" fill="{wood_d}"/>')
    # the two inner strokes: lanterns on cords from the roof, hanging inside the frame
    lanterns = ""
    for lx in (41, 59):
        ly = y0 + 30
        lanterns += (f'<path d="M{lx} {y0 + 6} V{ly - 6}" stroke="{roof_d}" stroke-width="1.6"/>'
                     f'<ellipse cx="{lx}" cy="{ly}" rx="5" ry="6.5" fill="#D6402F"/>'
                     f'<path d="M{lx} {ly - 6.5} V{ly + 6.5}" stroke="#B02E20" stroke-width=".8"/>'
                     f'<rect x="{lx - 2.4}" y="{ly - 7.5}" width="4.8" height="2" fill="#E4B04A"/>'
                     f'<rect x="{lx - 2.4}" y="{ly + 5.5}" width="4.8" height="2" fill="#E4B04A"/>'
                     f'<path d="M{lx} {ly + 7.5} V{ly + 12}" stroke="#E4B04A" stroke-width="1.2"/>')
    # 一: the roof, a flat slab overhanging the frame on both sides
    # (exaggerated: deep and wide, its shadow falling over the top of the frame)
    roof_g = (f'<rect x="{x0 + 1}" y="{y0 + 6}" width="{x1 - x0 - 2}" height="4" fill="#24211F" opacity=".18"/>'
              f'<path d="M{x0 - 14} {y0 + 6} H{x1 + 14} L{x1 + 5} {y0 - 5} H{x0 - 5} Z" fill="{roof}"/>'
              f'<path d="M{x0 - 14} {y0 + 6} H{x1 + 14}" stroke="{roof_d}" stroke-width="2.2"/>'
              f'<path d="M{x0 - 4} {y0 - 3.5} H{x1 + 4}" stroke="#56626C" stroke-width="1.2"/>')
    return svg("#E3ECEF", "\n".join([grass, f'  {shadow}{frame}{brackets}', f'  {lanterns}{roof_g}']), wide=True)


def guarding_arm():
    """厶 (sī; 說文 姦衺也。韓非曰：蒼頡作字，自營爲厶: Han Feizi says that when Cang Jie
    made the script, curling round oneself was 厶): someone at a desk, seen from above,
    one arm curled round a coin to keep it for themselves. The arm is 厶's bent stroke,
    down and to the left from the shoulder, then right along the bottom; the coin
    inside the bend is the dot. The root of 私, private."""
    desk, desk_d = "#E6D3B3", "#D2BC97"
    top, top_d = "#5B7DB1", "#46659A"
    hair = "#2E2622"
    grain = "".join(f'<path d="M-20 {y} Q30 {y - 2} 120 {y + 1}" stroke="{desk_d}" stroke-width=".8" fill="none"/>'
                    for y in (14, 41, 63, 88))
    # shoulders and head from above, cut off by the top edge
    body = (f'<path d="M28 -2 Q28 30 40 32 H84 Q96 30 96 -2 Z" fill="{top}"/>'
            f'<ellipse cx="88" cy="14" rx="3" ry="4" fill="{SKIN}"/>'
            f'<ellipse cx="62" cy="14" rx="3" ry="4" fill="{SKIN}"/>'
            f'<ellipse cx="75" cy="12" rx="12.5" ry="13" fill="{hair}"/>'
            f'<path d="M75 1 Q73 12 76 23" stroke="#4A3F38" stroke-width="1" fill="none"/>')
    # the coin: the dot, inside the bend
    coin = (f'<ellipse cx="57" cy="{58 + 1.5}" rx="9" ry="8.4" fill="#24211F" opacity=".14"/>'
            f'<circle cx="56" cy="57" r="8.5" fill="#F5B942"/><circle cx="56" cy="57" r="6.6" fill="none" stroke="#D99A22" stroke-width="1"/>'
            f'<rect x="53.4" y="54.4" width="5.2" height="5.2" fill="#B07818"/>')
    # 厶's bent stroke: the arm, from the shoulder down-left, then right along the bottom
    arm_d = "M42 26 C34 40 26 54 25 66 Q24 76 34 76 H66"
    arm = (f'<path d="{arm_d}" transform="translate(1.5 2)" stroke="#24211F" stroke-opacity=".14" stroke-width="13" '
           f'stroke-linecap="round" stroke-linejoin="round" fill="none"/>'
           f'<path d="{arm_d}" stroke="{top}" stroke-width="13" stroke-linecap="round" stroke-linejoin="round" fill="none"/>'
           f'<path d="M30 46 Q27 56 27 64" stroke="{top_d}" stroke-width="1.2" fill="none" stroke-linecap="round"/>'
           f'<path d="M64 69.5 H70 Q76 69.5 76 74 Q76 80 70 80 H64 Z" fill="{SKIN}"/>'
           f'<path d="M70 71 Q72.5 70.5 73 73 M70 74 Q73 73.5 73.5 76.5" stroke="{SKIN_D}" stroke-width=".8" fill="none"/>')
    return svg(desk, "\n".join([f'  {grain}', f'  {coin}', f'  {body}{arm}']))


# Complaints (the 不满 theme): each situation is two beats. The complaint itself goes
# through a channel (the shop's chat, a hotline, a form); the spoken part comes after,
# venting to a friend. Generic shop look (an orange header), no real app's logo or layout.
SHOP, SHOP_D = "#FF7A1A", "#D95F08"
BUBBLE_GREY = "#C9C5BF"


def lines(x, y, widths, gap=3, colour=BUBBLE_GREY):
    """Grey bars standing in for text in a bubble: language-neutral, like a mock-up."""
    return "".join(f'<rect x="{x}" y="{y + i * gap}" width="{w}" height="1.6" rx=".8" fill="{colour}"/>'
                   for i, w in enumerate(widths))


def mug(cx, cy, s=1, broken=True):
    """A white mug (handle right); `broken` adds a crack and a chip off the rim."""
    crack = (f'<path d="M1 -5 L-1 -2 L1.5 0.5 L-0.5 3.5" fill="none" stroke="{INK}" stroke-width=".7"/>'
             f'<path d="M-4.6 -5 L-2.5 -5 L-3.6 -3.4 Z" fill="#9FC3D9"/>') if broken else ""
    return (f'<g transform="translate({cx} {cy}) scale({s})">'
            f'<path d="M6 -2.5 Q9.5 -2.5 9.5 0.5 Q9.5 3.5 6 3.5" fill="none" stroke="#B9B2A6" stroke-width="2.6"/>'
            f'<path d="M6 -2.5 Q9.5 -2.5 9.5 0.5 Q9.5 3.5 6 3.5" fill="none" stroke="#FFFFFF" stroke-width="1.4"/>'
            f'<rect x="-6" y="-5.5" width="12" height="11" rx="1.5" fill="#FFFFFF" stroke="#B9B2A6" stroke-width=".6"/>'
            f'<rect x="-6" y="-1" width="12" height="2.2" fill="{SHOP}" opacity=".8"/>{crack}</g>')


def robot(cx, cy):
    return (f'<circle cx="{cx}" cy="{cy}" r="3.4" fill="#5B8DEF"/>'
            f'<rect x="{cx - 2.2}" y="{cy - 1.4}" width="4.4" height="3" rx="1" fill="#FFFFFF"/>'
            f'<circle cx="{cx - 1}" cy="{cy + .1}" r=".5" fill="{INK}"/><circle cx="{cx + 1}" cy="{cy + .1}" r=".5" fill="{INK}"/>'
            f'<path d="M{cx} {cy - 3.4} V{cy - 4.6}" stroke="#5B8DEF" stroke-width=".7"/><circle cx="{cx}" cy="{cy - 4.9}" r=".6" fill="#5B8DEF"/>')


def headset(cx, cy, colour):
    """A person in a headset: the 'talk to a human agent' (转人工) icon."""
    return (f'<circle cx="{cx}" cy="{cy - .6}" r="1.7" fill="{colour}"/>'
            f'<path d="M{cx - 3.2} {cy + 3.6} Q{cx} {cy + .6} {cx + 3.2} {cy + 3.6} Z" fill="{colour}"/>'
            f'<path d="M{cx - 2.6} {cy - .4} Q{cx - 2.6} {cy - 3.4} {cx} {cy - 3.4} Q{cx + 2.6} {cy - 3.4} {cx + 2.6} {cy - .4}" '
            f'fill="none" stroke="{colour}" stroke-width=".7"/>'
            f'<rect x="{cx - 3.1}" y="{cy - 1.2}" width="1.2" height="2" rx=".5" fill="{colour}"/>'
            f'<rect x="{cx + 1.9}" y="{cy - 1.2}" width="1.2" height="2" rx=".5" fill="{colour}"/>')


def shop_chat():
    """The shop's in-app chat, top to bottom as it happens: the order pinned at the top,
    your photo of the broken mug, the bot's numbered menu, then the 转人工 button."""
    phone = ('  <rect x="23" y="4" width="54" height="92" rx="8" fill="#2B2B2B"/>\n'
             '  <rect x="26" y="9" width="48" height="83" rx="3" fill="#F2F1EE"/>\n'
             f'  <path d="M26 12 Q26 9 29 9 H71 Q74 9 74 12 V18 H26 Z" fill="{SHOP}"/>\n'
             '  <path d="M30.5 11.5 L28.5 13.5 L30.5 15.5" fill="none" stroke="#FFFFFF" stroke-width=".9" stroke-linecap="round"/>\n'
             # the shop's own icon: a storefront with an awning
             '  <path d="M45.5 12 H54.5 L55.5 14 H44.5 Z" fill="#FFFFFF"/><rect x="45.5" y="14" width="9" height="2.5" fill="#FFFFFF" opacity=".75"/>\n'
             '  <rect x="44" y="5.8" width="12" height="1.6" rx=".8" fill="#111"/>')
    order = ('  <rect x="28" y="20.5" width="44" height="12" rx="2" fill="#FFFFFF"/>\n'
             '  <rect x="29.5" y="22" width="9" height="9" rx="1" fill="#EFE9DF"/>\n'
             f'  {mug(33.5, 26.7, .55, broken=False)}\n'
             f'  {lines(41, 23.5, [22, 15])}\n'
             f'  <rect x="41" y="28.5" width="7" height="1.8" rx=".9" fill="{SHOP}"/>')
    photo = (f'  <rect x="50" y="36" width="20" height="17" rx="2.5" fill="{SHOP}"/>\n'
             '  <rect x="51.5" y="37.5" width="17" height="14" rx="1.5" fill="#E9E4DA"/>\n'
             f'  {mug(60, 45, .85)}\n'
             '  <path d="M56 49.5 l1.5 -.8 M62 49.8 l1.2 .6 M64 49 l.8 -.9" stroke="#FFFFFF" stroke-width=".9" stroke-linecap="round"/>')
    menu_rows = "\n".join(f'  {text(str(i), "hei", 39.5, 61.2 + (i - 1) * 4.6, 2.8, "#5B8DEF")}\n'
                          f'  {lines(42, 60.4 + (i - 1) * 4.6, [w])}' for i, w in [(1, 16), (2, 19), (3, 13)])
    bot = (f'  {robot(30.8, 59)}\n'
           '  <rect x="36" y="55.5" width="27" height="17" rx="2.5" fill="#FFFFFF"/>\n'
           f'  {lines(38, 57, [20])}\n{menu_rows}')
    human = (f'  <rect x="42" y="77" width="31" height="9" rx="4.5" fill="#FFFFFF" stroke="{SHOP}" stroke-width="1.2"/>\n'
             f'  {headset(47, 81.6, SHOP)}\n'
             f'  {lines(51.5, 80.7, [12], colour="#F2B48A")}\n'
             f'  <path d="M66.5 79.5 L68.5 81.5 L66.5 83.5" fill="none" stroke="{SHOP}" stroke-width="1" stroke-linecap="round"/>\n'
             # a fingertip tapping it, with a ripple
             f'  <circle cx="60" cy="84" r="4.5" fill="none" stroke="{SHOP}" stroke-width=".6" opacity=".6"/>\n'
             f'  <path d="M58 98 L58.5 87 Q60 83.5 61.5 87 L62.5 98 Z" fill="{SKIN}" stroke="{SKIN_D}" stroke-width=".6"/>')
    return svg("#FCE3CF", "\n".join([phone, order, photo, bot, human]))


def face(cx, cy, hair, mood):
    """A round head, hair behind; mood 'cross' (brows down, mouth open) or 'sorry'
    (brows up in the middle, small frown)."""
    if mood == "cross":
        brows = f"M{cx - 5.2} {cy - 2.8} L{cx - 1.6} {cy - 1.2} M{cx + 5.2} {cy - 2.8} L{cx + 1.6} {cy - 1.2}"
        mouth = f'<ellipse cx="{cx}" cy="{cy + 4.6}" rx="2.4" ry="1.6" fill="#7A2E2E"/>'
    elif mood == "happy":
        brows = f"M{cx - 5} {cy - 2.2} Q{cx - 3.3} {cy - 3.6} {cx - 1.6} {cy - 2.2} M{cx + 5} {cy - 2.2} Q{cx + 3.3} {cy - 3.6} {cx + 1.6} {cy - 2.2}"
        mouth = f'<path d="M{cx - 3} {cy + 3.6} Q{cx} {cy + 7} {cx + 3} {cy + 3.6} Z" fill="#7A2E2E"/>'
    elif mood == "flat":
        brows = f"M{cx - 5} {cy - 2.2} H{cx - 1.8} M{cx + 5} {cy - 2.2} H{cx + 1.8}"
        mouth = f'<path d="M{cx - 2.2} {cy + 4.6} H{cx + 2.2}" stroke="{INK}" stroke-width=".9" stroke-linecap="round"/>'
    else:
        brows = f"M{cx - 5} {cy - 1.4} L{cx - 1.6} {cy - 2.9} M{cx + 5} {cy - 1.4} L{cx + 1.6} {cy - 2.9}"
        mouth = f'<path d="M{cx - 2.2} {cy + 5.2} Q{cx} {cy + 3.8} {cx + 2.2} {cy + 5.2}" fill="none" stroke="{INK}" stroke-width=".9" stroke-linecap="round"/>'
    return (f'<circle cx="{cx}" cy="{cy - 1.6}" r="9.6" fill="{hair}"/>'
            f'<circle cx="{cx}" cy="{cy + .8}" r="8.4" fill="{SKIN}"/>'
            f'<path d="M{cx - 8.6} {cy - 1} Q{cx - 6} {cy - 7.5} {cx + 3} {cy - 6.6} Q{cx + 7} {cy - 5} {cx + 8.6} {cy - 1} '
            f'Q{cx + 9} {cy - 10.6} {cx} {cy - 10.8} Q{cx - 9} {cy - 10.6} {cx - 8.6} {cy - 1} Z" fill="{hair}"/>'
            f'<circle cx="{cx - 3.2}" cy="{cy + .6}" r="1.1" fill="{INK}"/><circle cx="{cx + 3.2}" cy="{cy + .6}" r="1.1" fill="{INK}"/>'
            f'<path d="{brows}" stroke="{INK}" stroke-width="1.1" stroke-linecap="round"/>{mouth}')


def bubble_tea(cx, b):
    return (f'<path d="M{cx - 4.2} {b - 13} H{cx + 4.2} L{cx + 3.2} {b} H{cx - 3.2} Z" fill="#D9B98F" opacity=".95"/>'
            f'<g fill="#3B2A20"><circle cx="{cx - 1.8}" cy="{b - 1.6}" r="1"/><circle cx="{cx + .4}" cy="{b - 1.4}" r="1"/>'
            f'<circle cx="{cx + 2}" cy="{b - 2.4}" r=".9"/><circle cx="{cx - .8}" cy="{b - 3.2}" r=".9"/></g>'
            f'<path d="M{cx - 4.6} {b - 13} Q{cx} {b - 17.5} {cx + 4.6} {b - 13} Z" fill="#FFFFFF" opacity=".85"/>'
            f'<path d="M{cx + 1} {b - 15} L{cx + 2.6} {b - 21}" stroke="#E8577A" stroke-width="1.4" stroke-linecap="round"/>')


def shop_vent():
    """Afterwards, at a milk-tea table: one friend holds up the chat on her phone and
    rants (a spiky bubble of grawlix), the other listens, sympathetic."""
    speech = ('  <path d="M10 8 L16 4 L21 8 L28 3 L33 8 L40 4 L44 9 L50 7 L49 13 L54 17 L48 19 L49 25 L42 23 '
              'L38 28 L35 24 L31 31 L29 25 L22 28 L21 23 L13 25 L15 19 L7 18 L12 14 L6 10 Z" '
              'fill="#FFFFFF" stroke="#D84A3A" stroke-width="1.2" stroke-linejoin="round"/>\n'
              f'  {text("#@!", "hei", 27, 15, 10, "#D84A3A")}')
    a = ('  <path d="M14 82 Q14 52 28 52 Q42 52 42 82 Z" fill="#3E8E86"/>\n'
         f'  <g>{face(28, 41, "#2A2320", "cross")}</g>\n'
         '  <path d="M37 59 Q43 57 46 51" fill="none" stroke="#3E8E86" stroke-width="5" stroke-linecap="round"/>\n'
         # her phone, screen out: the shop chat in miniature
         '  <g transform="rotate(12 48 44)"><rect x="43" y="34" width="10" height="17" rx="1.8" fill="#2B2B2B"/>'
         '<rect x="44" y="35.5" width="8" height="14" rx=".8" fill="#F2F1EE"/>'
         f'<rect x="44" y="35.5" width="8" height="2.4" fill="{SHOP}"/>'
         f'<rect x="47.5" y="39.5" width="4" height="3" rx=".6" fill="{SHOP}"/><rect x="45" y="43.5" width="5" height="3" rx=".6" fill="#FFFFFF"/></g>\n'
         f'  <circle cx="46.5" cy="50" r="2.6" fill="{SKIN}"/>')
    b = ('  <path d="M58 82 Q58 52 72 52 Q86 52 86 82 Z" fill="#E0A63A"/>\n'
         f'  <g>{face(72, 41, "#5A3A28", "sorry")}</g>\n'
         '  <path d="M80.5 41 l1.3 3.4 a1.4 1.4 0 1 1 -2.6 0 Z" fill="#8FC4E8"/>')
    table = ('  <rect x="6" y="70" width="88" height="5" rx="2" fill="#B07A4B"/>\n'
             '  <rect x="10" y="75" width="80" height="17" fill="#946238"/>\n'
             f'  {bubble_tea(46, 70)}\n  {bubble_tea(58, 70)}')
    return svg("#F3E7D3", "\n".join([a, b, table, speech]))


# The film in 第六课's 听力二, told in the dialogue: a man and a woman are happy together;
# one day she leaves without saying why; he keeps looking for her. Around it, the couple
# who saw it: he thought it was 还可以, she liked it; he'd rather forget; she'd be unhappy.
HIM, HIM_HAIR = "#4A6FA5", "#2A2320"
HER, HER_HAIR = "#D9534F", "#5A3A28"


def person(cx, mood, she=False, s=1, alpha=1):
    """A head-and-shoulders figure centred on cx, shoulders at y 82 (before scaling about
    (cx, 82)). `she` gives long hair and the red top; `alpha` fades the whole figure."""
    hair, top = (HER_HAIR, HER) if she else (HIM_HAIR, HIM)
    long_hair = (f'<path d="M{cx - 9.4} 39 Q{cx - 11.5} 54 {cx - 7} 57 H{cx + 7} Q{cx + 11.5} 54 {cx + 9.4} 39 Z" '
                 f'fill="{hair}"/>') if she else ""
    return (f'<g transform="translate({cx} 82) scale({s}) translate({-cx} -82)" opacity="{alpha}">'
            f'{long_hair}<path d="M{cx - 14} 82 Q{cx - 14} 52 {cx} 52 Q{cx + 14} 52 {cx + 14} 82 Z" fill="{top}"/>'
            f'{face(cx, 41, hair, mood)}</g>')


def heart(cx, cy, s=1, fill="#E8577A"):
    return (f'<path transform="translate({cx} {cy}) scale({s})" '
            f'd="M0 3.2 C-6.5 -1.5 -3.6 -7.4 0 -4 C3.6 -7.4 6.5 -1.5 0 3.2 Z" fill="{fill}"/>')


def suitcase(x, y):
    return (f'<rect x="{x}" y="{y}" width="11" height="13" rx="1.6" fill="#8C6A2E"/>'
            f'<path d="M{x + 3.5} {y} V{y - 2.6} H{x + 7.5} V{y}" fill="none" stroke="#5C4520" stroke-width="1.2"/>'
            f'<path d="M{x} {y + 5} H{x + 11}" stroke="#5C4520" stroke-width=".8"/>')


def film_strip(y):
    """A strip of film across the top of a clip: the marquee for 'at the cinema'."""
    holes = "".join(f'<rect x="{x}" y="{y + 1.2}" width="3" height="2" rx=".5" fill="#F3E7D3"/>'
                    f'<rect x="{x}" y="{y + 10.8}" width="3" height="2" rx=".5" fill="#F3E7D3"/>' for x in range(6, 94, 7))
    frames = "".join(f'<rect x="{x}" y="{y + 4.2}" width="15" height="5.6" rx=".6" fill="#6B6B72"/>' for x in range(7, 90, 17))
    return f'<rect x="2" y="{y}" width="96" height="14" fill="{INK}"/>{holes}{frames}'


def film_together():
    """在一起很开心: the two of them side by side, hands joined, a heart above."""
    return svg("#FBE0E0", "\n".join([
        f'  {heart(50, 18, 1.6)}',
        f'  {person(31, "happy")}', f'  {person(69, "happy", she=True)}',
        f'  <path d="M42 70 Q50 64 58 70" fill="none" stroke="{SKIN_D}" stroke-width="5" stroke-linecap="round"/>',
        f'  <circle cx="50" cy="66.5" r="3.4" fill="{SKIN}"/>']))


def film_leave():
    """离开: she steps out through the doorway, half gone past its frame, suitcase first;
    he is left asking why."""
    door = ('  <clipPath id="doorway"><rect x="64" y="14" width="24" height="70"/></clipPath>'
            '<rect x="64" y="14" width="24" height="70" rx="1.5" fill="#2C3E6B"/>')
    leaf = '  <path d="M88 14 L97 8 V92 L88 84 Z" fill="#B07A4B"/><circle cx="94" cy="50" r="1.2" fill="#F7DFA6"/>'
    return svg("#E3ECFD", "\n".join([
        door,
        f'  <g clip-path="url(#doorway)">{person(84, "flat", she=True, s=.72)}{suitcase(84, 70)}</g>', leaf,
        f'  {person(28, "sorry")}',
        '  <path d="M52 60 h7 M50 66 h9 M52 72 h7" stroke="#9FB2D6" stroke-width="1.6" stroke-linecap="round"/>',
        '  <circle cx="44" cy="18" r="9" fill="#FFFFFF"/><path d="M37 24 L33 29 L40 26 Z" fill="#FFFFFF"/>',
        f'  {text("?", "hei", 44, 18, 12, "#C41E3A")}']))


def film_look_for():
    """找: he holds up her photo, asking everyone; his footprints go round and round."""
    photo = ('  <g transform="rotate(-6 70 36)"><rect x="57" y="22" width="26" height="30" rx="1.5" fill="#FFFFFF" stroke="#B9B2A6" stroke-width=".6"/>'
             f'<rect x="59.5" y="24.5" width="21" height="21" fill="#E9E4DA"/>'
             f'<g transform="translate(70 36) scale(.62) translate(-70 -41)">'
             f'<path d="M60.6 39 Q58.5 54 63 57 H77 Q81.5 54 79.4 39 Z" fill="{HER_HAIR}"/>{face(70, 41, HER_HAIR, "happy")}</g></g>')
    arm = f'  <path d="M46 64 Q58 60 62 50" fill="none" stroke="{HIM}" stroke-width="5" stroke-linecap="round"/><circle cx="62" cy="49" r="2.8" fill="{SKIN}"/>'
    steps = "".join(foot(x, y, .45, .35, r) for x, y, r in [(10, 92, -70), (18, 88, -40), (82, 90, 60), (90, 84, 30)])
    return svg("#E8E4F2", "\n".join([f'  {steps}', f'  {person(34, "sorry")}', arm, photo,
                                     f'  {text("?", "hei", 88, 14, 11, "#C41E3A")}']))


def film_forget():
    """忘: her face fading in his thought bubble, half rubbed out."""
    bubble = ('  <circle cx="44" cy="30" r="2" fill="#FFFFFF"/><circle cx="50" cy="24" r="3" fill="#FFFFFF"/>'
              '<ellipse cx="70" cy="24" rx="22" ry="18" fill="#FFFFFF"/>')
    ghost = (f'  <g transform="translate(70 24) scale(.62) translate(-70 -45)" opacity=".38">'
             f'<path d="M60.6 39 Q58.5 54 63 57 H77 Q81.5 54 79.4 39 Z" fill="{HER_HAIR}"/>{face(70, 41, HER_HAIR, "happy")}</g>'
             '  <path d="M74 12 L86 22" stroke="#FFFFFF" stroke-width="5" stroke-linecap="round" opacity=".9"/>')
    return svg("#EEF2E6", "\n".join([bubble, ghost, f'  {person(30, "flat")}']))


def film_unhappy():
    """不高兴: arms folded, brows down, a small cloud over her."""
    arms = ('  <rect x="36" y="60" width="28" height="7.5" rx="3.75" fill="#B8403C"/>'
            f'<rect x="36" y="66" width="28" height="7.5" rx="3.75" fill="{HER}"/>'
            f'<circle cx="62" cy="63.6" r="3" fill="{SKIN}"/><circle cx="38" cy="69.8" r="3" fill="{SKIN}"/>')
    cloud = ('  <g fill="#9AA3AE"><circle cx="66" cy="16" r="6"/><circle cx="74" cy="13" r="7.5"/><circle cx="82" cy="17" r="5.5"/>'
             '<rect x="62" y="15" width="24" height="7" rx="3.5"/></g>'
             '<path d="M70 25 l-2 4 h3 l-2 4 M78 25 l-2 4 h3 l-2 4" fill="none" stroke="#E0A63A" stroke-width="1.1" stroke-linejoin="round"/>')
    return svg("#F7E6C4", "\n".join([cloud, f'  {person(50, "cross", she=True)}', arms]))


def film_reaction():
    """还可以 / 挺喜欢: after the film, he shrugs, so-so; she loved it."""
    wobble = ('  <path d="M8 58 q2 -3 4 0 q2 3 4 0" fill="none" stroke="#6B6B72" stroke-width="1" stroke-linecap="round"/>'
              f'<circle cx="12" cy="66" r="3" fill="{SKIN}"/><path d="M18 70 Q12 72 12 68" fill="none" stroke="{HIM}" stroke-width="4" stroke-linecap="round"/>')
    return svg("#F3E7D3", "\n".join([
        f'  {film_strip(4)}',
        f'  {person(30, "flat")}', wobble,
        f'  {person(70, "happy", she=True)}',
        f'  {heart(86, 30, .9)}', f'  {heart(90, 42, .6)}', f'  {heart(82, 24, .5, "#F28BA8")}']))


# 第七课 在餐厅: one fish carries half the lesson's words. Picked live from the tank,
# weighed by the 斤, cut into 头 / 中间 / 尾 in 段, and eaten 清蒸, as 鱼片 and as 汤
# (一鱼三吃, one fish three ways). The fish faces left; x 30 and 66 are the cuts.
FISH, FISH_D, BELLY = "#7E9DA8", "#55717B", "#DCE6E2"
FISH_PARTS = {"head": (0, 30), "middle": (30, 66), "tail": (66, 100)}
FISH_OUTLINE = "M8 52 Q12 38 28 34 Q48 29 66 38 Q74 43 79 50 Q74 57 66 62 Q48 71 28 66 Q12 62 8 52 Z"


def fish_body():
    scales = "".join(f'<path d="M{x} {y} q3 3 0 6" fill="none" stroke="{FISH_D}" stroke-width=".7" opacity=".55"/>'
                     for x in range(36, 64, 7) for y in (41, 49))
    return (f'<path d="M77 50 L95 34 Q90 50 95 66 Z" fill="{FISH_D}"/>'
            f'<path d="M36 34 Q48 20 62 36 Z" fill="{FISH_D}"/><path d="M40 65 Q46 76 54 65 Z" fill="{FISH_D}"/>'
            f'<path d="{FISH_OUTLINE}" fill="{FISH}" stroke="{FISH_D}" stroke-width=".8"/>'
            f'<path d="M10 55 Q14 63 28 66 Q48 71 66 62 Q72 58 76 53 Q60 60 44 60 Q24 60 10 55 Z" fill="{BELLY}"/>'
            f'{scales}<path d="M27 38 Q32 50 27 63" fill="none" stroke="{FISH_D}" stroke-width="1.2"/>'
            f'<circle cx="18" cy="47" r="2.8" fill="#FFFFFF"/><circle cx="17.6" cy="47" r="1.5" fill="{INK}"/>'
            f'<path d="M8.6 53 q3 1 5 0" fill="none" stroke="{FISH_D}" stroke-width=".8"/>')


def fish_at(x, y, s, flip=False):
    """The fish scaled by s with its centre (50, 50) moved to (x, y); flip turns it to face right."""
    return f'<g transform="translate({x} {y}) scale({-s if flip else s} {s}) translate(-50 -50)">{fish_body()}</g>'


def fish_cut(focus=None, gap=0):
    """The fish in its three parts: `focus` lights one and dims the rest; `gap` pulls the
    段 apart, otherwise the cuts show as dashed lines."""
    clips = "".join(f'<clipPath id="fp-{n}"><rect x="{x0}" y="0" width="{x1 - x0}" height="100"/></clipPath>'
                    for n, (x0, x1) in FISH_PARTS.items())
    out = [DIM, f"  <defs>{clips}</defs>"]
    for i, n in enumerate(FISH_PARTS):
        dim = ' filter="url(#dim)"' if focus and n != focus else ""
        out.append(f'  <g transform="translate({(i - 1) * gap} 0)"><g clip-path="url(#fp-{n})"{dim}>{fish_body()}</g></g>')
    if not gap:
        out.append('  <path d="M30 22 V78 M66 22 V78" stroke="#C41E3A" stroke-width="1.2" stroke-dasharray="3 2"/>')
    return "\n".join(out)


BOARD = '  <rect x="4" y="26" width="92" height="50" rx="8" fill="#D9B27C"/><rect x="4" y="70" width="92" height="6" rx="3" fill="#B98F58"/>'


def fish_tank():
    water = ('  <rect x="10" y="16" width="80" height="68" rx="3" fill="#A8D8EA" stroke="#5E8FA3" stroke-width="2"/>'
             '<rect x="12" y="74" width="76" height="8" fill="#C9B18A"/><path d="M12 24 H88" stroke="#7FC0D9" stroke-width="1"/>')
    weeds = '<path d="M20 74 q-4 -8 0 -16 q4 -8 0 -14 M80 74 q4 -10 0 -18" fill="none" stroke="#5E9A3E" stroke-width="2.2"/>'
    bubbles = "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="none" stroke="#FFFFFF" stroke-width=".8"/>'
                      for x, y, r in [(30, 34, 1.6), (33, 28, 1.2), (31, 23, .9), (70, 60, 1.4), (72, 54, 1)])
    return svg("#EAF2F4", "\n".join([water, f"  {weeds}", f"  {fish_at(44, 42, .42)}", f"  {fish_at(60, 62, .36, flip=True)}",
                                     f"  {bubbles}", '  <rect x="6" y="84" width="88" height="6" rx="2" fill="#6B6B72"/>']))


def fish_scale():
    """On the scale: 2 斤, a kilo. Fish are priced by the 斤."""
    scale = ('  <path d="M18 70 L82 70 L88 88 H12 Z" fill="#E6E2DA" stroke="#9C968C" stroke-width="1"/>'
             '<rect x="14" y="62" width="72" height="8" rx="2" fill="#B9B2A6"/>'
             '<rect x="34" y="74" width="32" height="11" rx="1.5" fill="#2B3A2E"/>')
    return svg("#F3E7D3", "\n".join([scale, f"  {fish_at(50, 48, .78)}", text("2斤", "hei", 50, 79.5, 7.5, "#8EF0A0")]))


def fish_part(name):
    return svg("#E6F0EE", BOARD + "\n" + fish_cut(focus=name))


def plate(cx, cy, rx, ry):
    return (f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="#FFFFFF" stroke="#C9C5BF" stroke-width="1"/>'
            f'<ellipse cx="{cx}" cy="{cy}" rx="{rx - 5}" ry="{ry - 4}" fill="none" stroke="#5E8FC4" stroke-width="1"/>')


def steam(xs, y, colour="#B9B2A6"):
    return "".join(f'<path d="M{x} {y} q-3 -4 0 -8 q3 -4 0 -8" fill="none" stroke="{colour}" stroke-width="1.4" '
                   f'stroke-linecap="round" opacity=".8"/>' for x in xs)


def steamed_fish_body():
    shreds = "".join(f'<path d="M{x} {y} l7 -2" stroke="{c}" stroke-width="1.3" stroke-linecap="round"/>'
                     for x, y, c in [(30, 44, "#5E9A3E"), (40, 42, "#E0C040"), (48, 45, "#5E9A3E"), (56, 43, "#5E9A3E"),
                                     (44, 48, "#E0C040"), (62, 46, "#5E9A3E"), (34, 49, "#5E9A3E")])
    return "\n".join([f"  {plate(50, 60, 44, 22)}", '  <ellipse cx="50" cy="62" rx="34" ry="12" fill="#7A4A2A" opacity=".55"/>',
                      f"  {fish_at(50, 56, .7)}", f"  {shreds}", f"  {steam([36, 50, 64], 32)}"])


def sliced_fish_body():
    slices = "".join(f'<g transform="rotate({r} {x} {y})"><ellipse cx="{x}" cy="{y}" rx="9" ry="4.2" fill="#F4ECE4" '
                     f'stroke="#E2B8A8" stroke-width="1"/></g>'
                     for x, y, r in [(26, 58, -20), (36, 54, -12), (46, 52, -4), (56, 52, 4), (66, 54, 12)])
    cleaver = ('<path d="M60 22 H90 V38 Q76 42 60 38 Z" fill="#C9CED3" stroke="#8C949C" stroke-width="1"/>'
               '<rect x="86" y="25" width="10" height="5" rx="2" fill="#6B4423" transform="rotate(0)"/>'
               '<circle cx="66" cy="27" r="1.6" fill="#8C949C"/>')
    return "\n".join([BOARD, f"  {slices}", f"  {cleaver}"])


def chunk(x0, x1, cx, cy, s, rot, cid):
    """A 段 of the fish between x0 and x1, lying flat: grey skin, and a pale cut face at
    each cut end. The cut face is what says "a piece of fish", not a pink slab."""
    faces = "".join(f'<rect x="{x - 1.4}" y="30" width="2.8" height="40" fill="#F3E9DF"/>' for x in (x0, x1) if 0 < x < 100)
    return (f'<defs><clipPath id="{cid}"><rect x="{x0}" y="0" width="{x1 - x0}" height="100"/></clipPath>'
            f'<clipPath id="{cid}-b"><path d="{FISH_OUTLINE}"/></clipPath></defs>'
            f'<g transform="translate({cx} {cy}) rotate({rot}) scale({s}) translate({-(x0 + x1) / 2} -50)">'
            f'<g clip-path="url(#{cid})">{fish_body()}<g clip-path="url(#{cid}-b)">{faces}</g></g></g>')


# A wooden tabletop under a dish: the tile's colour plus wavy grain, kept inside the
# tile's rounded corners.
WOOD, WOOD_GRAIN = "#B98A5E", "#9A6B42"
GRAIN = ('  <defs><clipPath id="tile"><rect width="100" height="100" rx="12"/></clipPath></defs>'
         f'<g clip-path="url(#tile)" fill="none" stroke="{WOOD_GRAIN}" stroke-width=".9" opacity=".6">'
         + "".join(f'<path d="M-2 {y} q14 {d} 28 0 t28 0 t28 0 t28 0"/>' for y, d in
                   [(8, 2), (19, -1.5), (31, 2.5), (44, -2), (57, 1.5), (68, -2.5), (81, 2), (93, -1.5)]) + '</g>')


def fish_soup_body():
    """Seen from above, the usual view of a soup: the head and two 段 lying in milky broth,
    tofu cubes, scallion rings, a china spoon on the rim."""
    bowl = ('<circle cx="50" cy="52" r="41" fill="#FFFFFF" stroke="#C9C5BF" stroke-width="1"/>'
            '<circle cx="50" cy="52" r="37" fill="none" stroke="#5E8FC4" stroke-width="1"/>'
            '<circle cx="50" cy="52" r="33" fill="#EDD49A"/>')
    pieces = (chunk(0, 30, 36, 44, .9, -12, "soup-a") + chunk(30, 48, 66, 44, .8, 24, "soup-b")
              + chunk(48, 66, 54, 68, .8, -10, "soup-c"))
    broth = '<circle cx="50" cy="52" r="33" fill="#F2DCA8" opacity=".4"/>'  # the pieces sit half under the surface
    tofu = "".join(f'<rect x="{x}" y="{y}" width="7" height="7" rx="1" fill="#FBF6E8" stroke="#D8CFB8" stroke-width=".6"/>'
                   for x, y in [(26, 60), (36, 70), (70, 60)])
    rings = "".join(f'<circle cx="{x}" cy="{y}" r="1.7" fill="none" stroke="#5E9A3E" stroke-width="1.1"/>'
                    for x, y in [(30, 32), (48, 30), (74, 38), (46, 56), (62, 76), (24, 50)])
    spoon = ('<g transform="rotate(-35 84 80)"><ellipse cx="78" cy="80" rx="7" ry="5" fill="#FFFFFF" stroke="#C9C5BF" stroke-width="1"/>'
             '<path d="M84 79 L97 77 Q98 80 97 82 L84 81 Z" fill="#FFFFFF" stroke="#C9C5BF" stroke-width="1"/></g>')
    return "\n".join([f"  {bowl}", f"  {pieces}", f"  {broth}", f"  {tofu}{rings}", f"  {spoon}", f"  {steam([40, 54, 68], 20, '#F4EEE4')}"])


def one_fish_three_ways():
    """The three 段 above, each one's dish below: head → soup, middle → slices, tail → steamed."""
    top = f'  <g transform="translate(5 -14) scale(.9)">{fish_cut(gap=5)}</g>'
    dishes = [(2, fish_soup_body()), (35, sliced_fish_body()), (68, steamed_fish_body())]
    below = "\n".join(f'  <g transform="translate({x} 62) scale(.3)">{d}</g>' for x, d in dishes)
    arrows = "".join(f'<path d="M{x} 50 V60 m-2.5 -3 l2.5 3 2.5 -3" fill="none" stroke="{GRID}" stroke-width="1.4" '
                     f'stroke-linecap="round" stroke-linejoin="round"/>' for x in (17, 50, 83))
    return svg("#F3E7D3", "\n".join([top, f"  {arrows}", below]))


# 第七课's room: the smoking and non-smoking halves behind a glass screen, the menu
# with its 招牌菜, the waiter's 推荐, and a booking (预定) for 7 pm, four people.
def cigarette(x, y, smoke=True):
    wisp = (f'<path d="M{x + 7} {y - 1} q-3 -4 0 -8 q3 -4 0 -8 q-3 -4 0 -7" fill="none" stroke="#9AA3AE" '
            f'stroke-width="1.2" stroke-linecap="round" opacity=".8"/>') if smoke else ""
    return (f'<rect x="{x}" y="{y - 1}" width="7" height="2" fill="#FFFFFF" stroke="#B9B2A6" stroke-width=".3"/>'
            f'<rect x="{x}" y="{y - 1}" width="2.2" height="2" fill="#D9A55B"/><rect x="{x + 6.4}" y="{y - 1}" width="1" height="2" fill="#E8603C"/>{wisp}')


def smoking_sign(cx, cy, allowed):
    """The pictogram: a cigarette in a green square, or crossed out in a red ring."""
    if allowed:
        return (f'<rect x="{cx - 8}" y="{cy - 8}" width="16" height="16" rx="2" fill="#FFFFFF" stroke="#3E8E4E" stroke-width="1.6"/>'
                f'{cigarette(cx - 5, cy + 2, smoke=False)}<path d="M{cx + 3} {cy} q-2 -2 0 -4 q2 -2 0 -4" fill="none" stroke="#3E8E4E" stroke-width="1"/>')
    return (f'<circle cx="{cx}" cy="{cy}" r="8" fill="#FFFFFF" stroke="#C41E3A" stroke-width="1.8"/>'
            f'{cigarette(cx - 4, cy, smoke=False)}<path d="M{cx - 5.6} {cy - 5.6} L{cx + 5.6} {cy + 5.6}" stroke="#C41E3A" stroke-width="1.8"/>')


def diner_table(x0, x1):
    return (f'<rect x="{x0}" y="66" width="{x1 - x0}" height="4" rx="1" fill="#8C5A3A"/>'
            f'<rect x="{x0 + 3}" y="70" width="2.5" height="14" fill="#6E4329"/><rect x="{x1 - 5.5}" y="70" width="2.5" height="14" fill="#6E4329"/>')


def seat(cx):
    """A stool with a cushion, under a seated diner: it hides the torso's bottom edge."""
    return (f'<rect x="{cx - 4}" y="75" width="1.8" height="9" fill="#6E4329"/><rect x="{cx + 2.2}" y="75" width="1.8" height="9" fill="#6E4329"/>'
            f'<rect x="{cx - 9}" y="72.5" width="18" height="3.4" rx="1.6" fill="#B5473A"/>')


def smoking_room(focus):
    """The two halves of the room; `focus` ("smoking" or "non-smoking") is in colour."""
    smoke = (f'<g transform="translate(0 -8)">{person(25, "flat", s=.55)}</g>{seat(25)}'
             f'<circle cx="34" cy="55" r="2" fill="{SKIN}"/>{cigarette(35, 54)}'
             f'{diner_table(6, 44)}<ellipse cx="14" cy="65" rx="4" ry="1.4" fill="#6B6B72"/>{smoking_sign(25, 24, True)}')
    non = (f'<g transform="translate(0 -8)">{person(76, "happy", she=True, s=.55)}</g>{seat(76)}'
           f'{diner_table(56, 94)}<path d="M80 65 h10 q-1 -4 -5 -4 q-4 0 -5 4 Z" fill="#FFFFFF" stroke="#C9C5BF" stroke-width=".6"/>'
           f'<path d="M64 64 l8 -5 M65 65 l8 -5" stroke="#8C5A3A" stroke-width=".8"/>{smoking_sign(75, 24, False)}')
    out = [DIM, '  <rect x="0" y="84" width="100" height="16" fill="#C9A77C"/>']
    for name, g in (("smoking", smoke), ("non-smoking", non)):
        out.append(f"  <g{'' if name == focus else ' filter=\"url(#dim)\"'}>{g}</g>")
    out.append('  <rect x="48" y="10" width="4" height="74" fill="#BFE0EE" opacity=".7" stroke="#7FA9BC" stroke-width=".6"/>'
               '<path d="M49 20 v14 M49 40 v6" stroke="#FFFFFF" stroke-width=".8"/>')
    return svg("#F3E7D3", "\n".join(out))


def mini_dish(kind, cx, cy):
    """A menu photo in miniature: a dish seen from above."""
    rim = f'<circle cx="{cx}" cy="{cy}" r="7" fill="#FFFFFF" stroke="#C9C5BF" stroke-width=".6"/>'
    if kind == "fish":
        return rim + fish_at(cx, cy, .15)
    if kind == "soup":
        return rim + f'<circle cx="{cx}" cy="{cy}" r="5.2" fill="#EDD49A"/><circle cx="{cx - 1.5}" cy="{cy}" r="1.2" fill="#FBF6E8"/>'
    if kind == "greens":
        return rim + "".join(f'<ellipse cx="{cx + dx}" cy="{cy + dy}" rx="2.6" ry="1.4" fill="#5E9A3E" transform="rotate({r} {cx + dx} {cy + dy})"/>'
                             for dx, dy, r in [(-2, -1.5, 30), (2, -1, -20), (0, 2, 10), (-2.5, 2, -40)])
    if kind == "dumplings":
        return rim + "".join(f'<path d="M{cx + dx - 2.6} {cy + dy} q2.6 -3.4 5.2 0 Z" fill="#FBF6E8" stroke="#D8CFB8" stroke-width=".4"/>'
                             for dx, dy in [(-2, -1), (2.4, -1.4), (0, 2.6)])
    if kind == "rice":
        return rim + f'<circle cx="{cx}" cy="{cy}" r="5" fill="#FBFAF5"/>' + "".join(
            f'<ellipse cx="{cx + dx}" cy="{cy + dy}" rx=".9" ry=".5" fill="#E6E1D3"/>' for dx, dy in [(-2, -1), (1, -2), (2, 1), (-1, 2)])
    return rim + "".join(f'<ellipse cx="{cx + dx}" cy="{cy + dy}" rx="3" ry="1.3" fill="#F4ECE4" stroke="#E2B8A8" stroke-width=".4"/>'
                         for dx, dy in [(-1.5, -2.4), (1, 0), (-1, 2.4)])


def star(cx, cy, r, fill="#E0A63A"):
    pts = " ".join(f"{cx + (r if i % 2 == 0 else r * .45) * math.sin(math.pi * i / 5):.1f},"
                   f"{cy - (r if i % 2 == 0 else r * .45) * math.cos(math.pi * i / 5):.1f}" for i in range(10))
    return f'<polygon points="{pts}" fill="{fill}"/>'


MENU_ROWS = [("fish", 14, 30, "88"), ("soup", 14, 50, "36"), ("greens", 14, 70, "18"),
             ("dumplings", 54, 30, "22"), ("rice", 54, 50, "3"), ("slices", 54, 70, "48")]


def menu(focus=None):
    """An open menu, each dish a photo, a name line and a price. The steamed fish has the
    star: the 招牌菜. With `focus`, only that row is in colour."""
    book = ('  <rect x="6" y="12" width="88" height="78" rx="3" fill="#8E2A2A"/>'
            '<rect x="9" y="15" width="40" height="72" rx="1.5" fill="#FBF6E8"/><rect x="51" y="15" width="40" height="72" rx="1.5" fill="#FBF6E8"/>'
            '<path d="M50 15 V87" stroke="#6E1F1F" stroke-width="1"/>')
    out = [DIM, book]
    for kind, x, y, price in MENU_ROWS:
        row = (mini_dish(kind, x + 6, y) + f'<rect x="{x + 15}" y="{y - 3}" width="14" height="2" rx="1" fill="#9C968C"/>'
               f'<rect x="{x + 15}" y="{y + 1}" width="9" height="1.6" rx=".8" fill="#C9C5BF"/>' + text(price, "hei", x + 31, y + 2, 4.5, "#8E2A2A"))
        if kind == "fish":
            row += star(x + 1, y - 6, 3.6) + '<rect x="10" y="22" width="38" height="16" rx="2" fill="none" stroke="#E0A63A" stroke-width="1"/>'
        lit = focus is None or kind == focus
        out.append(f"  <g{'' if lit else ' filter=\"url(#dim)\"'}>{row}</g>")
    return svg("#E9CDBF", "\n".join(out))


def waiter(cx):
    """White shirt, black waistcoat, red bow tie."""
    return (f'<path d="M{cx - 14} 82 Q{cx - 14} 52 {cx} 52 Q{cx + 14} 52 {cx + 14} 82 Z" fill="#FFFFFF" stroke="#C9C5BF" stroke-width=".6"/>'
            f'<path d="M{cx - 13} 82 Q{cx - 13} 58 {cx - 6} 54 L{cx} 66 L{cx + 6} 54 Q{cx + 13} 58 {cx + 13} 82 Z" fill="{INK}"/>'
            f'<path d="M{cx - 4} 52.5 L{cx} 55 L{cx + 4} 52.5 V57.5 L{cx} 55 L{cx - 4} 57.5 Z" fill="#C41E3A"/>'
            f'{face(cx, 41, "#2A2320", "happy")}')


def recommend():
    """推荐: the waiter's open hand presents the starred dish, the steamed fish."""
    arm = (f'<path d="M36 64 Q46 62 54 58" fill="none" stroke="#FFFFFF" stroke-width="5.5" stroke-linecap="round"/>'
           f'<path d="M36 64 Q46 62 54 58" fill="none" stroke="#C9C5BF" stroke-width=".5"/>'
           f'<ellipse cx="57" cy="57" rx="3.6" ry="2.4" fill="{SKIN}" transform="rotate(-20 57 57)"/>')
    dish = f'<g transform="translate(46 22) scale(.55)">{steamed_fish_body()}</g>'
    return svg("#F3E7D3", "\n".join([f"  {dish}", f"  {star(84, 24, 6)}", f"  {waiter(26)}", f"  {arm}"]))


def reservation():
    """预定: a call booked a table: the round table seen from above, four chairs, and a
    reserved card saying 19:00."""
    phone = ('<rect x="10" y="30" width="20" height="36" rx="3" fill="#2B2B2B"/><rect x="12" y="34" width="16" height="27" rx="1" fill="#DCEFF7"/>'
             '<circle cx="20" cy="47" r="5" fill="#3E8E4E"/><path d="M17.6 45.2 q0 4.2 4.6 4.6 l1 -1.2 -1.4 -1 -.8 .6 q-1.6 -.4 -2 -2 l.6 -.8 -1 -1.4 Z" fill="#FFFFFF"/>'
             '<path d="M33 40 q3 4 0 8 M36 37 q5 7 0 14" fill="none" stroke="#3E8E4E" stroke-width="1.2" stroke-linecap="round"/>')
    chairs = "".join(f'<circle cx="{68 + 22 * dx}" cy="{50 + 22 * dy}" r="6" fill="#B07A4B"/>' for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)])
    table = ('<circle cx="68" cy="50" r="17" fill="#FFFFFF" stroke="#C9C5BF" stroke-width="1"/>'
             '<path d="M58 54 L60 44 H76 L78 54 Z" fill="#E0A63A"/>')
    return svg("#E3ECFD", "\n".join([f"  {phone}", f"  {chairs}", f"  {table}", text("19:00", "hei", 68, 49.5, 5.5, INK)]))


# 过敏: the common allergens, each a food on a ringed disc (the menu-key style), all
# eight together, and a diner who breaks out in spots after a peanut.
def peanut(cx=50, cy=50, s=1):
    shell = ("M50 22 C64 22 66 36 60 44 C56 49 56 51 60 56 C66 64 64 78 50 78 "
             "C36 78 34 64 40 56 C44 51 44 49 40 44 C34 36 36 22 50 22 Z")
    pits = "".join(f'<circle cx="{x}" cy="{y}" r="1.1" fill="#B88E5A"/>' for x, y in
                   [(46, 32), (54, 34), (50, 40), (46, 62), (54, 64), (50, 70), (44, 47), (56, 53)])
    return (f'<g transform="translate({cx} {cy}) scale({s}) rotate(-35) translate(-50 -50)">'
            f'<path d="{shell}" fill="#D9B27C" stroke="#A9814F" stroke-width="1.4"/>{pits}</g>')


def allergen(kind):
    """The food alone, drawn about the centre (50, 50)."""
    if kind == "peanut":
        return peanut()
    if kind == "shrimp":
        segs = "".join(f'<path d="M{50 + 10 * math.cos(a):.1f} {52 + 10 * math.sin(a):.1f} L{50 + 22 * math.cos(a):.1f} {52 + 22 * math.sin(a):.1f}" '
                       f'stroke="#F9C7A8" stroke-width="1.2"/>' for a in (math.radians(d) for d in range(-90, -290, -40)))
        return ('<path d="M60.3 39.7 A16 16 0 1 0 60.3 64.3" fill="none" stroke="#EF8A5B" stroke-width="13" stroke-linecap="round"/>'
                f'{segs}<path d="M60 63 L74 70 L70 74 L64 76 Z" fill="#E06A3A"/>'
                '<ellipse cx="64" cy="37" rx="8" ry="6" fill="#E06A3A"/><circle cx="67" cy="35" r="1.4" fill="#24211F"/>'
                '<path d="M70 33 Q78 24 86 20 M69 36 Q80 32 88 30" fill="none" stroke="#E06A3A" stroke-width="1" stroke-linecap="round"/>')
    if kind == "egg":
        return ('<ellipse cx="42" cy="48" rx="13" ry="17" fill="#FBF6E8" stroke="#D8CFB8" stroke-width="1.2"/>'
                '<ellipse cx="38" cy="42" rx="3" ry="5" fill="#FFFFFF"/>'
                '<path d="M54 62 A12 10 0 0 0 78 62 Z" fill="#FBF6E8" stroke="#D8CFB8" stroke-width="1.2"/>'
                '<path d="M54 62 L58 58 L62 62 L66 58 L70 62 L74 58 L78 62" fill="none" stroke="#D8CFB8" stroke-width="1"/>'
                '<circle cx="66" cy="63" r="5" fill="#F2B632"/>')
    if kind == "milk":
        return ('<path d="M37 26 H63 L59 78 H41 Z" fill="#DCEFF7" stroke="#7FA9BC" stroke-width="1.4"/>'
                '<path d="M38.2 38 H61.8 L59 76.6 H41 Z" fill="#FFFFFF"/>'
                '<path d="M38.2 38 Q44 35 50 38 T61.8 38" fill="#FFFFFF"/>'
                '<path d="M70 44 Q74 50 70 53 Q66 50 70 44 Z" fill="#FFFFFF" stroke="#C9D6DC" stroke-width=".8"/>')
    if kind == "wheat":
        grains = "".join(f'<ellipse cx="{50 + side * 4.5}" cy="{y}" rx="3.4" ry="6" fill="#E0B860" stroke="#B88E3A" stroke-width=".8" '
                         f'transform="rotate({side * 30} {50 + side * 4.5} {y})"/>'
                         f'<path d="M{50 + side * 6} {y - 5} L{50 + side * 12} {y - 15}" stroke="#C9A15B" stroke-width=".7"/>'
                         for y in range(34, 70, 8) for side in (-1, 1))
        return ('<path d="M50 84 Q49 60 50 26" fill="none" stroke="#B88E3A" stroke-width="2" stroke-linecap="round"/>'
                f'{grains}<ellipse cx="50" cy="26" rx="3.2" ry="6" fill="#E0B860" stroke="#B88E3A" stroke-width=".8"/>'
                '<path d="M50 20 V8" stroke="#C9A15B" stroke-width=".7"/>')
    if kind == "soy":
        pod = "".join(f'<circle cx="{x}" cy="{y}" r="9" fill="#7FAE4E"/>' for x, y in [(34, 46), (50, 42), (66, 38)])
        return ('<g transform="rotate(-8 50 44)">'
                f'<path d="M26 47 Q50 32 76 37 Q50 54 26 47 Z" fill="#7FAE4E"/>{pod}'
                '<path d="M30 52 Q50 50 72 44" fill="none" stroke="#5E8C3A" stroke-width="1"/>'
                '<path d="M74 37 q6 -3 8 -8" fill="none" stroke="#5E8C3A" stroke-width="1.4" stroke-linecap="round"/></g>'
                + "".join(f'<ellipse cx="{x}" cy="{y}" rx="5" ry="4.2" fill="#E8C86A" stroke="#C4A040" stroke-width=".8"/>'
                          f'<path d="M{x - 1.4} {y - 1.4} q1.4 1 2.8 0" fill="none" stroke="#C4A040" stroke-width=".6"/>'
                          for x, y in [(40, 70), (52, 73), (63, 68)]))
    if kind == "sesame":
        seeds = [(38, 34, 20, 0), (50, 30, -30, 0), (62, 36, 60, 1), (32, 48, -50, 0), (45, 45, 10, 1), (58, 48, -20, 0),
                 (70, 50, 40, 0), (38, 60, 70, 0), (51, 59, -60, 0), (64, 62, 15, 1), (44, 72, -10, 0), (58, 72, 50, 0)]
        return "".join(f'<path transform="translate({x} {y}) rotate({r}) scale(1.6)" d="M0 -4 Q3 0 0 4 Q-3 0 0 -4 Z" '
                       f'fill="{"#2B2B2B" if dark else "#F3E9D2"}" stroke="{"#2B2B2B" if dark else "#CBB994"}" stroke-width=".4"/>'
                       for x, y, r, dark in seeds)
    return fish_at(50, 50, .6)


ALLERGENS = ["peanut", "shrimp", "egg", "milk", "wheat", "soy", "sesame", "fish"]


def allergen_disc(kind):
    return ('<circle cx="50" cy="50" r="36" fill="#FFFFFF" stroke="#E0A63A" stroke-width="3"/>'
            f'<g transform="translate(50 50) scale(.82) translate(-50 -50)">{allergen(kind)}</g>')


def allergen_set():
    """All eight on one card, four by two."""
    cells = "".join(f'<g transform="translate({14.5 + 23.6 * (i % 4) - 18} {34 + 32 * (i // 4) - 18}) scale(.36)">{allergen_disc(k)}</g>'
                    for i, k in enumerate(ALLERGENS))
    return svg("#FDF1E4", f"  {cells}")


def allergy_reaction():
    """过敏: a peanut, and the diner breaks out in red spots and scratches."""
    spots = "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="#E05A5A" opacity=".85"/>' for x, y, r in
                    [(34, 45, 1.3), (45, 46, 1.2), (37, 49, 1), (43, 50, 1.1), (36, 58, 1.4), (44, 60, 1.2), (31, 64, 1.3),
                     (48, 66, 1.4), (40, 70, 1.2), (34, 74, 1.1), (46, 76, 1.3)])
    itch = '<path d="M24 46 l-4 -2 M23 50 l-5 0 M24 54 l-4 2" stroke="#E05A5A" stroke-width="1.2" stroke-linecap="round"/>'
    nut = (f'{peanut(76, 32, .32)}<circle cx="76" cy="32" r="12" fill="none" stroke="#C41E3A" stroke-width="2"/>'
           '<path d="M67.5 23.5 L84.5 40.5" stroke="#C41E3A" stroke-width="2"/>')
    return svg("#FDF1E4", "\n".join([f"  {person(40, 'sorry')}", f"  {spots}{itch}", f"  {nut}"]))


# 第七课's grammar as pictures: 跟 (跟我来, following; 跟朋友一起, together), 所有…都
# (every member of the set ticked), and 来 standing in for the verb (来一条鱼).
def scaled(cx, s, body):
    """Scale a figure about its feet line (cx, 82), as person() does."""
    return f'<g transform="translate({cx} 82) scale({s}) translate({-cx} -82)">{body}</g>'


def tick(cx, cy, r=3.2):
    return (f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#3E8E4E"/>'
            f'<path d="M{cx - r * .45} {cy} l{r * .3} {r * .35} l{r * .55} {-r * .65}" fill="none" stroke="#FFFFFF" '
            f'stroke-width="{r * .32:.2f}" stroke-linecap="round" stroke-linejoin="round"/>')


def follow_me():
    """跟我来: the waiter leads, an open hand pointing the way; the guests follow along
    the footsteps to the table."""
    steps = "".join(f'<ellipse cx="{x}" cy="{91 + (2 if i % 2 else -1)}" rx="2" ry="1.1" fill="#A88458"/>'
                    for i, x in enumerate(range(10, 78, 7)))
    arrow = '<path d="M80 90 H90 M86 86.5 L90 90 L86 93.5" fill="none" stroke="#A88458" stroke-width="1.4" stroke-linecap="round"/>'
    hand = (f'<path d="M66 64 Q76 60 84 56" fill="none" stroke="#FFFFFF" stroke-width="4.5" stroke-linecap="round"/>'
            f'<path d="M66 64 Q76 60 84 56" fill="none" stroke="#C9C5BF" stroke-width=".4"/>'
            f'<ellipse cx="86" cy="55" rx="3" ry="2" fill="{SKIN}" transform="rotate(-25 86 55)"/>')
    return svg("#F3E7D3", "\n".join([
        '  <rect x="0" y="84" width="100" height="16" fill="#C9A77C"/>',
        f"  {scaled(18, .55, person(18, 'happy', she=True))}", f"  {scaled(34, .6, person(34, 'happy'))}",
        f"  {scaled(58, .72, waiter(58))}", f"  {hand}", f"  {steps}{arrow}"]))


def eat_together():
    """跟朋友一起吃饭: two friends side by side at one table, sharing the dishes."""
    dishes = (f'<ellipse cx="50" cy="65" rx="10" ry="2.2" fill="#FFFFFF" stroke="#C9C5BF" stroke-width=".6"/>'
              f'<g transform="translate(50 63) scale(.16 .07) translate(-50 -50)">{fish_body()}</g>'
              '<path d="M27 66 h9 q-1 -3.5 -4.5 -3.5 q-3.5 0 -4.5 3.5 Z" fill="#FFFFFF" stroke="#C9C5BF" stroke-width=".6"/>'
              '<path d="M64 66 h9 q-1 -3.5 -4.5 -3.5 q-3.5 0 -4.5 3.5 Z" fill="#FFFFFF" stroke="#C9C5BF" stroke-width=".6"/>')
    return svg("#F3E7D3", "\n".join([
        '  <rect x="0" y="84" width="100" height="16" fill="#C9A77C"/>',
        f'  <g transform="translate(0 -8)">{scaled(32, .6, person(32, "happy"))}{scaled(68, .6, person(68, "happy", she=True))}</g>',
        f"  {seat(32)}{seat(68)}", f"  {diner_table(14, 86)}", f"  {dishes}"]))


def all_served():
    """所有的菜都上齐了: the table from above, every dish there and every one ticked."""
    chairs = "".join(f'<circle cx="{50 + 38 * dx}" cy="{50 + 38 * dy}" r="6" fill="#B07A4B"/>' for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)])
    spots = [(50 + 19 * math.cos(math.radians(a)), 50 + 19 * math.sin(math.radians(a))) for a in range(-90, 270, 60)]
    kinds = ["fish", "soup", "greens", "dumplings", "rice", "slices"]
    dishes = "".join(mini_dish(k, x, y) + tick(x + 5.5, y - 5.5) for k, (x, y) in zip(kinds, spots))
    return svg("#E3ECFD", "\n".join([f"  {chairs}", '  <circle cx="50" cy="50" r="30" fill="#FFFFFF" stroke="#C9C5BF" stroke-width="1"/>',
                                     f"  {dishes}"]))


def order_fish():
    """来一条鱼: the diner points at the tank and asks for one: 来 standing in for 要 / 点."""
    tank = ('<rect x="58" y="38" width="36" height="40" rx="2" fill="#BFE0EE" stroke="#7FA9BC" stroke-width="1.2"/>'
            '<rect x="58" y="38" width="36" height="5" fill="#E3F2F8"/>'
            + fish_at(70, 56, .2) + fish_at(83, 66, .18, flip=True) + fish_at(80, 50, .16))
    bubble = ('<path d="M10 8 H50 Q54 8 54 12 V28 Q54 32 50 32 H30 L24 38 L25 32 H10 Q6 32 6 28 V12 Q6 8 10 8 Z" '
              'fill="#FFFFFF" stroke="#C9C5BF" stroke-width=".8"/>'
              + fish_at(22, 20, .22) + text("×1", "hei", 42, 22, 9, INK))
    arm = (f'<path d="M40 66 Q50 60 60 56" fill="none" stroke="{HIM}" stroke-width="5.5" stroke-linecap="round"/>'
           f'<circle cx="62" cy="55" r="2.4" fill="{SKIN}"/><path d="M63 54 l4 -1.6" stroke="{SKIN}" stroke-width="1.6" stroke-linecap="round"/>')
    return svg("#F3E7D3", "\n".join([f"  {tank}", f"  {person(30, 'happy')}", f"  {arm}", f"  {bubble}"]))


NUMBERS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"]
NUMERALS = "零一二三四五六七八九十"

CLIPS.update({
    "one/rods": rod_board(1),
    "one/finger": raised(1, "一", "kai"),
    "one/die": die_face("一", "hei"),
    "one/balls": balls("one", "一", "hei"),
    "one/unicycle": unicycle(),
    "one/type": type_styles("一"),
    "two/rods": rod_board(2),
    "two/chopsticks": chopsticks(),
    "two/fingers": raised(2, "二", "song"),
    "two/balls": balls("two", "二", "hei"),
    "two/bicycle": bicycle(),
    "two/type": type_styles("二"),
    "ten/rods": ten_rods(),
    "ten/fingers": ten_fingers(),
    "ten/bowling": bowling(),
    "ten/type": type_styles("十"),
})

CLIPS.update({
    "eight/rods": rod_board(8),
    "eight/octopus": octopus(),
    "eight/spider": spider(),
    "eight/octagon": octagon(),
    "eight/trigrams": bagua(),
    "eight/die": die(),
    "eight/star-anise": star_anise(),
    "eight/type": type_styles("八"),
})

# For the /numerals/ cards (and the 一 二 八 十 radical pages).
CLIPS.update({f"{NUMBERS[n]}/shelves": shelves(lambda o, n=n: o["count"] == n, NUMERALS[n], "kai") for n in range(1, 6)})
CLIPS.update({f"{NUMBERS[n]}/carton": carton(n, NUMERALS[n], "kai") for n in range(11)})
CLIPS.update({"divide": mooncake_divided()})
CLIPS.update({"box": side_box(), "open-box": pit(), "down-box": far_gate(), "cover": covered_basket(),
              "enclosure": sheepfold(), "hiding-enclosure": hiding_nook(),
              "roof": deep_house(), "wrap": wrapping_person(), "lid": pot_lid(), "cap": pavilion_cap(), "private": guarding_arm(), "enter": doorway_walk()})
CLIPS.update({"complain/shop-chat": shop_chat(), "vent/shop": shop_vent()})
CLIPS.update({"together/film": film_together(), "leave/film": film_leave(), "look-for/film": film_look_for(),
              "forget/film": film_forget(), "unhappy/film": film_unhappy(), "so-so/film": film_reaction()})
CLIPS.update({"live-fish/tank": fish_tank(), "jin-weight/fish": fish_scale(),
              "fish-head/board": fish_part("head"), "fish-middle/board": fish_part("middle"),
              "fish-tail/board": fish_part("tail"), "fish-pieces/board": svg("#E6F0EE", BOARD + '\n  <g transform="translate(5 5) scale(.9)">' + fish_cut(gap=5) + "</g>"),
              "steamed-fish/plate": svg("#F7EFE2", steamed_fish_body()), "sliced-fish/board": svg("#E6F0EE", sliced_fish_body()),
              "fish-soup/bowl": svg(WOOD, GRAIN + "\n" + fish_soup_body()), "one-fish-three-ways": one_fish_three_ways()})
CLIPS.update({"smoking-area/restaurant": smoking_room("smoking"), "non-smoking-area/restaurant": smoking_room("non-smoking"),
              "menu/restaurant": menu(), "signature-dish/menu": menu("fish"), "recommend/waiter": recommend(),
              "reservation/table": reservation()})
CLIPS.update({f"allergy/{k}": svg("#FDF1E4", allergen_disc(k)) for k in ALLERGENS})
CLIPS.update({"allergy/set": allergen_set(), "allergy/reaction": allergy_reaction()})
CLIPS.update({"follow-me/waiter": follow_me(), "eat-together/table": eat_together(),
              "all-served/table": all_served(), "order-fish/tank": order_fish()})

# One fact-laden sentence per clip and language (the page shows the toggled one):
# it says what the picture shows and points at the feature that matters.
CAPTIONS = {
    "one": {"cn": "一根算筹", "jp": "算木一本", "en": "one counting rod"},
    "two": {"cn": "两根算筹", "jp": "算木二本", "en": "two counting rods"},
    "eight": {"cn": "八根算筹", "jp": "算木八本", "en": "eight counting rods"},
    "divide": {"cn": "月饼切成两半，向两边分开：“八”的本义（今作“分”）",
               "jp": "月餅を二つに切り分ける：「八」のもとの意味（今は「分」）",
               "en": "a mooncake cut in two, the halves parting: 八's first meaning (now written 分)"},
    "box": {"cn": "放东西的方形器具，开口朝右：“匚”的本义（《说文》：受物之器）",
            "jp": "物をしまう四角い器、口は右向き：「匚」のもとの意味",
            "en": "a square container for keeping things, open on the right: 匚's first meaning"},
    "open-box": {"cn": "地上挖开的坑，口朝上：“凵”（音同“坎”）",
                 "jp": "地面に掘った穴、口は上向き：「凵」",
                 "en": "a pit dug in the ground, open at the top: 凵 (kǎn, as in 坎 pit)"},
    "down-box": {"cn": "树林外面远处的界门，下面敞开：“冂”（《说文》：林外谓之冂，象远界也）",
                 "jp": "森のさらに向こう、遠い境の門。下が開いている：「冂」",
                 "en": "a boundary gate out past the woods, open below: 冂 (說文: beyond the woods lies 冂, the far border)"},
    "cover": {"cn": "用布盖住篮子，布从上面垂到两边：“冖”（《说文》：覆也）",
              "jp": "かごに布をかぶせる、布は両側に垂れる：「冖」（おおう）",
              "en": "a cloth thrown over a basket, hanging down both sides: 冖 (說文: to cover)"},
    "enclosure": {"cn": "四面围起来的羊圈（从上往下看）：“囗”（《说文》：回也），写得比“口”大",
                  "jp": "四方を囲んだ羊の囲い（上から見たところ）：「囗」、「口」より大きく書く",
                  "en": "a sheepfold walled on all four sides, seen from above: 囗 (說文: to surround), written bigger than 口"},
    "hiding-enclosure": {"cn": "藏东西的角落，上面另盖一块板：“匸”（《说文》：有所侠藏也）",
                         "jp": "物を隠す隅、上に板を一枚かぶせる：「匸」（かくしがまえ）",
                         "en": "a nook where something is tucked out of sight, a board laid over the top: 匸 (說文: something hidden away)"},
    "roof": {"cn": "屋顶从两边盖下来，上面一点是屋脊：“宀”（《说文》：交覆深屋也）；屋里有猪，就是“家”",
             "jp": "屋根が両側から覆いかぶさる家、上の点は棟の飾り：「宀」（うかんむり）。中に豚がいれば「家」",
             "en": "a house roofed over from both sides, the dot its ridge ornament: 宀 (說文: a deep house); put a pig 豕 under it and you have 家"},
    "wrap": {"cn": "人弯下身子，把孩子裹在怀里：“勹”（《说文》：裹也，象人曲形，有所包裹），“包”从它",
             "jp": "体を丸めて赤ちゃんを包みこむ人：「勹」（つつみがまえ）、「包」の形のもと",
             "en": "a person curled over, wrapping a baby in their arms: 勹 (說文: to wrap; a person bent round something it holds), the root of 包"},
    "lid": {"cn": "锅上平放的盖子，盖上一个把手：“亠”（《说文》没有这个部首，是后来字典查字用的，俗称“点横头”）",
            "jp": "鍋にのせた平らな蓋と、そのつまみ：「亠」（なべぶた）、名前もこの形から",
            "en": "a pot lid laid flat, its knob on top: 亠 (not a 說文 radical: later dictionaries made it a heading; Japanese calls it なべぶた, pot lid)"},
    "cap": {"cn": "亭子平平的顶从上面盖下来，两盏灯笼从顶上垂到框里：“襾”（《说文》：覆也），在字头写作“覀”，如“要”“票”",
            "jp": "東屋の平らな屋根が上から覆う、提灯が二つ屋根から下がる：「襾」（おおいかんむり）、上につくと「覀」（「要」「票」）",
            "en": "a pavilion's flat roof covering it from above, two lanterns hanging from the roof into the frame: 襾 (說文: to cover), written 覀 on top of a character (要, 票)"},
    "one/rods": {"cn": "算筹记数：一是一根竖筹", "jp": "算木の一は縦一本", "en": "rod numerals: 1 is one upright rod"},
    "one/finger": {"cn": "伸出一根手指表示一", "jp": "指一本で「一」", "en": "one finger up: 1"},
    "one/die": {"cn": "骰子的一点是红色的", "jp": "サイコロの一の目は赤い",
                "en": "the one on a Chinese or Japanese die is a big red pip"},
    "one/balls": {"cn": "一个橄榄球", "jp": "ラグビーボールが一つ",
                  "en": "one rugby ball (CN 橄榄球, “olive ball”, for its shape)"},
    "one/unicycle": {"cn": "独轮车只有一个轮子", "jp": "一輪車は車輪が一つ", "en": "a unicycle (JP 一輪車) has one wheel"},
    "one/type": {"cn": "楷体、宋体、黑体的“一”", "jp": "楷書体・明朝体・ゴシック体の「一」", "en": "一 in kai, song and hei type"},
    "two/rods": {"cn": "算筹记数：二是两根竖筹", "jp": "算木の二は縦二本", "en": "rod numerals: 2 is two upright rods"},
    "two/chopsticks": {"cn": "一双筷子有两根", "jp": "箸は二本で一膳", "en": "chopsticks: two sticks make one pair"},
    "two/fingers": {"cn": "伸出两根手指表示二", "jp": "指二本で「二」", "en": "two fingers up: 2"},
    "two/balls": {"cn": "两个圆球：网球和足球", "jp": "丸いボールが二つ：テニスボールとサッカーボール",
                  "en": "two round balls: a tennis ball and a football"},
    "two/bicycle": {"cn": "自行车有两个轮子", "jp": "自転車は車輪が二つ", "en": "a bicycle has two wheels"},
    "two/type": {"cn": "楷体、宋体、黑体的“二”", "jp": "楷書体・明朝体・ゴシック体の「二」", "en": "二 in kai, song and hei type"},
    "ten/rods": {"cn": "算筹记数：十是十位上一根横筹，个位空着", "jp": "算木の十は十の位に横一本、一の位は空き",
                 "en": "rod numerals: 10 is one rod across in the tens place, the units place left empty"},
    "enter": {"cn": "从门外走进屋里，这就是“入”", "jp": "戸口から家の中へ入っていく", "en": "going through the door from outside into the house: 入"},
    "ten/fingers": {"cn": "两只手有十个手指", "jp": "両手の指は十本", "en": "two hands, ten fingers"},
    "ten/bowling": {"cn": "保龄球有十个球瓶", "jp": "ボウリングのピンは十本", "en": "ten-pin bowling: ten pins"},
    "ten/type": {"cn": "楷体、宋体、黑体的“十”", "jp": "楷書体・明朝体・ゴシック体の「十」", "en": "十 in kai, song and hei type"},
    "eight/rods": {"cn": "算筹记数：八是一横三竖", "jp": "算木の八は横一本と縦三本",
                   "en": "rod numerals: 8 is one rod across, three upright"},
    "eight/octopus": {"cn": "章鱼（八爪鱼）有八条腿", "jp": "タコの足は八本",
                      "en": "an octopus (CN 八爪鱼, “eight-claw fish”) has eight arms"},
    "eight/spider": {"cn": "蜘蛛有八条腿", "jp": "クモの脚は八本", "en": "a spider has eight legs"},
    "eight/octagon": {"cn": "八边形有八条边", "jp": "八角形には辺が八つある", "en": "an octagon has eight sides"},
    "eight/trigrams": {"cn": "八卦一共有八个卦", "jp": "八卦は八つの卦からなる", "en": "the eight trigrams of the Yijing"},
    "eight/die": {"cn": "这个骰子有八个面", "jp": "このサイコロには面が八つある", "en": "this die has eight faces"},
    "eight/star-anise": {"cn": "八角有八个角", "jp": "八角（スターアニス）は角が八つ", "en": "star anise (八角) has eight points"},
    "eight/type": {"cn": "楷体、宋体、黑体的“八”", "jp": "楷書体・明朝体・ゴシック体の「八」", "en": "八 in kai, song and hei type"},
    # Nobody calls an empty box "zero eggs" in passing; 零个 / ゼロ個 is the answer to
    # "how many?", 空 the everyday word.
    "zero/carton": {"cn": "空盒子：一个鸡蛋也没有（零个）", "jp": "空っぽ：卵が一個もない（ゼロ個）",
                    "en": "empty: not one egg (zero eggs)"},
    "ten/carton": {"cn": "十个鸡蛋，一盒装满了", "jp": "卵が十個で一パック", "en": "ten eggs: a full box"},
    "complain/shop-chat": {"cn": "网上买的杯子碎了：先发照片给客服机器人，再点“转人工”",
                           "jp": "通販のマグが割れていた：写真をチャットボットに送って、「オペレーターにつなぐ」をタップ",
                           "en": "the mug came broken: send the shop's chat bot a photo, then tap “talk to a person” (转人工)"},
    "vent/shop": {"cn": "然后跟朋友吐槽：“那个客服太气人了！”", "jp": "あとで友だちに愚痴る：「あのサポート、ほんとひどくない？」",
                  "en": "afterwards, venting to a friend (吐槽): “that customer service was useless!”"},
}
CAPTIONS.update({
    "together/film": {"cn": "他们在一起很开心", "jp": "二人は一緒にいて幸せだった", "en": "they're happy together"},
    "leave/film": {"cn": "有一天她离开了，没有告诉他为什么", "jp": "ある日、彼女は理由も言わずに去った",
                   "en": "one day she leaves, without telling him why"},
    "look-for/film": {"cn": "他一直在找她", "jp": "彼はずっと彼女を探している", "en": "he keeps looking for her"},
    "forget/film": {"cn": "我会尽量忘了她", "jp": "できるだけ彼女を忘れるようにする", "en": "I'd do my best to forget her"},
    "unhappy/film": {"cn": "她一定很不高兴", "jp": "彼女はきっと怒るよ", "en": "she'd certainly be unhappy"},
    "so-so/film": {"cn": "他觉得还可以，女朋友挺喜欢的", "jp": "彼はまあまあ、彼女はけっこう気に入った",
                   "en": "he thought it was OK; his girlfriend quite liked it"},
})
CAPTIONS.update({
    "live-fish/tank": {"cn": "餐厅的鱼缸：客人可以自己挑一条活鱼", "jp": "店の生け簀：客が自分で魚を選ぶ",
                       "en": "the restaurant's fish tank: you pick your own live fish"},
    "jin-weight/fish": {"cn": "这条鱼两斤，就是一公斤。鱼按斤卖", "jp": "この魚は二斤、つまり一キロ。魚は斤で売る",
                        "en": "this fish weighs 2 jin, which is 1 kg; fish are sold by the jin"},
    "fish-head/board": {"cn": "鱼头", "jp": "魚の頭", "en": "the head (头) of the fish"},
    "fish-middle/board": {"cn": "鱼的中间", "jp": "魚の真ん中", "en": "the middle (中间) of the fish"},
    "fish-tail/board": {"cn": "鱼尾", "jp": "魚の尾", "en": "the tail (尾) of the fish"},
    "fish-pieces/board": {"cn": "一条鱼切成三段", "jp": "魚を三つにぶつ切り", "en": "one fish cut into three pieces (段)"},
    "steamed-fish/plate": {"cn": "清蒸鱼：上面放葱丝和姜丝", "jp": "清蒸魚：ネギと生姜を載せて蒸す",
                           "en": "steamed fish (清蒸), topped with shredded scallion and ginger"},
    "sliced-fish/board": {"cn": "把鱼肉切成薄薄的鱼片", "jp": "魚の身を薄く切る（魚片）", "en": "the flesh cut into thin slices (鱼片)"},
    "fish-soup/bowl": {"cn": "鱼头豆腐汤：鱼头、鱼块和豆腐", "jp": "魚の頭と豆腐のスープ：頭と切り身と豆腐",
                       "en": "fish-head and tofu soup: the head, chunks of fish and tofu"},
    "one-fish-three-ways": {"cn": "一鱼三吃：比如鱼头做汤，中间切片，鱼尾清蒸",
                            "jp": "一魚三食：たとえば頭はスープ、真ん中は切り身、尾は蒸し物に",
                            "en": "one fish, three dishes (一鱼三吃): say, the head in soup, the middle sliced, the tail steamed"},
})
CAPTIONS.update({
    "smoking-area/restaurant": {"cn": "吸烟区：这边可以吸烟", "jp": "喫煙席：こちらはタバコを吸える", "en": "the smoking area (吸烟区): smoking allowed on this side"},
    "non-smoking-area/restaurant": {"cn": "非吸烟区：这边不能吸烟", "jp": "禁煙席：こちらは禁煙", "en": "the non-smoking area (非吸烟区); 非 means “non-”"},
    "menu/restaurant": {"cn": "菜单：每个菜都有照片和价钱", "jp": "メニュー：料理ごとに写真と値段", "en": "the menu (菜单): a photo and a price for every dish"},
    "signature-dish/menu": {"cn": "招牌菜：这家餐厅最有名的菜", "jp": "看板料理：この店でいちばん有名な料理",
                            "en": "the signature dish (招牌菜): what the restaurant is known for"},
    "recommend/waiter": {"cn": "服务员推荐招牌菜：清蒸鱼", "jp": "店員のおすすめは看板料理の清蒸魚",
                         "en": "the waiter recommends (推荐) the signature dish: steamed fish"},
    "reservation/table": {"cn": "打电话预定：晚上七点，四个人", "jp": "電話で予約：夜七時、四人",
                          "en": "booking a table by phone (预定): 7 pm, four people"},
})
ALLERGEN_NAMES = {"peanut": ("花生", "ピーナッツ", "peanuts"), "shrimp": ("虾", "エビ", "shrimp"),
                  "egg": ("鸡蛋", "卵", "eggs"), "milk": ("牛奶", "牛乳", "milk"), "wheat": ("小麦", "小麦", "wheat"),
                  "soy": ("大豆", "大豆", "soybeans"), "sesame": ("芝麻", "ごま", "sesame"), "fish": ("鱼", "魚", "fish")}
CAPTIONS.update({f"allergy/{k}": {"cn": f"常见的过敏原：{cn}", "jp": f"よくあるアレルゲン：{jp}", "en": f"a common allergen: {en} ({cn})"}
                 for k, (cn, jp, en) in ALLERGEN_NAMES.items()})
CAPTIONS.update({
    "allergy/set": {"cn": "常见的过敏原：花生、虾、鸡蛋、牛奶、小麦、大豆、芝麻、鱼",
                    "jp": "よくあるアレルゲン：ピーナッツ・エビ・卵・牛乳・小麦・大豆・ごま・魚",
                    "en": "common allergens: peanuts, shrimp, eggs, milk, wheat, soy, sesame, fish"},
    "allergy/reaction": {"cn": "他对花生过敏，一吃就起红疹", "jp": "彼はピーナッツアレルギーで、食べるとすぐ発疹が出る",
                         "en": "he's allergic to peanuts (对花生过敏): one bite and he comes out in a red rash"},
})
CAPTIONS.update({
    "follow-me/waiter": {"cn": "服务员说：“请跟我来。”", "jp": "店員：「こちらへどうぞ」", "en": "the waiter: “follow me, please” (跟我来)"},
    "eat-together/table": {"cn": "我跟朋友一起吃饭", "jp": "友だちと一緒にご飯を食べる", "en": "eating with a friend (跟朋友一起)"},
    "all-served/table": {"cn": "所有的菜都上齐了", "jp": "料理が全部そろった", "en": "every dish has arrived (所有的菜都…)"},
    "order-fish/tank": {"cn": "“来一条鱼！”这里的“来”就是“要”", "jp": "「魚を一匹ください！」中国語の「来」は「ください」の意味",
                        "en": "“one fish for us!” (来一条鱼): here 来 just means “I'll have”"},
})
CAPTIONS.update({f"{NUMBERS[n]}/shelves": count_caption(n) for n in range(1, 6)})
CAPTIONS.update({f"{NUMBERS[n]}/carton": {"cn": f"盒子里有{'两' if n == 2 else NUMERALS[n]}个鸡蛋",
                                          "jp": f"卵が{NUMERALS[n]}個", "en": f"{NUMBERS[n]} egg{'s' * (n > 1)}"}
                 for n in range(1, 10)})

# Clips whose point is faces a flat view hides: the one-radical page shows the clip
# with a "3D" badge, and a click swaps in a solid you drag to turn (shared/solid.js
# draws it; the value names its model there).
SOLIDS = {"eight/die": "d8"}

# Clips that take a radical page's big slot ahead of the photos (otherwise a photo with
# an example sentence leads): where the drawing, not a photo, shows the sense best.
LEADS = {"box", "open-box", "down-box", "cover", "enclosure", "hiding-enclosure", "roof", "wrap", "lid", "cap", "private", "ten", "enter"}

# Family files: data/clip-families/<family>.py, one per drawing family, so that parallel
# sessions (scripts/worktree.sh) each edit their own file instead of the same
# CLIPS.update / LEADS lines here. Each file runs in this module's namespace, in name
# order, after everything above: it uses the helpers directly (walker(), svg(), text() …)
# and registers with CLIPS.update({...}), CAPTIONS.update({...}), LEADS |= {...}.
#
# A family adds keys; it never redraws one it doesn't own. Generated clips land in
# shared/referents/, which every worktree shares, so a redraw under a built-in key
# (oneoff's morning, run 1) is overwritten by the next build elsewhere. Each such key
# goes into CLASHES as (family file, key, owner); main() and check-source.py refuse them.
OWNER = dict.fromkeys(CLIPS, "clips.py")
CLASHES = []
for _family in sorted((paths.DATA / "clip-families").glob("*.py")):
    _before = dict(CLIPS)
    exec(compile(_family.read_text(encoding="utf-8"), str(_family), "exec"), globals())
    for _key, _svg in CLIPS.items():
        if _key not in _before:
            OWNER[_key] = _family.name
        elif _svg != _before[_key]:
            CLASHES.append((_family.name, _key, OWNER[_key]))


def clip_file(key):
    slug, _, variant = key.partition("/")
    return slug, f"{slug}-clip{'-' + variant if variant else ''}.svg"




def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--apply", action="store_true", help="write data/referents.json (default: plan only)")
    args = ap.parse_args()
    if CLASHES:
        for family, key, owner in CLASHES:
            print(f"✗ clip-families/{family} redraws {key!r}, which {owner} owns: give it its own key "
                  f"(e.g. {key.partition('/')[0]}/<variant>)", file=sys.stderr)
        return 1

    clips = {}  # slug →[(file, caption, solid, lead, bg)], in CLIPS order
    written = 0
    for key, svg_text in CLIPS.items():
        slug, file = clip_file(key)
        path = IMG / file
        # Only rewrite a clip whose content changed: an untouched mtime keeps rsync
        # (size+mtime) from re-sending it on deploy.
        if not path.exists() or path.read_text() != svg_text:
            path.write_text(svg_text)
            written += 1
        # the tile's colour (its first rect), so a page can fill the space around the clip with it
        bg = m.group(1) if (m := re.search(r'<rect\b[^>]*\bfill="(#[0-9A-Fa-f]{3,6})"', svg_text)) else None
        clips.setdefault(slug, []).append((file, CAPTIONS.get(key), SOLIDS.get(key), key in LEADS, bg))
    print(f"wrote {written} of {len(CLIPS)} clips to {IMG.relative_to(paths.ROOT)}/ (the rest unchanged)")

    refs = json.loads(REFS.read_text())
    before = json.dumps(refs, sort_keys=True)
    gone = set()  # stale clip files, removed from disk with --apply
    for slug, files in sorted(clips.items()):
        entry = refs.setdefault(slug, {"label": slug, "images": []})
        old = {im["file"]: im for im in entry.get("images", [])}
        ours = []
        for file, caption, solid, lead, bg in files:
            im = old.pop(file, None) or {"file": file, "credit": "lang-pages", "license": "CC0", "source": ""}
            im.pop("caption", None)
            im.pop("solid", None)
            im.pop("lead", None)
            im.pop("bg", None)
            if caption:
                im["caption"] = caption
            if solid:
                im["solid"] = solid
            if lead:
                im["lead"] = True
            if bg:
                im["bg"] = bg
            ours.append(im)
            if file not in {i["file"] for i in entry.get("images", [])}:
                print(f"  {slug}: + {file}")
        # A clip of ours no longer in CLIPS (dropped, like two/die) goes; photos stay.
        stale = {f for f in old if f.startswith(f"{slug}-clip") and old[f].get("credit") == "lang-pages"}
        for f in sorted(stale):
            print(f"  {slug}: - {f}")
        entry["images"] = ours + [im for im in entry.get("images", []) if im["file"] in old and im["file"] not in stale]
        gone.update(stale)
    if json.dumps(refs, sort_keys=True) == before:
        print("referents.json already matches")
    elif not args.apply:
        print("plan only; re-run with --apply")
    else:
        REFS.write_text(json.dumps(dict(sorted(refs.items())), ensure_ascii=False, indent=2) + "\n")
        for f in gone:
            (IMG / f).unlink(missing_ok=True)


if __name__ == "__main__":
    sys.exit(main())

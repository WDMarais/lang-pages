#!/usr/bin/env python3
"""Our own clip art: the source for every shared/referents/<slug>-clip.svg.

A clip is house-style flat art: a 100×100 viewBox, a rounded background tile, a few
flat colours and no text. It is credited "lang-pages", CC0. A clip covers a referent
that has no honest photo (隶's hand catching a tail, the counting rods of 一 二 十),
or reduces one to its essentials beside the photos. Families share helpers so they
stay consistent: rod() for counting rods, stroke() on a 田字格 grid, foot(), paw().

The SVG files are generated (shared/referents/ is not in git); this file is the
source. Each run rewrites them and lists any clip that data/referents.json lacks as
its referent's FIRST image, creating the referent if needed.

  python3 data/clips.py            # write the SVGs, plan the referents.json changes
  python3 data/clips.py --apply    # ... and write data/referents.json
  rsvg-convert -w 200 shared/referents/eight-clip.svg -o /tmp/eight.png   # preview

Then python3 data/build.py.
"""
import argparse
import json

import paths

REFS = paths.DATA / "referents.json"
IMG = paths.ROOT / "shared" / "referents"


def svg(bg, body):
    """A clip: the rounded background tile, then the body."""
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">\n  <rect width="100" height="100" rx="12" fill="{bg}"/>\n{body}\n</svg>\n'


# Palette (beyond these, a clip may use a colour of its own).
PAPER, INK, GRID = "#F6F1E6", "#24211F", "#D9826B"
BAMBOO, NODE = "#C9A15B", "#8C6A2E"
SKIN, SKIN_D = "#E2A97E", "#B97F57"
BRONZE, BRONZE_D = "#5E8C78", "#3F6655"
# A 田字格 practice square: the stroke radicals sit in it.
grid = (f'  <g fill="none" stroke="{GRID}" stroke-width="1.5">\n'
        f'    <rect x="12" y="12" width="76" height="76"/>\n'
        f'    <path d="M50 12 V88 M12 50 H88" stroke-dasharray="4 3"/>\n  </g>')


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
 "private": svg("#EFE8F4", f'  <path d="M72 30 Q44 16 28 46 Q20 74 50 78 L72 72" fill="none" stroke="{SKIN}" stroke-width="12" stroke-linecap="round"/>\n'
   f'  <circle cx="50" cy="52" r="12" fill="#F5B942"/>\n  <rect x="46" y="48" width="8" height="8" fill="{NODE}"/>'),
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




def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--apply", action="store_true", help="write data/referents.json (default: plan only)")
    args = ap.parse_args()

    for slug, svg_text in CLIPS.items():
        (IMG / f"{slug}-clip.svg").write_text(svg_text)
    print(f"wrote {len(CLIPS)} clips to {IMG.relative_to(paths.ROOT)}/")

    refs = json.loads(REFS.read_text())
    added = 0
    for slug in sorted(CLIPS):
        file = f"{slug}-clip.svg"
        entry = refs.setdefault(slug, {"label": slug, "images": []})
        images = entry.setdefault("images", [])
        if any(im["file"] == file for im in images):
            continue
        images.insert(0, {"file": file, "credit": "lang-pages", "license": "CC0", "source": ""})
        added += 1
        print(f"  {slug}: + {file}" + (" (new referent)" if len(images) == 1 else f" before {len(images) - 1} photo(s)"))
    if not added:
        print("referents.json already lists every clip")
    elif not args.apply:
        print("plan only; re-run with --apply")
    else:
        REFS.write_text(json.dumps(dict(sorted(refs.items())), ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()

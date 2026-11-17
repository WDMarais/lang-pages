# ruff: noqa: F821  -- runs in data/clips.py's namespace (svg, WIDE, INK, SKIN, apple … come from there)
# Scenes: a radical's original sense shown as a small event or an instrument in use,
# where no photo shows it (隶) or a drawing shows it more plainly than one (比's balance).
#
# Runs in data/clips.py's namespace after motion.py and oneoff.py; the helpers here carry
# an sc_ prefix so they never shadow another family's.

import math


def sc_ground(y, fill):
    return f'<rect x="{-WIDE:g}" y="{y}" width="{100 + 2 * WIDE:g}" height="{100 - y}" fill="{fill}"/>'


def sc_shade(x, y, rx):
    return f'<ellipse cx="{x}" cy="{y + .6}" rx="{rx}" ry="{rx * .16:.2f}" fill="#24211F" opacity=".16"/>'


def sc_limb(pts, colour, w):
    d = "M" + " L".join(f"{x:g} {y:g}" for x, y in pts)
    return f'<path d="{d}" stroke="{colour}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round" fill="none"/>'


# ── 隶: running after a fox and catching it by the tail ──

FOX, FOX_D, FOX_L = "#D9762B", "#A9541A", "#F6EBDD"


def fox():
    """A fox galloping right, both pairs of legs stretched out, its tail streaming back
    to the left; returns (body, tail) so the tail can go under the catcher's fist."""
    legs = (sc_limb([(91, 64), (99, 70), (106, 72)], FOX_D, 3.4) +
            sc_limb([(73, 64), (64, 71), (56, 73)], FOX_D, 3.4) +
            sc_limb([(94, 63), (103, 67), (110, 68)], FOX, 3.6) +
            sc_limb([(76, 65), (68, 73), (60, 76)], FOX, 3.6))
    body = (f'<ellipse cx="84" cy="59" rx="15" ry="7.5" fill="{FOX}" transform="rotate(-6 84 59)"/>'
            f'<path d="M78 64 Q86 67 95 62" stroke="{FOX_L}" stroke-width="3" stroke-linecap="round" fill="none"/>')
    head = (f'<path d="M96 54 L106 46 L114 55 L104 60 Z" fill="{FOX}"/>'
            f'<path d="M107 56.5 L118 55 L108 60.5 Z" fill="{FOX_L}"/>'
            f'<circle cx="118" cy="55.2" r="1.3" fill="{INK}"/>'
            f'<path d="M100 48.5 L101 40 L106 46 Z" fill="{FOX_D}"/>'
            f'<path d="M104 47 L107 39.5 L109.5 47.5 Z" fill="{FOX}"/>'
            f'<circle cx="108.4" cy="51.6" r="1.4" fill="{INK}"/>')
    # the tail: thick at the rump, out to a white tip just past the fist
    tail = (f'<path d="M71 56 C62 46 50 43 40 46 C36 47 33 49 33.5 51.5 C34 54 38 55.5 42 55.5 '
            f'C52 58 62 63 72 63 Z" fill="{FOX}"/>'
            f'<path d="M40 47 C36 47 33 49 33.5 51.5 C34 54 38 54.5 42 54.5 C40.5 52 40.5 49.5 40 47 Z" fill="{FOX_L}"/>')
    return legs + body + head, tail


def catcher():
    """Someone running right, leaning in, one arm thrown forward to the fox's tail;
    returns (body, fist): the fist goes on top of the tail."""
    top, legs, hair = "#3A7CA5", "#3E4A5C", "#2E2622"
    hip, shoulder = (6, 61), (16, 41)
    back = (sc_limb([hip, (-2, 70), (-12, 72)], legs, 5.6) +
            sc_limb([shoulder, (8, 50), (2, 55)], top, 4.6))
    front = (sc_limb([hip, (16, 69), (13, 83)], legs, 5.6) +
             sc_limb([(13, 83), (19, 83)], "#2A2A2A", 3.6) +
             sc_limb([(-12, 72), (-15, 66)], "#2A2A2A", 3.6))
    torso = sc_limb([hip, shoulder], top, 10)
    head = (f'<circle cx="21" cy="32" r="6.4" fill="{SKIN}"/>'
            f'<circle cx="25.6" cy="31" r=".9" fill="{INK}"/>'
            f'<path d="M14.6 32 Q14 24.6 20.6 24.8 Q26.4 25 27 28.6 Q21.6 28 18.6 30.2 Q18.2 34.2 15.6 35.4 Z" fill="{hair}"/>')
    arm = sc_limb([shoulder, (28, 46), (39, 50)], top, 4.6)
    fist = (f'<rect x="38" y="46" width="9" height="9.4" rx="3.6" fill="{SKIN}"/>'
            f'<path d="M41 48.6 H46 M41 51.2 H46 M41 53.8 H46" stroke="{SKIN_D}" stroke-width=".9" stroke-linecap="round"/>')
    return back + front + torso + head + arm, fist


def tail_catch():
    """隶 (dài; 說文 及也。从又，从尾省。又，持尾者，从後及之也: to reach; a hand (又)
    and a shortened 尾, tail: the hand holds the tail, reaching it from behind)."""
    floor = 86
    sky, grass = "#E4EEF2", "#B8C98A"
    fox_body, tail = fox()
    person, fist = catcher()
    speed = "".join(f'<path d="M{x} {y} h{w}" stroke="#FFFFFF" stroke-width="1.6" stroke-linecap="round" opacity=".9"/>'
                    for x, y, w in [(-14, 40, 10), (-15, 50, 7), (-10, 58, 9), (52, 66, 7), (47, 72, 9)])
    dust = "".join(f'<circle cx="{x}" cy="{floor - r * .6:.1f}" r="{r}" fill="#D8CDB0" opacity=".8"/>'
                   for x, r in [(-15, 2.6), (-11, 1.8), (52, 2.2), (56, 1.5)])
    shades = sc_shade(4, floor, 13) + sc_shade(84, floor, 15)
    return svg(sky, "\n".join([f'  {sc_ground(floor, grass)}', f'  {shades}{dust}{speed}',
                               f'  {fox_body}', f'  {person}', f'  {tail}', f'  {fist}']), wide=True)


# ── 比: a two-pan balance comparing weights ──

WOOD, WOOD_D = "#A8774A", "#7A5232"
BRASS, BRASS_D = "#C9A24A", "#94742C"


def pan(cx, y, load):
    """A brass pan hung on three cords from the beam end at (cx, y - 26), `load` on top."""
    cords = "".join(f'<path d="M{cx} {y - 26} L{cx + dx} {y}" stroke="{BRASS_D}" stroke-width=".8"/>' for dx in (-12, 0, 12))
    bowl = (f'<path d="M{cx - 14} {y} Q{cx} {y + 9} {cx + 14} {y} Z" fill="{BRASS}" stroke="{BRASS_D}" stroke-width="1"/>'
            f'<path d="M{cx - 14} {y} H{cx + 14}" stroke="{BRASS_D}" stroke-width="1.6" stroke-linecap="round"/>')
    return cords + load + bowl


def balance():
    """比 (bǐ, compare; JP くらべる): a balance, the commonest comparing instrument; two
    apples outweigh one, so the left pan sits lower."""
    table, table_d = "#D9C29A", "#BFA578"
    wall = "#EAF0E6"
    px, py, half, tilt = 50, 20, 34, 9
    r = math.radians(tilt)
    lx, ly = px - half * math.cos(r), py + half * math.sin(r)
    rx, ry = px + half * math.cos(r), py - half * math.sin(r)
    top = 84
    stand = (f'<path d="M36 {top} L40 {top - 6} H60 L64 {top} Z" fill="{WOOD_D}"/>'
             f'<rect x="47.5" y="{py}" width="5" height="{top - 6 - py}" fill="{WOOD}"/>')
    beam = (f'<path d="M{lx:.1f} {ly:.1f} L{rx:.1f} {ry:.1f}" stroke="{BRASS_D}" stroke-width="3.6" stroke-linecap="round"/>'
            f'<path d="M{lx:.1f} {ly:.1f} L{rx:.1f} {ry:.1f}" stroke="{BRASS}" stroke-width="2" stroke-linecap="round"/>'
            f'<circle cx="{px}" cy="{py}" r="3.4" fill="{BRASS_D}"/><circle cx="{px}" cy="{py}" r="1.4" fill="{BRASS}"/>')
    # the pointer swings with the beam, off the scale's centre mark
    pointer = (f'<path d="M{px} {py} L{px + 13 * math.sin(r):.1f} {py + 13 * math.cos(r):.1f}" stroke="{INK}" stroke-width="1.4" stroke-linecap="round"/>'
               f'<path d="M45 {py + 15} Q50 {py + 17} 55 {py + 15}" stroke="{WOOD_D}" stroke-width="1" fill="none"/>'
               f'<path d="M50 {py + 14.6} v2.6" stroke="{WOOD_D}" stroke-width="1"/>')
    s = .5
    two = (f'<g transform="translate({lx - 6.5:.1f} {ly + 26 - 6.5:.1f}) scale({s})">{apple(0, 0, "#C0392B", "#8E2A1F")}</g>'
           f'<g transform="translate({lx + 6.5:.1f} {ly + 26 - 6.5:.1f}) scale({s})">{apple(0, 0, "#C0392B", "#8E2A1F")}</g>')
    one = f'<g transform="translate({rx:.1f} {ry + 26 - 6.5:.1f}) scale({s})">{apple(0, 0, "#C0392B", "#8E2A1F")}</g>'
    tabletop = (f'<rect x="{-WIDE:g}" y="{top}" width="{100 + 2 * WIDE:g}" height="{100 - top}" fill="{table}"/>'
                f'<rect x="{-WIDE:g}" y="{top}" width="{100 + 2 * WIDE:g}" height="2" fill="{table_d}"/>')
    return svg(wall, "\n".join([f'  {tabletop}', f'  {sc_shade(50, top, 16)}', f'  {stand}',
                                f'  {pan(lx, ly + 26, two)}', f'  {pan(rx, ry + 26, one)}',
                                f'  {beam}', f'  {pointer}']), wide=True)


CLIPS.update({
    "catch-up-with/tail": tail_catch(),
    "compare/balance": balance(),
})

CAPTIONS.update({
    "catch-up-with/tail": {"cn": "追上去，一把抓住狐狸的尾巴：“隶”是一只手（又）从后面抓住尾巴（《说文》：及也）",
                           "jp": "逃げるキツネに追いつき、しっぽをつかむ。「隶」は後ろから手（又）でしっぽをつかむ形（『説文』：及ぶ）",
                           "en": "running down a fox and grabbing its tail: 隶 is a hand (又) holding a tail from behind (說文: to reach)"},
    "compare/balance": {"cn": "天平上比轻重：左边两个苹果，右边一个，左边比右边重",
                        "jp": "天秤で重さを比べる：左はりんご二つ、右は一つ。左のほうが重い",
                        "en": "a balance compares weights (比轻重): two apples on the left, one on the right, so the left is heavier"},
})

LEADS |= {"catch-up-with/tail"}

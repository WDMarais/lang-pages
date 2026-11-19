# ruff: noqa: F821  -- runs in data/clips.py's namespace (svg, WIDE, INK, CLIPS … come from there)
# The comparison family (大 小 比 長 高) and the one-off clips (弋 辰 鬯).
#
# Runs in data/clips.py's namespace (see the loader there): svg(), text(), DIM, WIDE and
# the palette are just there. Comparison clips show two of one thing that differ in one
# attribute only: the clip's subject in colour, its foil dimmed (DIM), so 大 and 小 are
# the same drawing with the focus swapped.


def lit(g, on=True):
    return g if on else f'<g filter="url(#dim)">{g}</g>'


def ground(y, fill):
    return f'<rect x="{-WIDE:g}" y="{y}" width="{100 + 2 * WIDE:g}" height="{100 - y}" fill="{fill}"/>'


def shade(x, y, rx):
    return f'<ellipse cx="{x}" cy="{y + .6}" rx="{rx}" ry="{rx * .16:.2f}" fill="#24211F" opacity=".16"/>'


# ── 大 / 小: one dog, drawn at two sizes ──

DOG, DOG_D, DOG_L = "#C98F55", "#8E5E33", "#E6C08F"


def dog(x, y, s):
    """A dog in profile facing left, its feet on (x, y); about 46 wide and 34 tall at s=1."""
    legs = "".join(f'<rect x="{lx}" y="-13" width="4.4" height="13" rx="2" fill="{c}"/>'
                   for lx, c in [(-12, DOG_D), (6, DOG_D), (-16, DOG), (10, DOG)])
    body = (f'<path d="M16 -24 Q21 -31 24 -34" stroke="{DOG}" stroke-width="3.4" stroke-linecap="round" fill="none"/>'
            f'<rect x="-19" y="-27" width="37" height="16" rx="8" fill="{DOG}"/>'
            f'<path d="M-12 -12 Q2 -9 12 -12" stroke="{DOG_L}" stroke-width="3" stroke-linecap="round" fill="none"/>')
    head = (f'<path d="M-17 -24 L-21 -31" stroke="{DOG}" stroke-width="8" stroke-linecap="round"/>'
            f'<circle cx="-22" cy="-33" r="7.5" fill="{DOG}"/>'
            f'<ellipse cx="-29" cy="-30" rx="5.4" ry="3.8" fill="{DOG_L}"/>'
            f'<circle cx="-33.6" cy="-31" r="1.7" fill="{INK}"/>'
            f'<circle cx="-24.5" cy="-35.5" r="1.3" fill="{INK}"/>'
            f'<path d="M-19 -39 Q-13 -38 -14 -28 Q-17 -30 -19 -34 Z" fill="{DOG_D}"/>'
            f'<path d="M-25 -26.2 L-17 -24.6" stroke="#C0504D" stroke-width="2.2" stroke-linecap="round"/>')
    return (shade(x, y, 22 * s) +
            f'<g transform="translate({x} {y}) scale({s})">{legs}{body}{head}</g>')


def two_dogs(focus):
    floor = 84
    big, small = dog(44, floor, 1.5), dog(100, floor, .6)
    return svg("#E3EDF2", "\n".join([DIM, f'  {ground(floor, "#C7D3A2")}',
                                    f'  {lit(big, focus == "big")}', f'  {lit(small, focus == "small")}']), wide=True)


# ── 比: two children back to back, comparing heights (背比べ) ──

def stander(x, y, s, top, legs, hair, flip=False):
    """A child standing in profile facing right, feet at (x, y), about 38 tall at s=1."""
    body = (f'<path d="M-1.6 -15 V-1" stroke="{legs}" stroke-width="4.4" stroke-linecap="round"/>'
            f'<path d="M1.2 -15 V-1" stroke="{legs}" stroke-width="4.4" stroke-linecap="round"/>'
            f'<path d="M-3.6 0 H4.2 M-.8 0 H6.8" stroke="#2A2A2A" stroke-width="2.6" stroke-linecap="round"/>'
            f'<path d="M0 -28 V-15" stroke="{top}" stroke-width="7.4" stroke-linecap="round"/>'
            f'<path d="M.8 -27 V-16.5" stroke="{top}" stroke-width="3.4" stroke-linecap="round"/>'
            f'<circle cx="1" cy="-15.4" r="1.8" fill="{SKIN}"/>'
            f'<circle cx=".6" cy="-33" r="4.8" fill="{SKIN}"/>'
            f'<circle cx="4.6" cy="-33.6" r=".7" fill="{INK}"/>'
            f'<path d="M-4.6 -33 Q-4.2 -38.8 1 -38.3 Q5.2 -37.9 5.2 -35.2 Q1 -35.8 -1.4 -34.2 Q-1.6 -31 -3.8 -30 Z" fill="{hair}"/>')
    flip_t = " scale(-1 1)" if flip else ""
    return f'<g transform="translate({x} {y}) scale({s}){flip_t}">{body}</g>'


def back_to_back():
    floor = 88
    wall, skirting = "#EFE3CF", "#C9B79A"
    a_s, b_s = 1.95, 1.62          # the taller faces left, the shorter right; backs at x 50
    a_top, b_top = floor - 38.3 * a_s, floor - 38.3 * b_s
    room = f'{ground(floor, "#C9A577")}<rect x="{-WIDE:g}" y="{floor - 3}" width="{100 + 2 * WIDE:g}" height="3" fill="{skirting}"/>'
    # a height chart on the wall at the right, and a level line from each head to it
    cx = 104
    ticks = "".join(f'<path d="M{cx - (3 if i % 2 else 5)} {y} H{cx}" stroke="#7A6A55" stroke-width=".8"/>'
                    for i, y in enumerate(range(16, floor - 3, 6)))
    chart = (f'<rect x="{cx - 6}" y="10" width="10" height="{floor - 13}" fill="#FBF6EC" stroke="#C9B79A" stroke-width=".8"/>{ticks}')
    levels = "".join(f'<path d="M{x0} {y:.1f} H{cx}" stroke="{c}" stroke-width="1.3" stroke-dasharray="3 2"/>'
                     f'<path d="M{cx - 7} {y:.1f} l-3 -2.2 v4.4 Z" fill="{c}"/>'
                     for x0, y, c in [(44, a_top, "#3A7CA5"), (60, b_top, "#C0504D")])
    kids = (shade(50, floor, 14) +
            stander(42.6, floor, a_s, "#3A7CA5", "#3E4A5C", "#2E2622", flip=True) +
            stander(56.2, floor, b_s, "#C0504D", "#5A4A3A", "#4A3226"))
    return svg(wall, "\n".join([f'  {room}', f'  {chart}', f'  {kids}', f'  {levels}']), wide=True)


# ── 長: long hair and short hair, face on ──

def front(cx, top, hair, hair_end=None, s=1.5, foot=120):
    """A head-and-shoulders figure facing us (clips.py's face()), shoulders running off the
    tile's foot. With `hair_end` (y, before scaling) two locks fall from the temples over
    the shoulders and taper to points there; without, the hair is the short cap face()
    draws."""
    torso = (f'<path d="M{cx - 20} 112 V66 Q{cx - 20} 57.5 {cx - 9} 55.5 Q{cx} 54.4 {cx + 9} 55.5 '
             f'Q{cx + 20} 57.5 {cx + 20} 66 V112 Z" fill="{top}"/>')
    neck = f'<rect x="{cx - 3.6}" y="47" width="7.2" height="8" rx="2" fill="{SKIN_D}"/>'
    locks = ""
    if hair_end:
        e = hair_end
        locks = "".join(
            f'<path d="M{cx + d * 9.6} 37 Q{cx + d * 14} {(37 + e) / 2} {cx + d * 12.5} {e} '
            f'Q{cx + d * 10} {e - 2} {cx + d * 7.6} {e - 6} Q{cx + d * 8.8} {(45 + e) / 2} {cx + d * 7.4} 45 Z" fill="{hair}"/>'
            for d in (-1, 1))
    # drawn at shoulders y 100 and scaled from there; `foot` puts that point below the
    # tile, so the figure is cropped at the chest
    return (f'<g transform="translate({cx} {foot}) scale({s}) translate({-cx} -100)">'
            f'{neck}{torso}{locks}{face(cx, 41, hair, "happy")}</g>')


def long_hair():
    return svg("#EAF0F4", "\n".join([DIM, f'  {lit(front(19, "#5B7DB1", "#2E2622", hair_end=86))}',
                                     f'  {lit(front(83, "#7A9A6B", "#4A3226"), False)}']), wide=True)


def pencil(x0, y, length):
    """A pencil lying along y, its eraser at x0 and its point at x0 + length."""
    h = 9
    tip = 13
    body_end = x0 + length - tip
    return (f'<ellipse cx="{x0 + length / 2}" cy="{y + h / 2 + 1.5}" rx="{length / 2}" ry="1.6" fill="#24211F" opacity=".12"/>' +
            f'<rect x="{x0}" y="{y - h / 2}" width="7" height="{h}" rx="2.5" fill="#E8899A"/>'
            f'<rect x="{x0 + 6}" y="{y - h / 2 - .4}" width="5" height="{h + .8}" fill="#B9B2A6"/>'
            f'<rect x="{x0 + 11}" y="{y - h / 2}" width="{body_end - x0 - 11}" height="{h}" fill="#F2C230"/>'
            f'<rect x="{x0 + 11}" y="{y - .9}" width="{body_end - x0 - 11}" height="1.8" fill="#D9A520"/>'
            f'<path d="M{body_end} {y - h / 2} L{x0 + length} {y} L{body_end} {y + h / 2} Z" fill="#E9C99A"/>'
            f'<path d="M{x0 + length - 4.5} {y - 1.6} L{x0 + length} {y} L{x0 + length - 4.5} {y + 1.6} Z" fill="#3A3A3A"/>')


def two_pencils():
    return svg("#F3EBDD", "\n".join([DIM, f'  {lit(pencil(-6, 36, 108))}', f'  {lit(pencil(-6, 66, 46), False)}']), wide=True)


# ── 高: two sunflowers behind one fence, one tall ──

def sunflower(x, ground_y, top_y):
    stem = f'<path d="M{x} {ground_y} Q{x - 2} {(ground_y + top_y) / 2} {x} {top_y}" stroke="#5E8A3A" stroke-width="3" fill="none"/>'
    leaves = "".join(f'<path d="M{x} {y} q{9 * d} -7 {15 * d} -2 q-{7 * d} 6 -{15 * d} 2 Z" fill="#6E9A45"/>'
                     for y, d in [(ground_y - (ground_y - top_y) * .3, 1), (ground_y - (ground_y - top_y) * .55, -1)])
    petals = "".join(f'<ellipse cx="{x}" cy="{top_y - 9}" rx="2.6" ry="5.2" fill="#F2B824" transform="rotate({i * 30} {x} {top_y})"/>'
                     for i in range(12))
    return f'<g>{stem}{leaves}{petals}<circle cx="{x}" cy="{top_y}" r="6.5" fill="#7A4A22"/><circle cx="{x}" cy="{top_y}" r="4" fill="#5A3416"/></g>'


def tall_sunflower():
    floor, rail_y = 88, 62
    fence = "".join(f'<path d="M{x} {floor} V{rail_y - 4} l2.5 -3 l2.5 3 V{floor} Z" fill="#E7DCC8" stroke="#BFAF94" stroke-width=".6"/>'
                    for x in range(-16, 117, 8))
    fence += "".join(f'<rect x="{-WIDE:g}" y="{y}" width="{100 + 2 * WIDE:g}" height="3" fill="#D6C8AE"/>' for y in (rail_y + 3, floor - 10))
    return svg("#DCEAF2", "\n".join([DIM, f'  {ground(floor, "#B8C98A")}',
                                     f'  {lit(sunflower(30, floor, 20))}', f'  {lit(sunflower(78, floor, 48), False)}',
                                     f'  {fence}']), wide=True)


# ── 弋: an arrow on a cord, the cord's end tied to a stake ──

def corded_arrow():
    """弋 (yì; 說文 橜也: a stake). The bird-hunting 弋射 shot an arrow trailing a cord
    (繳) so the arrow and the bird could be pulled back; here the cord's end is tied
    to a stake in the ground, the arrow flying up at a goose."""
    floor = 86
    sky = "#DCEAF2"
    stake_x = 6
    stake = (f'<path d="M{stake_x - 3.5} {floor - 26} H{stake_x + 3.5} V{floor + 4} L{stake_x} {floor + 10} L{stake_x - 3.5} {floor + 4} Z" fill="#9A6B42"/>'
             f'<path d="M{stake_x - 3.5} {floor - 26} L{stake_x} {floor - 29} L{stake_x + 3.5} {floor - 26} Z" fill="#7A5232"/>'
             f'<path d="M{stake_x - 4} {floor - 20} h8 M{stake_x - 4} {floor - 17.5} h8" stroke="#E9DFC6" stroke-width="1.6"/>')
    ax, ay, ang = 86, 30, -22         # the arrowhead, and the arrow's heading in degrees
    rad = math.radians(ang)
    tx, ty = ax - 26 * math.cos(rad), ay - 26 * math.sin(rad)
    cord = (f'<path d="M{stake_x + 4} {floor - 19} C30 {floor - 4} 40 72 {tx - 4:.1f} {ty + 2:.1f}" '
            f'stroke="#F6F1E6" stroke-width="2.6" fill="none"/>'
            f'<path d="M{stake_x + 4} {floor - 19} C30 {floor - 4} 40 72 {tx - 4:.1f} {ty + 2:.1f}" '
            f'stroke="#7A5232" stroke-width="1.1" fill="none"/>')
    arrow = (f'<g transform="translate({ax} {ay}) rotate({ang})">'
             f'<path d="M-26 0 H-3" stroke="#6B4A2E" stroke-width="1.8"/>'
             f'<path d="M0 0 L-6 -3.2 L-4.5 0 L-6 3.2 Z" fill="#5A5F66"/>'
             f'<path d="M-26 0 l-4 -3.4 h4 l3 3.4 M-26 0 l-4 3.4 h4 l3 -3.4" fill="#C0504D"/></g>')
    goose = ('<g transform="translate(90 18) scale(1.3)" fill="#5A5550">'
             '<path d="M-10 2 Q0 -2 10 1 Q4 4 -6 4 Z"/>'
             '<path d="M-2 1 Q-6 -8 -14 -10 Q-6 -2 -6 2 Z" fill="#6E6862"/>'
             '<path d="M9 1 Q13 -2 16 -1" stroke="#5A5550" stroke-width="1.8" fill="none"/>'
             '<path d="M16 -1 l2.4 .6 l-2.4 .8 Z" fill="#E0A63A"/></g>')
    return svg(sky, "\n".join([f'  {ground(floor, "#B8C98A")}', f'  {cord}', f'  {stake}', f'  {arrow}', f'  {goose}']), wide=True)


# ── 辰: morning, through a window: the sun just up, a rooster crowing, the clock at six ──

def rooster(x, y):
    """A rooster on a post at (x, y), facing left, beak open, crowing."""
    return (f'<g transform="translate({x} {y})">'
            f'<path d="M6 -6 Q16 -20 12 -26 Q20 -18 20 -8 Q14 -14 10 -6 Z" fill="#2F5D4A"/>'
            f'<path d="M7 -8 Q14 -22 18 -18 Q14 -10 10 -5 Z" fill="#3E7A5E"/>'
            f'<ellipse cx="0" cy="-8" rx="10" ry="7.5" fill="#C9623A"/>'
            f'<path d="M-7 -12 Q-10 -22 -6 -26 Q-2 -22 -2 -12 Z" fill="#D9843F"/>'
            f'<circle cx="-6" cy="-26" r="4" fill="#D9843F"/>'
            f'<path d="M-9 -30 l1 -3 l1.6 2 l1.4 -3 l1.4 2.6 l1.6 -2.4 l.4 3.6 Z" fill="#D6362F"/>'
            f'<path d="M-9.8 -26.8 L-14.5 -27.8 L-10 -25.6 Z M-9.8 -25.4 L-14 -23.6 L-9.6 -24.6 Z" fill="#E8B23A"/>'
            f'<path d="M-9 -23.8 q-1 3.4 1 4 q1.4 -1.8 .2 -4 Z" fill="#D6362F"/>'
            f'<circle cx="-7" cy="-27" r=".8" fill="{INK}"/>'
            f'<path d="M-1 -1 V4 M3 -1 V4" stroke="#E0A63A" stroke-width="1.4"/></g>')


def clock(cx, cy, r):
    """An alarm clock showing six o'clock."""
    ticks = "".join(f'<path d="M{cx + (r - 2.2) * math.sin(math.radians(a)):.2f} {cy - (r - 2.2) * math.cos(math.radians(a)):.2f} '
                    f'L{cx + (r - 3.6) * math.sin(math.radians(a)):.2f} {cy - (r - 3.6) * math.cos(math.radians(a)):.2f}" '
                    f'stroke="{INK}" stroke-width="1"/>' for a in range(0, 360, 30))
    return (f'<path d="M{cx - r * .7} {cy + r * .7} l-3 4.5 M{cx + r * .7} {cy + r * .7} l3 4.5" stroke="{INK}" stroke-width="1.8" stroke-linecap="round"/>'
            f'<circle cx="{cx - r * .7:.1f}" cy="{cy - r * .85:.1f}" r="{r * .38:.1f}" fill="#C0504D"/>'
            f'<circle cx="{cx + r * .7:.1f}" cy="{cy - r * .85:.1f}" r="{r * .38:.1f}" fill="#C0504D"/>'
            f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#C0504D"/><circle cx="{cx}" cy="{cy}" r="{r - 1.6}" fill="#FFFBF2"/>{ticks}'
            f'<path d="M{cx} {cy} V{cy - r + 3.6} M{cx} {cy} V{cy + r * .55}" stroke="{INK}" stroke-width="1.4" stroke-linecap="round"/>'
            f'<circle cx="{cx}" cy="{cy}" r="1" fill="{INK}"/>')


def morning_window():
    """辰 as the morning hour (早晨, 時辰): the window frames it so the time is told three
    ways, since a sunrise alone can't be told from a sunset."""
    wx0, wx1, wy0, wy1 = 6, 94, 10, 72          # the window opening
    horizon = 56
    outside = (f'<rect x="{wx0}" y="{wy0}" width="{wx1 - wx0}" height="{wy1 - wy0}" fill="#F7D9B0"/>'
               f'<rect x="{wx0}" y="{wy0}" width="{wx1 - wx0}" height="18" fill="#E9E1D6"/>'
               f'<rect x="{wx0}" y="{wy0 + 18}" width="{wx1 - wx0}" height="12" fill="#F4E2C6"/>'
               f'<circle cx="66" cy="{horizon}" r="13" fill="#F4A43A"/>'
               + "".join(f'<path d="M{66 + 17 * math.cos(math.radians(a)):.1f} {horizon - 17 * math.sin(math.radians(a)):.1f} '
                         f'L{66 + 23 * math.cos(math.radians(a)):.1f} {horizon - 23 * math.sin(math.radians(a)):.1f}" '
                         f'stroke="#F4A43A" stroke-width="2.2" stroke-linecap="round"/>' for a in range(20, 180, 28))
               + f'<path d="M{wx0} {horizon} Q30 {horizon - 5} 50 {horizon - 1} Q76 {horizon + 3} {wx1} {horizon - 4} V{wy1} H{wx0} Z" fill="#9DB46A"/>'
               f'<path d="M{wx0} {horizon + 7} Q40 {horizon + 3} {wx1} {horizon + 8} V{wy1} H{wx0} Z" fill="#87A257"/>'
               # a fence post with the rooster on it
               f'<rect x="32" y="{horizon - 4}" width="5" height="{wy1 - horizon + 4}" fill="#8C6A44"/>'
               + rooster(34.5, horizon - 4)
               + "".join(f'<path d="M{17 - 3.4 * i} {horizon - 35 - 3 * i} q-{3 + 2 * i} {4 + 2 * i} 0 {8 + 4 * i}" '
                         f'stroke="#B9563A" stroke-width="1.4" fill="none" stroke-linecap="round"/>' for i in range(3)))
    clip = f'<defs><clipPath id="win"><rect x="{wx0}" y="{wy0}" width="{wx1 - wx0}" height="{wy1 - wy0}"/></clipPath></defs>'
    frame = (f'<rect x="{wx0 - 3}" y="{wy0 - 3}" width="{wx1 - wx0 + 6}" height="{wy1 - wy0 + 6}" fill="none" stroke="#FFFFFF" stroke-width="4"/>'
             f'<path d="M50 {wy0} V{wy1}" stroke="#FFFFFF" stroke-width="2.6"/>'
             f'<rect x="{wx0 - 9}" y="{wy1 + 3}" width="{wx1 - wx0 + 18}" height="5" fill="#E3D6C0"/>')
    return svg("#C9D3DC", "\n".join([clip, f'  <g clip-path="url(#win)">{outside}</g>', f'  {frame}',
                                     f'  {clock(82, wy1 - 6.6, 8.5)}']), wide=True)


# ── 鬯: fragrant wine on the ancestral altar ──

def jue(cx, base):
    """A bronze 爵 wine cup: a deep cup on three legs, a long pouring spout to the left,
    a short tail to the right, two capped posts at the rim, a handle."""
    top = base - 42
    return (f'<g>'
            f'<path d="M{cx - 9} {base - 18} L{cx - 13} {base} M{cx + 9} {base - 18} L{cx + 13} {base} M{cx} {base - 18} V{base - 1}" '
            f'stroke="{BRONZE_D}" stroke-width="2.6" stroke-linecap="round"/>'
            f'<path d="M{cx + 10} {top + 12} q8 2 7 12 q-1 6 -7 6" stroke="{BRONZE_D}" stroke-width="2.6" fill="none"/>'
            f'<path d="M{cx - 11} {top + 6} H{cx + 11} V{base - 22} Q{cx + 11} {base - 16} {cx} {base - 16} Q{cx - 11} {base - 16} {cx - 11} {base - 22} Z" fill="{BRONZE}"/>'
            f'<path d="M{cx - 11} {top + 6} L{cx - 30} {top} L{cx - 28} {top + 4} L{cx - 11} {top + 12} Z" fill="{BRONZE}"/>'
            f'<path d="M{cx + 11} {top + 6} L{cx + 20} {top + 1} L{cx + 19} {top + 4} L{cx + 11} {top + 10} Z" fill="{BRONZE}"/>'
            f'<path d="M{cx - 11} {top + 15} H{cx + 11} M{cx - 11} {top + 22} H{cx + 11}" stroke="{BRONZE_D}" stroke-width="1.4"/>'
            f'<path d="M{cx - 6} {top + 18.5} h2 m3 0 h2 m3 0 h2" stroke="#A9C9B4" stroke-width="1.2"/>'
            f'<path d="M{cx - 9} {top + 6} V{top - 3} M{cx - 3} {top + 6} V{top - 3}" stroke="{BRONZE_D}" stroke-width="1.8"/>'
            f'<ellipse cx="{cx - 9}" cy="{top - 4}" rx="2.6" ry="2" fill="{BRONZE}"/><ellipse cx="{cx - 3}" cy="{top - 4}" rx="2.6" ry="2" fill="{BRONZE}"/>'
            f'<path d="M{cx - 10} {top + 7} H{cx + 10}" stroke="#7A3E2E" stroke-width="1.6"/>'
            f'</g>')


def altar_wine():
    """鬯 (chàng; 說文 以秬釀𩰪艸，芬芳攸服，以降神也: black millet brewed with a fragrant
    herb, its scent offered to bring the spirits down). A lacquered altar table with the
    wine in a bronze 爵 at the centre, its fragrance rising; the ancestral tablet,
    candles and a fruit offering muted behind and around it."""
    floor = 92
    wall = "#EFE4D2"
    jx = 40                           # the 爵's centre
    tx0, tx1, ty = -8, 108, 70          # the altar's top
    table = (f'<rect x="{tx0}" y="{ty}" width="{tx1 - tx0}" height="6" fill="#8B2E24"/>'
             f'<rect x="{tx0 + 3}" y="{ty + 6}" width="{tx1 - tx0 - 6}" height="5" fill="#6E231C"/>'
             f'<path d="M{tx0 + 6} {ty + 11} V{floor} M{tx1 - 6} {ty + 11} V{floor}" stroke="#6E231C" stroke-width="4"/>'
             f'<path d="M{tx0 + 14} {ty + 8.5} H{tx1 - 14}" stroke="#D9A34A" stroke-width=".8"/>')
    tablet = (f'<rect x="66" y="16" width="18" height="48" rx="2" fill="#5A2A22"/>'
              f'<rect x="69" y="20" width="12" height="40" fill="#7A3A2E"/>'
              f'<path d="M75 24 V56" stroke="#C9A24A" stroke-width="1.6" stroke-dasharray="3 2.4"/>'
              f'<rect x="62" y="{ty - 6}" width="26" height="6" rx="1" fill="#5A2A22"/>')
    candles = "".join(f'<rect x="{x - 2.4}" y="{ty - 22}" width="4.8" height="20" fill="#C9302C"/>'
                      f'<rect x="{x - 4}" y="{ty - 3}" width="8" height="3" fill="#B8913A"/>'
                      f'<path d="M{x} {ty - 22} q-2.4 -4 0 -7.4 q2.4 3.4 0 7.4 Z" fill="#F4B942"/>' for x in (2, 100))
    fruit = (f'<ellipse cx="14" cy="{ty - 1}" rx="10" ry="2" fill="#E6DCCB"/>'
             f'<circle cx="10" cy="{ty - 5.6}" r="4.4" fill="#E08A3A"/><circle cx="18" cy="{ty - 5.6}" r="4.4" fill="#E08A3A"/>'
             f'<circle cx="14" cy="{ty - 11.8}" r="4.4" fill="#E9963F"/>')
    back = f'<g filter="url(#dim)">{tablet}{candles}{fruit}</g>'
    scent = "".join(f'<path d="M{x} {ty - 46} q-3 -5 0 -10 q3 -5 0 -10" stroke="#C9657A" stroke-width="1.6" fill="none" '
                    f'stroke-linecap="round" opacity=".85"/>' for x in (jx + 1, jx + 6))
    return svg(wall, "\n".join([DIM, f'  {ground(floor, "#C9B39A")}', f'  {back}', f'  {table}',
                                f'  {jue(jx, ty)}', f'  {scent}']), wide=True)


def sunrise_field():
    """The built-in `morning` clip (sun on the horizon over a ploughed field, a tent),
    redrawn with the dawn in it: a warm band low in the sky, rays, mist on the field,
    and birds heading out. It replaces the built-in clip under its own key: generated
    clips share one folder across worktrees, so redrawing a built-in under the built-in's
    key gets overwritten by the next session's build (worktree-clip-isolation on the board)."""
    hz = 58
    sky = (f'<rect x="0" y="0" width="100" height="{hz}" fill="#F3D3C2"/>'
           f'<rect x="0" y="{hz - 30}" width="100" height="30" fill="#F8DDB4"/>'
           f'<rect x="0" y="{hz - 14}" width="100" height="14" fill="#FBE6B8"/>')
    glow = f'<circle cx="50" cy="{hz}" r="27" fill="#FCEBC0"/>'
    rays = "".join(f'<path d="M{50 + 23 * math.cos(math.radians(a)):.1f} {hz - 23 * math.sin(math.radians(a)):.1f} '
                   f'L{50 + 33 * math.cos(math.radians(a)):.1f} {hz - 33 * math.sin(math.radians(a)):.1f}" '
                   f'stroke="#F2A93A" stroke-width="2.4" stroke-linecap="round"/>' for a in range(10, 180, 20))
    birds = "".join(f'<path d="M{x - 3.2} {y - 1.4} Q{x - 1.4} {y - 2} {x} {y} Q{x + 1.4} {y - 2} {x + 3.2} {y - 1.4}" '
                    f'stroke="#5A4A44" stroke-width="1.1" fill="none" stroke-linecap="round"/>'
                    for x, y in [(18, 18), (26, 13), (31, 21)])
    field = (f'<rect x="0" y="{hz}" width="100" height="{100 - hz}" fill="#8DAA5B"/>'
             '<g fill="none" stroke="#6E8A43" stroke-width="3"><path d="M50 60 L8 100"/><path d="M50 60 L32 100"/>'
             '<path d="M50 60 L68 100"/><path d="M50 60 L92 100"/></g>'
             f'<rect x="0" y="{hz}" width="100" height="5" fill="#F6EEDC" opacity=".55"/>')
    tent = ('<path d="M68 92 Q80 72 92 92 Z" fill="#EDE5D6"/>'
            '<path d="M80 92 V78 M74 92 L77 80 M86 92 L83 80" stroke="#B9AE98" stroke-width="1.5"/>')
    return svg("#F9DDB8", "\n".join([f'  {sky}', f'  {glow}', f'  {rays}', f'  <circle cx="50" cy="{hz}" r="18" fill="#F5B942"/>',
                                     f'  {birds}', f'  {field}', f'  {tent}']))




# ── 幺: tiny ──

def twist(x, y, s, w=1.6):
    """A short twist of silk, two strands wound round each other, hanging from (x, y)."""
    a = "q-2 1.5 0 3 q2 1.5 0 3 " * 2
    b = "q2 1.5 0 3 q-2 1.5 0 3 " * 2
    return (f'<g transform="translate({x} {y}) scale({s})" fill="none" stroke-width="{w}" stroke-linecap="round">'
            f'<path d="M0 0 {a}" stroke="#C0504D"/><path d="M0 0 {b}" stroke="#E07B6A"/></g>')


def finger(tx, ty, angle, length, w, nail=True):
    """A finger or thumb whose tip is at (tx, ty), running back along `angle` (degrees)."""
    n = (f'<rect x="2.5" y="{-w / 2 + 1.6}" width="{w * .62:.1f}" height="{w * .36:.1f}" rx="{w * .18:.1f}" fill="#F1CFB4"/>'
         if nail else "")
    return (f'<g transform="translate({tx} {ty}) rotate({angle})">'
            f'<rect x="0" y="{-w / 2}" width="{length}" height="{w}" rx="{w / 2}" fill="{SKIN}"/>'
            f'<path d="M{w * .9:.1f} {w / 2 - .2} H{length}" stroke="{SKIN_D}" stroke-width="1" opacity=".5"/>{n}</g>')


def tiny_magnified():
    """幺 (說文 小也, 象子初生之形; the oldest form is a small twist of silk, half of 糸):
    finger and thumb pinch a twist of thread too small to see; a magnifying glass shows it."""
    px, py = 31, 46                     # the pinch
    lx, ly, lr = 66, 66, 21             # the lens
    hand = finger(px + 1.2, py - 1.4, -38, 90, 15) + finger(px - 1.4, py + 1.2, 128, 70, 17)
    cone = (f'<path d="M{px} {py + 3} L{lx - lr * .86:.1f} {ly - lr * .5:.1f} M{px} {py + 3} L{lx - lr * .3:.1f} {ly + lr * .95:.1f}" '
            f'stroke="#7A8CA0" stroke-width=".6" stroke-dasharray="1.6 1.6"/>')
    lens = (f'<path d="M{lx + lr * .68:.1f} {ly + lr * .68:.1f} L{lx + lr * 1.5:.1f} {ly + lr * 1.5:.1f}" stroke="#3A3A3A" stroke-width="7" stroke-linecap="round"/>'
            f'<circle cx="{lx}" cy="{ly}" r="{lr}" fill="#FBFDFF"/>'
            f'{twist(lx, ly - 12, 2, 1.1)}'
            f'<circle cx="{lx}" cy="{ly}" r="{lr}" fill="#BFD9EE" opacity=".18"/>'
            f'<circle cx="{lx}" cy="{ly}" r="{lr}" fill="none" stroke="#4A4A4A" stroke-width="3"/>'
            f'<path d="M{lx - lr * .62:.1f} {ly - lr * .3:.1f} A{lr * .7:.1f} {lr * .7:.1f} 0 0 1 {lx - lr * .2:.1f} {ly - lr * .66:.1f}" '
            f'stroke="#FFFFFF" stroke-width="1.6" fill="none" stroke-linecap="round"/>')
    return svg("#EAF2FA", "\n".join([f'  {cone}', f'  {twist(px + 1.6, py + .6, .5, 1.6)}', f'  {hand}', f'  {lens}']))


# ── 車: a chariot seen from above, turned to match the glyph ──

def chariot_top():
    """車 (說文 輿輪之總名: the box and wheels together). The oracle-bone 車 is a chariot
    seen from above; the modern glyph keeps it turned so the axle runs down the middle
    (丨), a wheel edge-on at each end (the top and bottom 一) and the box between them
    (日). Drawn that way: the box's floor is cut away so the axle and the pole under it
    show, the pole and yoke run off to the left (the way it travels), and the ruts
    trail behind the wheels (軌). The glyph sits beside it in the same orientation."""
    wood, wood_d, floor_c = "#A87648", "#7A5232", "#D9B98C"
    ax = 44                                  # the axle's x; the chariot faces left
    w0, w1 = 15, 85                          # the wheels' centre lines (y)
    ground = f'<rect x="{-WIDE:g}" y="0" width="{100 + 2 * WIDE:g}" height="100" fill="#E8DAC0"/>'
    ruts = "".join(f'<path d="M{ax + 24} {y} H{100 + WIDE:g}" stroke="#D6C09C" stroke-width="4" stroke-linecap="round"/>'
                   for y in (w0, w1))
    pole = (f'<path d="M{ax} 50 H-2" stroke="{wood_d}" stroke-width="3.2" stroke-linecap="round"/>'
            f'<path d="M-2 33 V67" stroke="{wood_d}" stroke-width="3.6" stroke-linecap="round"/>')
    axle = f'<path d="M{ax} {w0 - 8} V{w1 + 8}" stroke="{wood_d}" stroke-width="3.6"/>'
    caps = "".join(f'<rect x="{ax - 2.6}" y="{y}" width="5.2" height="4.4" rx="1" fill="{BRONZE}"/>'
                   for y in (w0 - 10, w1 + 5.6))     # the bronze axle caps (軎), outside the hubs
    wheels = "".join(f'<rect x="{ax - 19}" y="{y - 3}" width="38" height="6" rx="3" fill="{wood_d}"/>'
                     f'<rect x="{ax - 17}" y="{y - 1.6}" width="34" height="3.2" rx="1.6" fill="{wood}"/>'
                     f'<rect x="{ax - 4.5}" y="{y - 5.5}" width="9" height="11" rx="2.4" fill="{wood_d}"/>'
                     for y in (w0, w1))
    bx0, bx1, by0, by1 = ax - 13, ax + 13, 31, 69      # the box: wider across the axle than deep
    box = (f'<rect x="{bx0}" y="{by0}" width="{bx1 - bx0}" height="{by1 - by0}" rx="2" fill="{floor_c}" opacity=".8"/>'
           f'<rect x="{bx0}" y="{by0}" width="{bx1 - bx0}" height="{by1 - by0}" rx="2" fill="none" stroke="{wood}" stroke-width="3.4"/>'
           f'<path d="M{bx1} {by0 + 9} V{by1 - 9}" stroke="{floor_c}" stroke-width="3.6"/>')   # the opening at the back
    under = (f'<path d="M{ax} {by0 + 2} V{by1 - 2}" stroke="{wood_d}" stroke-width="2.6" opacity=".45"/>'
             f'<path d="M{bx0 + 2} 50 H{bx1 - 2}" stroke="{wood_d}" stroke-width="2.2" opacity=".45"/>')
    glyph = text("車", "song", 94, 50, 40)
    return svg("#E8DAC0", "\n".join([f'  {ground}', f'  {ruts}', f'  {pole}', f'  {axle}', f'  {wheels}', f'  {caps}',
                                     f'  {box}', f'  {under}', f'  {glyph}']), wide=True)


# Redraws of built-in clips get keys of their own (see sunrise_field); the built-in
# entries drop out here and their files are left for the other worktrees.
for _k in ("morning", "tiny"):
    CLIPS.pop(_k, None)


# 大 and 小 have no lead: the dogs sit among the photos at one size, so the page shows
# several big (or small) things at once and the shared bigness is what you see.
CLIPS.update({
    "big/dogs": two_dogs("big"),
    "small/dogs": two_dogs("small"),
    "compare/back-to-back": back_to_back(),
    "long/hair": long_hair(),
    "long/pencils": two_pencils(),
    "tall/sunflowers": tall_sunflower(),
    "shoot/corded-arrow": corded_arrow(),
    "morning/window": morning_window(),
    "sacrificial-wine/altar": altar_wine(),
    "morning/sunrise": sunrise_field(),
    "tiny/magnified": tiny_magnified(),
    "cart/chariot-top": chariot_top(),
})

CAPTIONS.update({
    "big/dogs": {"cn": "两只狗，一只大，一只小：左边的是大狗", "jp": "犬が二匹、大きい犬と小さい犬：左が大きい犬",
                 "en": "two dogs, one big, one small: the big dog (大狗) on the left"},
    "small/dogs": {"cn": "两只狗，一只大，一只小：右边的是小狗", "jp": "犬が二匹、大きい犬と小さい犬：右が小さい犬",
                   "en": "two dogs, one big, one small: the small dog (小狗) on the right"},
    "compare/back-to-back": {"cn": "两个孩子背靠背比身高：左边的孩子比右边的高",
                             "jp": "背比べ：背中合わせに立つと、左の子のほうが背が高い",
                             "en": "comparing heights back to back (比身高; JP 背比べ): the left child is taller (比 also means “than”)"},
    "long/hair": {"cn": "左边的女孩是长头发，右边的是短头发；“长”的古字形就是一个长头发的人",
                  "jp": "左の女の子は髪が長く、右の子は短い。「長」の古い字形は髪の長い人",
                  "en": "long hair (长头发) on the left, short on the right; the oldest form of 長 is a person with long hair"},
    "long/pencils": {"cn": "一支长铅笔，一支短铅笔", "jp": "長い鉛筆と短い鉛筆", "en": "a long pencil and a short one"},
    "tall/sunflowers": {"cn": "左边的向日葵很高，比篱笆高多了", "jp": "左のヒマワリは背が高く、垣根よりずっと高い",
                        "en": "the sunflower on the left is tall (高), far taller than the fence"},
    "shoot/corded-arrow": {"cn": "弋射：用系着丝绳（缴）的箭射飞鸟；《说文》：“弋，橜也”，就是木桩",
                           "jp": "弋射（よくしゃ）：糸をつけた矢で飛ぶ鳥を射る。『説文』では「弋」は杭",
                           "en": "弋射: shooting a flying bird with an arrow on a cord (繳); 說文 glosses 弋 as a stake"},
    "morning/window": {"cn": "早上六点，太阳刚出来，公鸡在打鸣；早晨的“晨”，上面是日，下面是辰",
                       "jp": "朝六時、日が昇り、ニワトリが鳴く。「晨」（あさ）は日の下に辰",
                       "en": "six in the morning: the sun just up, the rooster crowing; 晨, morning, is 日 over 辰"},
    "sacrificial-wine/altar": {"cn": "祭桌上，青铜爵里盛着香酒：“鬯”是祭祀用的香酒（《说文》：芬芳攸服，以降神也）",
                               "jp": "祭壇の青銅の爵に香りのよい酒：「鬯」は神を降ろすために供える香酒",
                               "en": "scented wine in a bronze jue on the ancestral altar: 鬯 is the fragrant millet wine offered to bring the spirits down (說文)"},
})

CAPTIONS.update({
    "tiny/magnified": {"cn": "一小股丝线，小得要用放大镜才看得清；“幺”就是小", "jp": "虫眼鏡でやっと見える小さな糸より：「幺」は小さい",
                       "en": "a twist of thread so small you need a magnifying glass: 幺 means tiny"},
    "cart/chariot-top": {"cn": "从上往下看一辆古代马车：中间竖着的是车轴，两头是车轮，当中方的是车厢——“車”字就是这么画的",
                         "jp": "上から見た古代の馬車：真ん中を貫く車軸、両端の車輪、中央の四角い車箱。「車」の字はこの形",
                         "en": "an ancient chariot seen from above: the axle down the middle, a wheel at each end, the box between; 車 is drawn just this way"},
})

LEADS |= {"tiny/magnified", "compare/back-to-back", "long/hair", "tall/sunflowers",
          "shoot/corded-arrow", "morning/window", "sacrificial-wine/altar", "cart/chariot-top"}

# ruff: noqa: F821  -- runs inside clips.py's namespace (svg, text, face, person, INK, SKIN, CLIPS, CAPTIONS ...)
# The cup contrast set (board item cup-contrast-set): one cup and one bottle, drawn side on
# so the water line is the only thing that changes between full and empty, and a diner
# who is 满意 or 不满意 with the same meal. Photos carry the variety; these carry the contrast.

GLASS, GLASS_D, WATER, WATER_D = "#EEF5F8", "#9DB4C0", "#8FC4E8", "#5E9CC8"
TABLE, TABLE_D = "#C99A6B", "#A87A4E"
BG_CUP, BG_MEAL = "#E6EEF2", "#F3E7D3"


def bz_table(y=80):
    return (f'<rect x="4" y="{y}" width="92" height="5" rx="2" fill="{TABLE}"/>'
            f'<rect x="8" y="{y + 5}" width="84" height="11" fill="{TABLE_D}"/>')


def bz_cup(level, crack=False):
    """A tumbler standing on the table, side on. `level` 0-1 is the water line: 1 is to the
    brim, with the surface domed a little above it; 0 is empty, with one drop left."""
    top, bot, lt, rt, lb, rb = 26, 80, 30, 70, 35, 65
    body = f"M{lt} {top} L{lb} {bot} H{rb} L{rt} {top} Z"
    out = [f'<path d="{body}" fill="{GLASS}" stroke="{GLASS_D}" stroke-width="1.6" stroke-linejoin="round"/>']
    if level > 0:
        y = bot - (bot - top - 2) * level
        # the glass's edge at height y
        xl = lb - (lb - lt) * (bot - y) / (bot - top)
        xr = rb + (rt - rb) * (bot - y) / (bot - top)
        dome = f" Q50 {y - 2.4:.1f} {xl + .8:.1f} {y:.1f}" if level >= 1 else ""
        out.append(f'<path d="M{xl + .8:.1f} {y:.1f} L{lb + .8} {bot - .8} H{rb - .8} L{xr - .8:.1f} {y:.1f}'
                   f'{dome} Z" fill="{WATER}" opacity=".85"/>')
        out.append(f'<ellipse cx="50" cy="{y:.1f}" rx="{(xr - xl) / 2 - 1:.1f}" ry="1.6" fill="{WATER_D}" opacity=".55"/>')
    else:
        out.append(f'<ellipse cx="50" cy="{bot - 2}" rx="4" ry="1" fill="{WATER}" opacity=".7"/>')
    out.append(f'<path d="M{lt + 4} {top + 6} L{lb + 3} {bot - 8}" stroke="#FFFFFF" stroke-width="2" stroke-linecap="round" opacity=".8"/>')
    if crack:
        out.append(f'<path d="M63 {top} L59 35 L63 42 L57 50 L60 58" fill="none" stroke="{INK}" '
                   'stroke-width="1.3" stroke-linejoin="round" stroke-linecap="round"/>'
                   f'<path d="M63 42 L66 45" stroke="{INK}" stroke-width="1" stroke-linecap="round"/>')
        # a drip from the crack, and a small puddle
        out.append(f'<path d="M59.5 58 Q61 63 60 66" fill="none" stroke="{WATER_D}" stroke-width="1.4" stroke-linecap="round"/>'
                   f'<ellipse cx="66" cy="{bot - .4}" rx="8" ry="1.4" fill="{WATER}" opacity=".8"/>')
    return "".join(out)


def bz_bottle(level):
    """A bottle, side on: body, shoulder, neck and cap. `level` as bz_cup's."""
    top, bot, bl, br = 40, 80, 38, 62
    body = (f"M{bl} {bot - 3} Q{bl} {bot} {bl + 3} {bot} H{br - 3} Q{br} {bot} {br} {bot - 3} V{top} "
            f"Q{br} 33 54 30 V20 H46 V30 Q{bl} 33 {bl} {top} Z")
    out = [f'<path d="{body}" fill="{GLASS}" stroke="{GLASS_D}" stroke-width="1.6" stroke-linejoin="round"/>']
    if level > 0:
        # full only (the set has no half-full bottle): the water fills the bottle to the neck
        out.append(f'<path d="{body}" fill="{WATER}" opacity=".85" transform="translate(50 {bot}) scale(.94 .97) translate(-50 -{bot})"/>'
                   f'<ellipse cx="50" cy="22.5" rx="3.2" ry=".9" fill="{WATER_D}" opacity=".6"/>')
    else:
        out.append(f'<ellipse cx="50" cy="{bot - 2}" rx="4" ry="1" fill="{WATER}" opacity=".7"/>')
    out.append(f'<rect x="45" y="15" width="10" height="6" rx="1.2" fill="#3F7FB5"/>'
               f'<path d="M{bl + 4} {top + 2} V{bot - 8}" stroke="#FFFFFF" stroke-width="2" stroke-linecap="round" opacity=".8"/>')
    return "".join(out)


def bz_thumb(cx, cy, up=True):
    """A fist with the thumb up (or down, turned over)."""
    g = (f'<rect x="-5" y="-3" width="10" height="9" rx="3" fill="{SKIN}" stroke="{SKIN_D}" stroke-width=".6"/>'
         f'<rect x="-2.2" y="-10" width="4.4" height="9" rx="2.2" fill="{SKIN}" stroke="{SKIN_D}" stroke-width=".6"/>'
         f'<path d="M-5 0 H3 M-5 3 H3" stroke="{SKIN_D}" stroke-width=".5"/>')
    return f'<g transform="translate({cx} {cy}) scale(1.7) rotate({0 if up else 180})">{g}</g>'


def bz_bowl(cx, y, food):
    """A rice bowl on the table: heaped with food, or scraped clean with the chopsticks laid across."""
    out = [f'<path d="M{cx - 13} {y - 8} Q{cx - 12} {y} {cx - 5} {y} H{cx + 5} Q{cx + 12} {y} {cx + 13} {y - 8} Z" fill="#FFFFFF" stroke="#B9B2A6" stroke-width=".8"/>'
           f'<path d="M{cx - 12.6} {y - 5} H{cx + 12.6}" stroke="#4A7FB5" stroke-width="1.2"/>']
    if food:
        out.insert(0, f'<ellipse cx="{cx}" cy="{y - 8}" rx="12.6" ry="5" fill="#F4EBD9"/>'
                      f'<circle cx="{cx - 4}" cy="{y - 10}" r="2.2" fill="#C8643C"/><circle cx="{cx + 3}" cy="{y - 11}" r="2" fill="#6E9E4A"/>'
                      f'<circle cx="{cx + 6}" cy="{y - 9}" r="1.8" fill="#C8643C"/>')
    else:
        out.append(f'<path d="M{cx - 16} {y - 10.5} L{cx + 16} {y - 7.5} M{cx - 16} {y - 8.5} L{cx + 16} {y - 6}" '
                   'stroke="#8C5A32" stroke-width="1.1" stroke-linecap="round"/>')
    return "".join(out)


def bz_pair(level):
    """满 / 空 on their own: the cup and the bottle side by side, in the same state, so the
    state is what the two have in common."""
    def at(x, g):
        return f'<g transform="translate({x} 80) scale(.85) translate(-50 -80)">{g}</g>'
    return svg(BG_CUP, "  " + bz_table() + "\n  " + at(31, bz_cup(level)) + "\n  " + at(69, bz_bottle(level)))


def bz_meal(happy):
    """满意 / 不满意: the same diner at the same table. Satisfied: the bowl eaten clean, a
    smile, thumbs up. Not satisfied: the bowl hardly touched, pushed aside, cross, thumb down."""
    if happy:
        parts = [person(44, "happy"), bz_table(72), bz_bowl(48, 72, food=False),
                 f'<path d="M56 66 Q66 60 70 44" fill="none" stroke="{HIM}" stroke-width="5" stroke-linecap="round"/>',
                 bz_thumb(71, 36, up=True)]
    else:
        parts = [person(44, "cross"), bz_table(72), bz_bowl(74, 72, food=True),
                 f'<path d="M32 66 Q22 60 19 48" fill="none" stroke="{HIM}" stroke-width="5" stroke-linecap="round"/>',
                 bz_thumb(18, 40, up=False)]
    return svg(BG_MEAL, "\n".join(f"  {p}" for p in parts))


CLIPS.update({
    "cup-full/side": svg(BG_CUP, "  " + bz_table() + "\n  " + bz_cup(1)),
    "cup-empty/side": svg(BG_CUP, "  " + bz_table() + "\n  " + bz_cup(0)),
    "cup-broken/crack": svg(BG_CUP, "  " + bz_table() + "\n  " + bz_cup(.6, crack=True)),
    "bottle-full/side": svg(BG_CUP, "  " + bz_table() + "\n  " + bz_bottle(1)),
    "bottle-empty/side": svg(BG_CUP, "  " + bz_table() + "\n  " + bz_bottle(0)),
    "full/pair": bz_pair(1),
    "empty/pair": bz_pair(0),
    "satisfied/meal": bz_meal(True),
    "dissatisfied/meal": bz_meal(False),
})
CAPTIONS.update({
    "cup-full/side": {"cn": "杯子满了", "jp": "コップがいっぱいだ", "en": "the cup is full"},
    "cup-empty/side": {"cn": "杯子空了", "jp": "コップが空だ", "en": "the cup is empty"},
    "cup-broken/crack": {"cn": "杯子破了，水流出来了", "jp": "コップが割れて、水が漏れている", "en": "the cup is cracked and leaking"},
    "bottle-full/side": {"cn": "瓶子满了", "jp": "瓶がいっぱいだ", "en": "the bottle is full"},
    "bottle-empty/side": {"cn": "瓶子空了", "jp": "瓶が空だ", "en": "the bottle is empty"},
    "full/pair": {"cn": "杯子和瓶子都满了", "jp": "コップも瓶もいっぱいだ", "en": "the cup and the bottle are both full"},
    "empty/pair": {"cn": "杯子和瓶子都空了", "jp": "コップも瓶も空だ", "en": "the cup and the bottle are both empty"},
    "satisfied/meal": {"cn": "他吃得很满意", "jp": "彼は食事に満足している", "en": "he's satisfied with the meal"},
    "dissatisfied/meal": {"cn": "他对这个菜不满意", "jp": "彼はこの料理に不満だ", "en": "he isn't satisfied with this dish"},
})

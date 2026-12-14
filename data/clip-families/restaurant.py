# ruff: noqa: F821  -- runs in data/clips.py's namespace (svg, DIM, INK, SKIN, person, seat, diner_table,
# mini_dish, text … come from there)
# The 包房 homework's restaurant (/bao-fang/): the loud main hall and the quiet private room
# (one couple, two settings), a private room's minimum spend, and rooms in three sizes.
#
# Helpers carry an rs_ prefix so they never shadow another family's.

import math


def rs_couple():
    """The same two diners at one table, seen from the side, in the middle of the clip."""
    return (f'<g transform="translate(0 -8)">{person(34, "happy", s=.55)}{person(66, "happy", she=True, s=.55)}</g>'
            f'{seat(34)}{seat(66)}{diner_table(22, 78)}'
            '<path d="M44 65 h12 q-1 -4.6 -6 -4.6 q-5 0 -6 4.6 Z" fill="#FFFFFF" stroke="#C9C5BF" stroke-width=".6"/>')


def rs_crowd_head(cx, cy, top, hair, talking):
    """A small diner in the back of the hall: shoulders and a head, mouth open if talking."""
    mouth = (f'<ellipse cx="{cx}" cy="{cy + 2.6}" rx="1.3" ry="1" fill="#7A2E2E"/>' if talking
             else f'<path d="M{cx - 1.2} {cy + 2.6} H{cx + 1.2}" stroke="{INK}" stroke-width=".6"/>')
    return (f'<path d="M{cx - 6} {cy + 16} Q{cx - 6} {cy + 6} {cx} {cy + 6} Q{cx + 6} {cy + 6} {cx + 6} {cy + 16} Z" fill="{top}"/>'
            f'<circle cx="{cx}" cy="{cy}" r="4.4" fill="{SKIN}"/><path d="M{cx - 4.4} {cy - .6} Q{cx} {cy - 6.6} {cx + 4.4} {cy - .6} Z" fill="{hair}"/>'
            f'{mouth}')


def rs_noise(cx, cy, s=1):
    """Sound: three arcs and a zigzag, coming off a talker."""
    return (f'<g transform="translate({cx} {cy}) scale({s})" fill="none" stroke="#C0392B" stroke-width="1.2" stroke-linecap="round">'
            '<path d="M0 -3 q2 3 0 6"/><path d="M3 -5 q3.6 5 0 10"/><path d="M-2 -8 l2 -2 1 2 2 -2"/></g>')


def rs_hands_on_ears(cx, cy):
    """Hands over both ears, for the woman at the table in the loud hall."""
    return (f'<ellipse cx="{cx - 5}" cy="{cy}" rx="1.9" ry="2.6" fill="{SKIN}" stroke="#C98B62" stroke-width=".5"/>'
            f'<ellipse cx="{cx + 5}" cy="{cy}" rx="1.9" ry="2.6" fill="{SKIN}" stroke="#C98B62" stroke-width=".5"/>'
            f'<path d="M{cx - 7} {cy + 2} L{cx - 9} {cy + 9} M{cx + 7} {cy + 2} L{cx + 9} {cy + 9}" stroke="{HER}" stroke-width="2.6" stroke-linecap="round"/>')


def loud_hall():
    """吵 / 噪音: the main hall (大厅), full; everyone behind is talking at once and the
    woman at the front table holds her ears."""
    crowd = []
    tops = ["#4A6FA5", "#6B8E4E", "#B5473A", "#7D5BA6", "#D9A55B", "#3A7CA5", "#8C5A3A"]
    for i, cx in enumerate(range(8, 100, 14)):
        talking = i % 3 != 1
        crowd.append(rs_crowd_head(cx, 24 + (i % 2) * 5, tops[i % len(tops)], "#2A2320", talking))
        if talking:
            crowd.append(rs_noise(cx + 7, 20 + (i % 2) * 5, .8))
    back_tables = "".join(f'<rect x="{x}" y="44" width="22" height="2.6" rx="1" fill="#8C5A3A"/>' for x in (2, 39, 76))
    # the couple, with her hands over her ears and her mouth turned down
    couple = (f'<g transform="translate(0 -8)">{person(34, "cross", s=.55)}{person(66, "sorry", she=True, s=.55)}</g>'
              f'{rs_hands_on_ears(66, 57.5)}{seat(34)}{seat(66)}{diner_table(22, 78)}'
              '<path d="M44 65 h12 q-1 -4.6 -6 -4.6 q-5 0 -6 4.6 Z" fill="#FFFFFF" stroke="#C9C5BF" stroke-width=".6"/>'
              f'{rs_noise(43, 47, 1.1)}')
    return svg("#F6E3C8", "\n".join(['  <rect x="0" y="84" width="100" height="16" fill="#C9A77C"/>',
                                     f'  {"".join(crowd)}{back_tables}', f'  {couple}']))


def quiet_room():
    """安静: the same two at a table in a private room (包房): walls and a shut door,
    a picture on the wall, no one else."""
    walls = ('<rect x="0" y="0" width="100" height="84" fill="#EADBC4"/>'
             '<rect x="80" y="14" width="18" height="70" rx="1" fill="#8C5A3A"/><rect x="82" y="16" width="14" height="66" fill="#A8774A"/>'
             '<circle cx="85" cy="50" r="1.2" fill="#E0A63A"/>'
             '<rect x="36" y="14" width="28" height="18" fill="#FBF6E8" stroke="#8C5A3A" stroke-width="1.4"/>'
             '<path d="M39 29 l7 -8 5 5 4 -3 6 6 Z" fill="#8FA88A"/><circle cx="56" cy="19" r="2" fill="#E0A63A"/>'
             '<path d="M8 40 q4 -10 8 0 v6 h-8 Z" fill="#F6E7C8" stroke="#D9C29A" stroke-width=".6"/>'
             '<path d="M12 46 v6" stroke="#8C5A3A" stroke-width="1"/>')
    return svg("#EADBC4", "\n".join([f'  {walls}', '  <rect x="0" y="84" width="100" height="16" fill="#9C3B30"/>',
                                     f'  {rs_couple()}']))


def min_spend():
    """最低消费: the room's door with its floor price, 800, and the bill climbing toward
    it: the dishes ordered so far (500) and the dashed stretch still to go."""
    door = ('<rect x="8" y="24" width="26" height="60" rx="1" fill="#8C5A3A"/><rect x="10.5" y="26.5" width="21" height="55" fill="#A8774A"/>'
            '<circle cx="28" cy="56" r="1.3" fill="#E0A63A"/>'
            '<rect x="11" y="10" width="20" height="10" rx="1.6" fill="#FBF6E8" stroke="#8E2A2A" stroke-width="1"/>')
    tag = text("≥800", "hei", 21, 15.4, 6, "#8E2A2A")
    base, per = 84, 9        # one plate per 100 yuan, 9 units tall
    target = base - 8 * per
    plates = "".join(f'<g transform="translate(66 {base - per * (i + .5):.1f}) scale(.62) translate(-66 {-(base - per * (i + .5)):.1f})">'
                     f'{mini_dish(k, 66, base - per * (i + .5))}</g>'
                     for i, k in enumerate(["rice", "greens", "soup", "dumplings", "slices"]))
    goal = (f'<rect x="57" y="{target}" width="18" height="{3 * per}" rx="1.5" fill="none" stroke="#8E2A2A" stroke-width="1" stroke-dasharray="2 1.6"/>'
            f'<path d="M50 {target} H90" stroke="#8E2A2A" stroke-width="1.2" stroke-dasharray="3 2"/>')
    labels = text("800", "hei", 86, target - 3.4, 5.5, "#8E2A2A") + text("500", "hei", 86, base - 5 * per - 3.4, 5, "#6E6A62")
    mark = f'<path d="M78 {base - 5 * per} H90" stroke="#9C968C" stroke-width=".8"/>'
    arrow = f'<path d="M66 {base - 5 * per - 2} V{target + 4} m-2.4 3 l2.4 -3 2.4 3" fill="none" stroke="#8E2A2A" stroke-width="1" stroke-linecap="round"/>'
    return svg("#F3E7D3", "\n".join(['  <rect x="0" y="84" width="100" height="16" fill="#C9A77C"/>',
                                     f'  {door}{tag}', f'  {plates}', f'  {goal}{mark}{arrow}{labels}']))


def rs_round_room(cx, cy, n):
    """A room from above: a round table for n, the chairs round it, a square floor just
    big enough for them (so its width, returned too, grows with n)."""
    r = 3 + n * .7
    w = 2 * (r + 4.6) + 1
    floor = f'<rect x="{cx - w / 2}" y="{cy - w / 2}" width="{w}" height="{w}" rx="2" fill="#FBF6E8" stroke="#8C5A3A" stroke-width="1.6"/>'
    door = f'<path d="M{cx - 4} {cy + w / 2} h8" stroke="#FBF6E8" stroke-width="2.2"/><path d="M{cx - 4} {cy + w / 2} a8 8 0 0 1 8 -8" fill="none" stroke="#B9B2A6" stroke-width=".6"/>'
    chairs = "".join(f'<circle cx="{cx + (r + 3) * math.cos(2 * math.pi * i / n):.1f}" cy="{cy + (r + 3) * math.sin(2 * math.pi * i / n):.1f}" r="2" fill="#B07A4B"/>'
                     for i in range(n))
    table = f'<circle cx="{cx}" cy="{cy}" r="{r:.1f}" fill="#FFFFFF" stroke="#C9C5BF" stroke-width=".8"/>'
    return floor + door + chairs + table, w


def room_sizes():
    """不同尺寸的包房: three rooms from above, small, middle and large, for 4, 8 and 12,
    side by side on one floor line."""
    out, x, bottom = [], 4, 72
    for n in (4, 8, 12):
        w = 2 * (3 + n * .7 + 4.6) + 1
        room, _ = rs_round_room(x + w / 2, bottom - w / 2, n)
        out.append(f'  {room}')
        x += w + 3
    return svg("#E3ECFD", "\n".join(out))


CLIPS.update({
    "noisy/hall": loud_hall(),
    "quiet-still/private-room": quiet_room(),
    "minimum-spend/bill": min_spend(),
    "size/rooms": room_sizes(),
})

CAPTIONS.update({
    "noisy/hall": {"cn": "大厅里人很多，大家都在说话，太吵了，她听不清楚",
                   "jp": "大広間は人が多く、みんなが話していて、うるさすぎて彼女はよく聞こえない",
                   "en": "the main hall is full and everyone is talking: too loud (吵) for her to hear"},
    "quiet-still/private-room": {"cn": "包房里只有他们两个人，门关着，很安静",
                                 "jp": "個室には二人だけ、ドアは閉まっていて、とても静か",
                                 "en": "just the two of them in a private room, door shut: quiet (安静)"},
    "minimum-spend/bill": {"cn": "这个包房最低消费八百块：他们点了五百块的菜，还差三百",
                           "jp": "この個室の最低料金は八百元：五百元分注文して、あと三百足りない",
                           "en": "this room's minimum spend (最低消费) is 800: they've ordered 500, 300 to go"},
    "size/rooms": {"cn": "不同尺寸的包房：小的坐四个人，中的坐八个人，大的坐十二个人",
                   "jp": "大きさの違う個室：小は四人、中は八人、大は十二人",
                   "en": "private rooms in different sizes (尺寸): for 4, 8 and 12"},
})

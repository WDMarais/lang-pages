# ruff: noqa: F821  -- runs inside clips.py's namespace (svg, text, WIDE, INK, CLIPS, CAPTIONS …)
# The bugs page (/chong/): drawings where Commons has no free picture that fits.


def fly_poster():
    """打苍蝇: a poster in the manner of the 1950s 爱国卫生运动 / 除四害 prints (a red
    sunburst on cream, a big painted slogan, a worker's arm coming down), drawn because
    the free swat-the-fly posters on Commons are American and carry English. The slogan
    is part of the poster, the thing pictured, so it is drawn in (as outlines, via text())."""
    x0, w = -WIDE, 100 + 2 * WIDE
    cream, ray, red, red_d = "#F4E2B8", "#EBC27E", "#C8281E", "#8E1A14"
    clip = f'<clipPath id="fp-tile"><rect x="{x0:g}" width="{w:g}" height="100" rx="12"/></clipPath>'
    # the sunburst: wedges fanning up from below the fly
    cx, cy, r = 40, 112, 160
    wedges = []
    for i in range(14):
        a0, a1 = math.radians(180 + i * 13), math.radians(180 + i * 13 + 6.5)
        wedges.append(f'M{cx} {cy} L{cx + r * math.cos(a0):.1f} {cy + r * math.sin(a0):.1f} '
                      f'L{cx + r * math.cos(a1):.1f} {cy + r * math.sin(a1):.1f} Z')
    rays = f'<path d="{" ".join(wedges)}" fill="{ray}"/>'
    ground = f'<rect x="{x0:g}" y="86" width="{w:g}" height="14" fill="#6E8B4E"/><rect x="{x0:g}" y="86" width="{w:g}" height="1.6" fill="#55703A"/>'
    # the slogan, top left, and a red rule under it
    slogan = text("消灭苍蝇", "hei", 26, 15, 15, red)
    rule = f'<rect x="-6" y="25" width="64" height="2" fill="{red_d}"/>'
    # the fly, big and plain: grey wings, dark body, red eyes, six legs
    fx, fy = 36, 76
    legs = "".join(f'<path d="M{fx + dx} {fy + 2} q{sx * 4} 3 {sx * 7} {5 + abs(dx) * .3}" fill="none" stroke="{INK}" stroke-width="1.1" stroke-linecap="round"/>'
                   for dx, sx in [(-3, -1), (0, -1), (3, -1), (-3, 1), (0, 1), (3, 1)])
    wings = (f'<ellipse cx="{fx - 7}" cy="{fy - 5}" rx="9" ry="4.2" fill="#DDE6EC" fill-opacity=".9" stroke="#8B98A3" stroke-width=".6" transform="rotate(25 {fx - 7} {fy - 5})"/>'
             f'<ellipse cx="{fx + 7}" cy="{fy - 5}" rx="9" ry="4.2" fill="#DDE6EC" fill-opacity=".9" stroke="#8B98A3" stroke-width=".6" transform="rotate(-25 {fx + 7} {fy - 5})"/>')
    body = (f'<ellipse cx="{fx}" cy="{fy}" rx="5.5" ry="7" fill="#2E3A33"/>'
            f'<path d="M{fx - 4.5} {fy + 1} H{fx + 4.5} M{fx - 4} {fy + 4} H{fx + 4}" stroke="#53625A" stroke-width="1"/>'
            f'<circle cx="{fx}" cy="{fy - 8}" r="4" fill="#2E3A33"/>'
            f'<circle cx="{fx - 2.6}" cy="{fy - 9}" r="2.4" fill="{red}"/><circle cx="{fx + 2.6}" cy="{fy - 9}" r="2.4" fill="{red}"/>')
    # the swatter coming down on it: a mesh head on a long handle, from a fist at top right
    hx, hy, ang = 40, 54, -28
    mesh = "".join(f'<path d="M{hx - 11 + i * 4.4} {hy - 9} V{hy + 9}"/>' for i in range(6)) + \
        "".join(f'<path d="M{hx - 11} {hy - 9 + j * 4.5} H{hx + 11}"/>' for j in range(5))
    swatter = (f'<g transform="rotate({ang} {hx} {hy})">'
               f'<path d="M{hx + 11} {hy} H{hx + 58}" stroke="#B5462E" stroke-width="2.6" stroke-linecap="round"/>'
               f'<rect x="{hx - 12}" y="{hy - 10}" width="24" height="20" rx="4" fill="#E9A23B" fill-opacity=".35" stroke="#B5462E" stroke-width="2"/>'
               f'<g stroke="#B5462E" stroke-width=".6" opacity=".8">{mesh}</g></g>')
    swish = (f'<path d="M24 48 q-6 8 -4 18 M19 44 q-7 10 -5 22" fill="none" stroke="{red_d}" stroke-width="1.2" '
             f'stroke-linecap="round" stroke-dasharray="3 2.5" opacity=".7"/>')
    # a worker's arm: a blue sleeve in from the right, a fist round the handle's end
    rad = math.radians(ang)
    gx, gy = hx + 58 * math.cos(rad), hy + 58 * math.sin(rad)
    arm = (f'<path d="M{gx + 3:.1f} {gy - 5:.1f} L{117} {gy - 22:.1f} L{117} {gy + 2:.1f} L{gx + 5:.1f} {gy + 7:.1f} Z" fill="#2F5D8C"/>'
           f'<path d="M{gx + 9:.1f} {gy - 6:.1f} L{gx + 11:.1f} {gy + 7:.1f}" stroke="#244A70" stroke-width="2"/>'
           f'<ellipse cx="{gx:.1f}" cy="{gy + 1:.1f}" rx="6" ry="5.4" fill="{SKIN}" stroke="{SKIN_D}" stroke-width=".8"/>'
           f'<path d="M{gx - 3:.1f} {gy - 2:.1f} h5 M{gx - 3.5:.1f} {gy + 1:.1f} h5.5 M{gx - 3:.1f} {gy + 4:.1f} h5" stroke="{SKIN_D}" stroke-width=".7"/>')
    # two smaller flies making off
    def small(x, y, s):
        return (f'<g transform="translate({x} {y}) scale({s})"><ellipse cx="-4" cy="-3" rx="5" ry="2.4" fill="#DDE6EC" stroke="#8B98A3" stroke-width=".6" transform="rotate(25 -4 -3)"/>'
                f'<ellipse cx="4" cy="-3" rx="5" ry="2.4" fill="#DDE6EC" stroke="#8B98A3" stroke-width=".6" transform="rotate(-25 4 -3)"/>'
                f'<ellipse rx="3" ry="4" fill="#2E3A33"/><circle cy="-4.5" r="2.3" fill="#2E3A33"/></g>')
    fleeing = small(72, 70, .9) + small(-4, 62, .7)
    return svg(cream, "\n".join([f'  <defs>{clip}</defs>',
                                 f'  <g clip-path="url(#fp-tile)">{rays}{ground}</g>',
                                 f'  {rule}', slogan,
                                 f'  {fleeing}{wings}{legs}{body}',
                                 f'  {swish}{swatter}{arm}']), wide=True)


CLIPS.update({"hist-swat-fly/poster": fly_poster()})
CAPTIONS.update({"hist-swat-fly/poster": {
    "cn": "宣传画上写着“消灭苍蝇”，一个工人用苍蝇拍打苍蝇。",
    "jp": "「ハエを退治しよう」と書かれたポスター。労働者がハエたたきでハエをたたく。",
    "en": "The poster says “wipe out flies”; a worker swats a fly with a fly swatter."}})

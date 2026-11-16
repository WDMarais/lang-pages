# ruff: noqa: F821  -- runs inside clips.py's namespace (svg, walker, foot, WIDE, DIM, math, CLIPS …)
# The motion family (夂 夊 廴 彳 辵 癶 至 舛), after 入's doorway_walk() in clips.py.
# Runs in clips.py's namespace (svg, walker, foot, WIDE, SKIN … are there).
#
# The walker is the same figure in every clip; a clip varies its plan (where it is
# when, standing or walking), its pace (seconds per stride), its swing (stride length)
# and the scene. gait_css() animates one walker from a plan, with its own CSS names, so
# a clip can have two (夂, 舛); its limbs swing only while it moves. Footprints left on
# the ground (ground_prints()) show the step length in a still as well as in motion.


def _pct(t, dur):
    return f"{100 * t / dur:.2f}".rstrip("0").rstrip(".") + "%"


def _x_at(plan, t):
    for (t0, x0), (t1, x1) in zip(plan, plan[1:]):
        if t0 <= t <= t1:
            return x0 if t1 == t0 else x0 + (x1 - x0) * (t - t0) / (t1 - t0)
    return plan[-1][1]


def _strides(plan, stride):
    """Each moving leg of the plan cut into half-strides: [(t, side)], side ±1 at each
    swing's far end, 0 where a moving leg starts or stops."""
    out = []
    for (t0, x0), (t1, x1) in zip(plan, plan[1:]):
        if x0 == x1:
            continue
        n = max(2, round((t1 - t0) / stride))
        h = (t1 - t0) / n
        out.append((t0, 0))
        out += [(t0 + h * (k + .5), 1 if k % 2 == 0 else -1) for k in range(n)]
        out.append((t1, 0))
    return out


def gait_css(sel, plan, home, dur, stride=.9, swing=24, hold=.6):
    """CSS for the walker inside <g class="sel">: `plan` is [(seconds, x)], x absolute,
    the walker drawn by walker(home, y). It fades in at the first point, follows the plan
    (equal x = standing still), holds at the last point for `hold`s, fades out and
    starts again every `dur` seconds."""
    t_end = plan[-1][0]
    frames = [f"0%{{transform:translateX({plan[0][1] - home:g}px);opacity:0}}", f"{_pct(.35, dur)}{{opacity:1}}"]
    frames += [f"{_pct(t, dur)}{{transform:translateX({x - home:.2f}px)}}" for t, x in plan[1:]]
    frames += [f"{_pct(t_end + hold, dur)}{{opacity:1}}",
               f"{_pct(t_end + hold + .8, dur)},100%{{transform:translateX({plan[-1][1] - home:.2f}px);opacity:0}}"]
    limbs = {}
    for name, sign in (("a", 1), ("b", -1)):
        kf = ["0%{transform:translate(0,var(--y)) rotate(0deg)}"]
        kf += [f"{_pct(t, dur)}{{transform:translate(0,var(--y)) rotate({sign * side * swing}deg)}}" for t, side in _strides(plan, stride)]
        kf.append("100%{transform:translate(0,var(--y)) rotate(0deg)}")
        limbs[name] = "".join(kf)
    s = f".{sel}"
    return (f"{s} .walker{{animation:{sel}-go {dur}s linear infinite}}@keyframes {sel}-go{{{''.join(frames)}}}"
            f"{s} .leg-near,{s} .arm-far{{animation:{sel}-a {dur}s ease-in-out infinite}}@keyframes {sel}-a{{{limbs['a']}}}"
            f"{s} .leg-far,{s} .arm-near{{animation:{sel}-b {dur}s ease-in-out infinite}}@keyframes {sel}-b{{{limbs['b']}}}"
            f"{s} .leg-near,{s} .leg-far{{--y:-15px}}{s} .arm-near,{s} .arm-far{{--y:-27px}}"
            f"@media (prefers-reduced-motion:reduce){{{s} .walker,{s} .leg-near,{s} .leg-far,{s} .arm-near,{s} .arm-far{{animation:none}}}}")


def ground_prints(sel, plan, home, dur, y, stride=.9, swing=24, hold=.6, fill="#8C7A60", drag=False):
    """A footprint where each step lands, appearing as the walker gets there; in a still,
    the prints behind the walker's pose at `home` show. Near and far foot alternate on
    the path's width. `drag` adds a scuff behind each print (夊: 行遲曳, dragging feet)."""
    reach = 15 * math.sin(math.radians(swing)) * .8   # the front foot lands ahead of the hips
    t_out = plan[-1][0] + hold
    marks, css = [], []
    steps = [(t, side) for t, side in _strides(plan, stride) if side]
    for i, (t, side) in enumerate(steps):
        x = _x_at(plan, t) + reach
        py = y + (1.2 if side > 0 else 3.4)
        op = 1 if x < home + reach else 0
        scuff = f'<path d="M{x - 2:.1f} {py:.1f} h-{4 + 2 * (i % 2)}" stroke="{fill}" stroke-width=".6" stroke-linecap="round" opacity=".45"/>' if drag else ""
        marks.append(f'<g class="{sel}-p{i}" opacity="{op}"><ellipse cx="{x:.1f}" cy="{py:.1f}" rx="2.4" ry=".8" fill="{fill}"/>{scuff}</g>')
        css.append(f".{sel}-p{i}{{animation:{sel}-p{i} {dur}s linear infinite}}"
                   f"@keyframes {sel}-p{i}{{0%,{_pct(t, dur)}{{opacity:0}}{_pct(t + .05, dur)},{_pct(t_out, dur)}{{opacity:1}}{_pct(t_out + .8, dur)},100%{{opacity:0}}}}")
    # where the walker stands still, both feet side by side
    for (t0, x0), (t1, x1) in zip(plan[1:], plan[2:]):
        if x0 == x1:
            i = len(marks)
            op = 1 if x0 < home else 0
            marks.append(f'<g class="{sel}-p{i}" opacity="{op}"><ellipse cx="{x0 + 1:.1f}" cy="{y + 1.2:.1f}" rx="2.4" ry=".8" fill="{fill}"/>'
                         f'<ellipse cx="{x0 + 1:.1f}" cy="{y + 3.4:.1f}" rx="2.4" ry=".8" fill="{fill}"/></g>')
            css.append(f".{sel}-p{i}{{animation:{sel}-p{i} {dur}s linear infinite}}"
                       f"@keyframes {sel}-p{i}{{0%,{_pct(t0, dur)}{{opacity:0}}{_pct(t0 + .05, dur)},{_pct(t_out, dur)}{{opacity:1}}{_pct(t_out + .8, dur)},100%{{opacity:0}}}}")
    rm = ",".join(f".{sel}-p{i}" for i in range(len(marks)))
    css.append(f"@media (prefers-reduced-motion:reduce){{{rm}{{animation:none}}}}")
    return "".join(marks), "".join(css)


def posed(x, y, leg=22, arm=20):
    """walker(x, y) with its still pose set: legs ±leg, arms ±arm degrees (walker()'s own
    pose is ±22 / ±20). A long stride stands wide in a still, a small step narrow.
    (A `pose` argument on walker() itself would do this; for the integrator.)"""
    w = walker(x, y)
    for cls, a, b in (("leg-far", -22, -leg), ("leg-near", 22, leg), ("arm-far", 20, arm), ("arm-near", -20, -arm)):
        y0 = -15 if cls.startswith("leg") else -27
        w = w.replace(f'class="{cls}" transform="translate(0 {y0}) rotate({a})"', f'class="{cls}" transform="translate(0 {y0}) rotate({b:g})"')
    return w


SKY, SAND, SAND_D = "#DCEAF2", "#E6D6B4", "#CDB991"
FLOOR = 80
MUTED = "#A9A49B"   # context objects: grey, so the walker carries the colour


def path_ground(floor=FLOOR, top=SAND):
    """A sandy path seen a little from above, edge to edge."""
    return (f'<rect x="{-WIDE:g}" y="{floor - 3}" width="{100 + 2 * WIDE:g}" height="{103 - floor}" fill="{top}"/>'
            f'<rect x="{-WIDE:g}" y="{floor + 8}" width="{100 + 2 * WIDE:g}" height="{92 - floor}" fill="#B8C98A"/>'
            f'<path d="M{-WIDE:g} {floor - 3} H{100 + WIDE:g}" stroke="{SAND_D}" stroke-width=".8"/>')


def tuft(x, y, s=1, c="#9DB07A"):
    return (f'<path transform="translate({x} {y}) scale({s})" d="M-3 0 Q-3 -4 -5 -6 M0 0 V-7 M3 0 Q3 -4 5 -6" '
            f'fill="none" stroke="{c}" stroke-width="1.2" stroke-linecap="round"/>')


def one_walker_scene(sel, plan, home, dur, stride, swing, extra_back="", extra_front="", drag=False, bg=SKY, pose=(22, 20)):
    prints, pcss = ground_prints(sel, plan, home, dur, FLOOR, stride, swing, drag=drag)
    style = f"<style>{gait_css(sel, plan, home, dur, stride, swing)}{pcss}</style>"
    return svg(bg, "\n".join([style, f"  {path_ground()}{extra_back}", f"  {prints}",
                              f'  <g class="{sel}">{posed(home, FLOOR, *pose)}</g>', f"  {extra_front}"]), wide=True)


# ── 彳 step / 廴 stride / 夊 go slowly: one path, three gaits ──
# The same walk across the same path, so the three read side by side: small quick steps,
# long ones, slow dragging ones. Grass tufts behind are only there for scale.
BACK_TUFTS = "".join(tuft(x, FLOOR - 3, .9) for x in (-8, 22, 58, 96, 112))


def small_steps():
    """彳 (chì; 說文 小步也: a small step). Short, quick steps: the prints lie close."""
    plan = [(0, -10), (7, 96)]
    return one_walker_scene("st", plan, 58, 9, stride=.42, swing=11, extra_back=BACK_TUFTS, pose=(9, 8))


def long_strides():
    """廴 (yǐn; 說文 長行也, 从彳引之: a long walk, 彳 drawn out). Long strides, legs
    swung wide: the prints lie far apart."""
    plan = [(0, -10), (6, 104)]
    return one_walker_scene("sd", plan, 62, 8, stride=.75, swing=36, extra_back=BACK_TUFTS, pose=(34, 28))


def snail(x, y, s=1):
    return (f'<g transform="translate({x} {y}) scale({s})">'
            f'<path d="M-7 0 H7 Q9 0 9 -2 L10 -5 M9 -2 L11 -4" fill="none" stroke="#8E8A80" stroke-width="1.3" stroke-linecap="round"/>'
            f'<circle cx="-1" cy="-4.5" r="4.5" fill="#B4AA98"/><path d="M-1 -4.5 m0 -2.2 a2.2 2.2 0 1 1 -2.2 2.2" fill="none" stroke="#8E8A80" stroke-width=".9"/></g>')


def slow_walk():
    """夊 (suī; 說文 行遲曳夊夊: walking slow, dragging the feet). Slow short steps that
    scuff the path behind each print; a snail keeps pace by the path."""
    plan = [(0, -6), (12, 66)]
    crawl = ("<style>.sn{animation:sn 14s linear infinite}@keyframes sn{0%{transform:translateX(-6px)}86%,100%{transform:translateX(8px)}}"
             "@media (prefers-reduced-motion:reduce){.sn{animation:none}}</style>")
    return one_walker_scene("sl", plan, 40, 14, stride=1.3, swing=12, drag=True, pose=(14, 8),
                            extra_back=BACK_TUFTS + crawl + f'<g class="sn">{snail(84, FLOOR - 3, 1.4)}</g>')


# ── 辵 walk: walk a while, stop a while ──
def signpost(x, y):
    return (f'<g fill="{MUTED}"><rect x="{x - .8}" y="{y - 22}" width="1.6" height="22"/>'
            f'<path d="M{x - .8} {y - 21} h9 l3 2.5 l-3 2.5 h-9 Z"/><path d="M{x + .8} {y - 13} h-9 l-3 2.5 l3 2.5 h9 Z"/></g>')


def flower(x, y):
    return (f'<g><path d="M{x} {y} V{y - 7}" stroke="#9DB07A" stroke-width="1"/>'
            f'<circle cx="{x}" cy="{y - 8}" r="2.2" fill="#C8BFD8"/><circle cx="{x}" cy="{y - 8}" r=".9" fill="#E8D9A0"/></g>')


def walk_and_stop():
    """辵 (chuò; 說文 乍行乍止: now walking, now stopping), the 辶 of 道 进 过. The walker
    goes a little way, stops to look at a flower, goes on, stops at a signpost, goes on:
    the prints come in runs with a pair side by side at each stop."""
    plan = [(0, -12), (2.6, 22), (4.0, 22), (6.4, 60), (7.8, 60), (10, 102)]
    scene = BACK_TUFTS + flower(30, FLOOR - 3) + signpost(70, FLOOR - 3)
    return one_walker_scene("wk", plan, 42, 12, stride=.62, swing=22, extra_back=scene)


# ── 夂 follow behind: one walker comes up behind another ──
def follow_behind():
    """夂 (zhǐ; 說文 从後至也: to come up from behind). The one ahead walks at an easy
    pace, greyed; the one behind walks faster, closes the gap, then keeps step just
    behind. The still pose is caught up."""
    lead_plan = [(0, 30), (8, 110)]              # 10 a second
    tail_plan = [(0, -20), (5, 56), (8, 86)]     # 15 a second until 24 behind, then 10
    lead_home, tail_home = 96, 72
    css = gait_css("ld", lead_plan, lead_home, 10, stride=.9, swing=20) + gait_css("fl", tail_plan, tail_home, 10, stride=.6, swing=28)
    return svg(SKY, "\n".join([f"<style>{css}</style>", f"  {path_ground()}{BACK_TUFTS}",
                               f'  {DIM}', f'  <g class="ld" filter="url(#dim)" opacity=".55">{posed(lead_home, FLOOR, 18, 16)}</g>',
                               f'  <g class="fl">{posed(tail_home, FLOOR, 28, 24)}</g>']), wide=True)


# ── 舛 oppose: two walkers back to back, going apart ──
def back_to_back():
    """舛 (chuǎn; 說文 从夊𡕒相背: two feet set back to back). Two people start back to back
    in the middle and walk away from each other. The one going left is the same figure
    mirrored."""
    mid = 50
    right_plan = [(0, mid + 3), (.6, mid + 3), (6, mid + 62)]
    css = gait_css("rt", right_plan, mid + 22, 8, stride=.7, swing=24)
    # mirrored about x=mid: the left walker's x runs the same plan, flipped
    left = (f'<g transform="translate({2 * mid} 0) scale(-1 1)"><g class="rt">{walker(mid + 22, FLOOR)}</g></g>')
    right = f'<g class="rt">{walker(mid + 22, FLOOR)}</g>'
    mark = f'<path d="M{mid} {FLOOR - 1} V{FLOOR + 6}" stroke="{SAND_D}" stroke-width="1" stroke-dasharray="1.5 1.5"/>'
    arrows = "".join(f'<path d="M{mid + d * 8} {FLOOR + 4} h{d * 22} m{-d * 4} -2.5 l{d * 4} 2.5 l{-d * 4} 2.5" fill="none" stroke="{MUTED}" '
                     f'stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round"/>' for d in (1, -1))
    return svg(SKY, "\n".join([f"<style>{css}</style>", f"  {path_ground()}{BACK_TUFTS}{mark}{arrows}", f"  {left}", f"  {right}"]), wide=True)


def opposed_feet():
    """舛 seen from above: two bare footprints heel to heel, toes pointing opposite ways."""
    grain = "".join(f'<circle cx="{(i * 37) % 97 + 2}" cy="{(i * 53) % 95 + 3}" r=".6" fill="#D4C29C"/>' for i in range(40))
    return svg("#EADCBF", f"  {grain}\n" + foot(31, 50, 1.4, 1, -90) + "\n"
               + f'  <g transform="translate(100 0) scale(-1 1)">{foot(31, 50, 1.4, 1, -90).strip()}</g>')


# ── 癶 footsteps: left, right, toes turned out ──
def left_foot(x, y, s=1, op=1, rot=0):
    """foot() draws a right foot (big toe on the left, toes up); this is its mirror."""
    return f'  <g transform="translate({x} {y}) scale(-1 1)">{foot(0, 0, s, op, rot).strip()}</g>'


def splayed_steps():
    """癶 (bō; 說文 足剌癶也: feet turned apart), the top of 登 and 发. Seen from above, a
    trail of bare footprints coming up the sand, left, right, each turned out, ending in
    a pair side by side with the toes pointing apart, the shape of 癶."""
    steps = [(39, 89, "L"), (61, 73, "R"), (39, 57, "L"), (61, 41, "R"), (35, 16, "L"), (65, 16, "R")]
    dur, gap = 7, .7
    marks, css = [], []
    for i, (x, y, side) in enumerate(steps):
        t = .3 + i * gap
        draw = left_foot(x, y, .72, 1, 20) if side == "L" else foot(x, y, .72, 1, 20)
        marks.append(f'<g class="fp{i}">{draw.strip()}</g>')
        css.append(f".fp{i}{{animation:fp{i} {dur}s linear infinite}}"
                   f"@keyframes fp{i}{{0%,{_pct(t, dur)}{{opacity:0}}{_pct(t + .15, dur)},{_pct(dur - 1, dur)}{{opacity:1}}{_pct(dur - .4, dur)},100%{{opacity:0}}}}")
    css.append("@media (prefers-reduced-motion:reduce){" + ",".join(f".fp{i}" for i in range(len(steps))) + "{animation:none}}")
    grain = "".join(f'<circle cx="{(i * 37) % 97 + 2}" cy="{(i * 53) % 95 + 3}" r=".6" fill="#D4C29C"/>' for i in range(40))
    return svg("#EADCBF", f"<style>{''.join(css)}</style>\n  {grain}\n  " + "\n  ".join(marks))


# ── 至 arrive: a bird comes down from the sky to the ground ──
def landing_bird():
    """至 (zhì; 說文 鳥飛从高下至地也, 从一, 一猶地也: a bird flying down from on high to the
    ground; the 一 is the ground). The bird glides down along a dotted path from the top
    left and lands on a long flat line of ground; it flaps on the way, folds its wings
    when down. The still shows it landed, the path it came by behind it."""
    gx = 84                     # where it lands
    ground = (f'<rect x="{-WIDE:g}" y="{FLOOR}" width="{100 + 2 * WIDE:g}" height="{100 - FLOOR}" fill="#C9D3A6"/>'
              f'<path d="M{-WIDE:g} {FLOOR} H{100 + WIDE:g}" stroke="#5E6B45" stroke-width="2.4"/>')
    flight = f'<path d="M-6 14 Q30 16 54 44 Q70 66 {gx} {FLOOR - 6}" fill="none" stroke="#8FA3B5" stroke-width="1" stroke-dasharray="2 2.5"/>'
    body = ('<path d="M-7 -1 Q-4 -6 3 -5 Q7 -5 8 -2 L11 -1 L8 0 Q6 3 0 3 Q-5 3 -7 -1 Z" fill="#7A5A44"/>'
            '<path d="M-7 -1 L-12 -3 L-11 1 Z" fill="#5E4434"/><circle cx="5.2" cy="-3.2" r=".7" fill="#1C1A18"/>'
            '<path d="M1 3 V7 M-1.5 3 V7 M-2.5 7 H0 M0 7 H2.5" stroke="#5E4434" stroke-width=".7" stroke-linecap="round"/>')
    wing = '<path class="wing" d="M-3 -2 Q2 -14 9 -12 Q4 -6 4 -1 Z" fill="#9C7A5E"/>'
    folded = '<path class="fold" d="M-6 -1 Q-1 -5 5 -2 Q0 1 -6 -1 Z" fill="#9C7A5E"/>'
    s = 1.6
    # the flight path, sampled into translate keyframes relative to the landing point
    segs = [((-6, 14), (30, 16), (54, 44)), ((54, 44), (70, 66), (gx, FLOOR - 6))]
    pts = []
    for p0, c, p1 in segs:
        for k in range(12):
            u = k / 12
            pts.append(tuple((1 - u) ** 2 * a + 2 * (1 - u) * u * b + u * u * e for a, b, e in zip(p0, c, p1)))
    pts.append((gx, FLOOR - 6))
    fly_t, dur = 3.2, 6
    kf = [f"{_pct(fly_t * i / (len(pts) - 1), dur)}{{transform:translate({x - gx:.1f}px,{y - FLOOR + 6:.1f}px)}}" for i, (x, y) in enumerate(pts)]
    css = ("<style>"
           f".bird{{animation:fly {dur}s linear infinite}}@keyframes fly{{{''.join(kf)}{_pct(dur - .8, dur)}{{opacity:1}}{_pct(dur - .2, dur)},100%{{opacity:0;transform:translate(0,0)}}}}"
           f".wing{{transform-origin:0 -2px;animation:flap .3s ease-in-out infinite alternate,show {dur}s step-end infinite}}"
           "@keyframes flap{from{transform:scaleY(1)}to{transform:scaleY(-.6)}}"
           f".fold{{animation:hide {dur}s step-end infinite}}"
           f"@keyframes show{{0%{{opacity:1}}{_pct(fly_t, dur)},100%{{opacity:0}}}}@keyframes hide{{0%{{opacity:0}}{_pct(fly_t, dur)},100%{{opacity:1}}}}"
           "@media (prefers-reduced-motion:reduce){.bird,.wing,.fold{animation:none}}"
           "</style>")
    wing = wing.replace('class="wing"', 'class="wing" opacity="0"')
    # static: the bird stands at the end of the path, wings folded
    bird_g = (f'<g transform="translate({gx} {FLOOR - 6})"><g class="bird"><g transform="scale({s})">'
              f'{body}{wing}{folded}</g></g></g>')
    return svg("#E3EDF4", "\n".join([css, f"  {ground}", f"  {flight}", f"  {bird_g}"]), wide=True)


CLIPS.update({
    "step/walk": small_steps(),
    "stride/walk": long_strides(),
    "go-slowly/walk": slow_walk(),
    "walk/stop-start": walk_and_stop(),
    "follow-behind/walk": follow_behind(),
    "oppose/walk": back_to_back(),
    "oppose/feet": opposed_feet(),
    "footsteps/prints": splayed_steps(),
    "arrive/bird": landing_bird(),
})

CAPTIONS.update({
    "step/walk": {"cn": "小步小步地走，脚印挨得很近：“彳”（《说文》：小步也），“行”的左半",
                  "jp": "小さな歩幅で歩く、足跡が近い：「彳」（ぎょうにんべん）、「行」の左半分",
                  "en": "walking in small steps, the prints close together: 彳 (說文: a small step), the left half of 行"},
    "stride/walk": {"cn": "迈大步往前走，脚印离得很远：“廴”（《说文》：长行也），如“建”“延”",
                    "jp": "大またで歩く、足跡が遠く離れている：「廴」（えんにょう）、「建」「延」の形",
                    "en": "long strides, the prints far apart: 廴 (說文: to walk a long way), as in 建 and 延"},
    "go-slowly/walk": {"cn": "拖着脚慢慢地走，跟蜗牛差不多快：“夊”（《说文》：行迟曳夊夊）",
                       "jp": "足を引きずってゆっくり歩く、カタツムリと同じくらいの速さ：「夊」（すいにょう）",
                       "en": "walking slowly, dragging the feet, at a snail's pace: 夊 (說文: going slow, feet dragging)"},
    "walk/stop-start": {"cn": "走一走，停一停，再走：“辵”（《说文》：乍行乍止），作偏旁写成“辶”，如“道”“进”“过”",
                        "jp": "歩いては止まり、また歩く：「辵」、偏では「辶」（しんにょう）、「道」「進」「過」",
                        "en": "walk a bit, stop, walk on: 辵 (說文: now walking, now stopping), written 辶 in 道, 进, 过"},
    "follow-behind/walk": {"cn": "后面的人加快脚步，赶上前面的人：“夂”（《说文》：从后至也），“各”“冬”的上半",
                           "jp": "後ろの人が足を速めて、前の人に追いつく：「夂」（ふゆがしら）、「各」「冬」の上",
                           "en": "the one behind speeds up and catches up with the one ahead: 夂 (說文: to come up from behind), the top of 各 and 冬"},
    "oppose/walk": {"cn": "两个人背对背，朝相反的方向走开：“舛”（《说文》：相背），“舞”的下半",
                    "jp": "背中合わせの二人が反対の方へ歩いていく：「舛」（まいあし）、「舞」の下",
                    "en": "two people back to back, walking off in opposite directions: 舛 (說文: set back to back), the bottom of 舞"},
    "oppose/feet": {"cn": "两只脚脚跟对着脚跟，脚尖朝相反的方向：“舛”",
                    "jp": "かかとを合わせ、つま先が反対を向いた二つの足：「舛」",
                    "en": "two feet heel to heel, toes pointing opposite ways: 舛"},
    "footsteps/prints": {"cn": "一左一右的脚印，脚尖向外分开：“癶”（《说文》：足剌癶也），“登”的字头",
                         "jp": "左右の足跡、つま先が外へ開く：「癶」（はつがしら）、「登」「発」の上",
                         "en": "left and right footprints, toes turned out: 癶 (說文: feet turned apart), the top of 登 (and of 發, now 发)"},
    "arrive/bird": {"cn": "鸟从高处飞下来，落到地上：“至”（《说文》：鸟飞从高下至地也），下面的“一”就是地",
                    "jp": "鳥が高い所から舞い降りて地面に着く：「至」、下の「一」は地面",
                    "en": "a bird flying down from on high to land on the ground: 至 (說文); the 一 at the bottom is the ground"},
})

# Each radical's page leads with its walk; 舛's footprints are the alternative.
LEADS |= {"step/walk", "stride/walk", "go-slowly/walk", "walk/stop-start", "follow-behind/walk",
          "oppose/walk", "footsteps/prints", "arrive/bird"}

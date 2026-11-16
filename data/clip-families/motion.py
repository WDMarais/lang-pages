# ruff: noqa: F821  -- runs inside clips.py's namespace (svg, walker, foot, WIDE, DIM, math, CLIPS …)
# The motion family (夂 夊 廴 彳 辵 癶 至 舛), after 入's doorway_walk() in clips.py.
# Runs in clips.py's namespace (svg, walker, foot, WIDE, SKIN … are there).
#
# The walker is the same figure in every clip; a clip varies its plan (where it is
# when, standing or walking), its swing (step length) and the scene. Gait animates one
# walker from a plan with its own CSS names, so a clip can have two (夂, 舛): the planted
# foot stays put while the hips pass over it, so nothing slides, and the footprints
# (Gait.prints) are where the feet land, showing the step length in a still too.
# 至 also gets map trips (map_trip): a car, a boat, a walker heading for an X.


def _pct(t, dur):
    return f"{100 * t / dur:.2f}".rstrip("0").rstrip(".") + "%"


LEG = 15   # walker(): hip 15 above the soles


class Gait:
    """One walker following a plan, [(seconds, x)] with x absolute (equal x = standing).

    Each moving leg of the plan is cut into steps of about 2·LEG·sin(swing), so that
    a leg swung `swing` degrees either way spans one step. While a foot is planted it
    stays put: the hips pass over it (the leg's angle follows the hips, asin of the
    offset), the body sinks a little as the legs part (an inverted pendulum), and the
    other leg swings through, its foot lifted (`lift`) or scraping the ground (lift 0,
    for 夊's dragging feet). A walk starts and ends with a half step, feet together.
    Footprints (prints()) are where the feet land, when they land."""

    def __init__(self, plan, swing, lift=.12, arm=.85, samples=6):
        self.plan, self.lift, self.arm = plan, lift, arm
        self.phases, self.lands = [], []   # phases: (ta, tb, ha, hb, c, stance); lands: (t, x, leg)
        leg = "far"                         # the planted leg in a walk's first half step
        for (t0, x0), (t1, x1) in zip(plan, plan[1:]):
            if x0 == x1:
                continue
            d = x1 - x0
            k = max(1, round(abs(d) / (2 * LEG * math.sin(math.radians(swing)))))
            st = d / k
            v = d / (t1 - t0)
            hips = [x0, x0 + st / 2] + [x0 + st / 2 + st * i for i in range(1, k)] + [x1]
            for i, (ha, hb) in enumerate(zip(hips, hips[1:])):
                c = x0 + st * i                                  # the planted foot
                ta, tb = t0 + (ha - x0) / v, t0 + (hb - x0) / v
                self.phases.append((ta, tb, ha, hb, c, leg))
                other = "near" if leg == "far" else "far"
                self.lands.append((tb, c + 2 * (hb - c) if i < k - 1 else x1, other))
                leg = other
            # feet together at the end: the last landing is beside the planted one
        times = {t for t, _ in plan}
        for ta, tb, *_ in self.phases:
            times |= {ta + (tb - ta) * j / samples for j in range(samples + 1)}
        self.times = sorted(times)

    def at(self, t):
        """(hip x, sink, {limb: (angle°, leg length scale)}) at time t."""
        for ta, tb, ha, hb, c, stance in self.phases:
            if ta - 1e-9 <= t <= tb + 1e-9:
                u = (t - ta) / (tb - ta) if tb > ta else 0
                hip = ha + (hb - ha) * u
                phi = math.degrees(math.asin(max(-1, min(1, (c - hip) / LEG))))  # + = foot behind
                phi = -phi
                sink = LEG * (1 - math.cos(math.radians(phi)))
                lift = 1 - self.lift * math.sin(math.pi * u)
                ang = {stance: (phi, 1), ("near" if stance == "far" else "far"): (-phi, lift)}
                break
        else:
            hip, sink, ang = _x_at(self.plan, t), 0, {"near": (0, 1), "far": (0, 1)}
        return hip, sink, {"leg-near": ang["near"], "leg-far": ang["far"],
                           "arm-far": (self.arm * ang["near"][0], 1), "arm-near": (self.arm * ang["far"][0], 1)}

    def double_support(self, t):
        """The phase boundary nearest t (a moment with both feet down): a still pose."""
        ends = [tb for _, tb, *_ in self.phases[:-1]] or [t]
        return min(ends, key=lambda e: abs(e - t))

    def css(self, sel, home, dur, hold=.6):
        """CSS for <g class="sel"> holding walker(home, y): it fades in, walks the plan,
        holds at the end for `hold`s, fades out, and starts again every `dur`s."""
        t_end = self.plan[-1][0]
        go, limbs = [], {k: [] for k in ("leg-near", "leg-far", "arm-near", "arm-far")}
        for t in self.times + [t_end + hold + .8]:
            hip, sink, ang = self.at(min(t, t_end))
            go.append(f"{_pct(t, dur)}{{transform:translate({hip - home:.2f}px,{sink:.2f}px)}}")
            for name, (a, sc) in ang.items():
                y = -15 if name.startswith("leg") else -27
                limbs[name].append(f"{_pct(t, dur)}{{transform:translate(0,{y}px) rotate({a:.1f}deg) scale(1,{sc:.3f})}}")
        s = f".{sel}"
        out = [f"{s}{{animation:{sel}-fade {dur}s linear infinite}}@keyframes {sel}-fade{{0%{{opacity:0}}{_pct(.35, dur)},{_pct(t_end + hold, dur)}{{opacity:1}}{_pct(t_end + hold + .8, dur)},100%{{opacity:0}}}}",
               f"{s} .walker{{animation:{sel}-go {dur}s linear infinite}}@keyframes {sel}-go{{{''.join(go)}100%{{transform:translate({self.plan[-1][1] - home:.2f}px,0)}}}}"]
        for name, kf in limbs.items():
            out.append(f"{s} .{name}{{animation:{sel}-{name} {dur}s linear infinite}}@keyframes {sel}-{name}{{{''.join(kf)}}}")
        out.append(f"@media (prefers-reduced-motion:reduce){{{s},{s} .walker,{s} .leg-near,{s} .leg-far,{s} .arm-near,{s} .arm-far{{animation:none}}}}")
        return "".join(out)

    def still(self, t, y):
        """walker() drawn in the pose it has at time t (a still view's frame), and its x."""
        hip, sink, ang = self.at(t)
        w = walker(hip, y)
        for cls, a, b in (("leg-far", -22, None), ("leg-near", 22, None), ("arm-far", 20, None), ("arm-near", -20, None)):
            y0 = -15 if cls.startswith("leg") else -27
            r, sc = ang[cls]
            w = w.replace(f'class="{cls}" transform="translate(0 {y0}) rotate({a})"',
                          f'class="{cls}" transform="translate(0 {y0}) rotate({r:.1f}) scale(1 {sc:.3f})"')
        return w.replace('<g class="walker">', f'<g class="walker" transform="translate(0 {sink:.2f})">'), hip

    def prints(self, sel, dur, y, t_still, hold=.6, fill="#8C7A60", drag=False):
        """A footprint under each landing, appearing when the foot lands; in a still, those
        landed by t_still. Far foot's prints a little up the path, near foot's down it.
        `drag`: a scuff from where that foot last stood (夊: 行遲曳, dragging feet)."""
        t_out = self.plan[-1][0] + hold
        marks, css, last = [], [], {}
        for i, (t, x, leg) in enumerate(self.lands):
            py = y + (-.6 if leg == "far" else 1.4)
            px = x + 1.5                      # the sole's middle, ahead of the leg line
            scuff = ""
            if drag and leg in last and x - last[leg] > 6:
                scuff = (f'<path d="M{last[leg] + 4.5:.1f} {py:.1f} L{px - 3:.1f} {py:.1f}" stroke="{fill}" '
                         f'stroke-width=".7" stroke-linecap="round" stroke-dasharray="2.2 1.4" opacity=".5"/>')
            last[leg] = x
            op = 1 if t <= t_still + 1e-6 else 0
            marks.append(f'<g class="{sel}-p{i}" opacity="{op}">{scuff}<ellipse cx="{px:.1f}" cy="{py:.1f}" rx="2.6" ry=".8" fill="{fill}"/></g>')
            css.append(f".{sel}-p{i}{{animation:{sel}-p{i} {dur}s linear infinite}}"
                       f"@keyframes {sel}-p{i}{{0%,{_pct(t, dur)}{{opacity:0}}{_pct(t + .04, dur)},{_pct(t_out, dur)}{{opacity:1}}{_pct(t_out + .8, dur)},100%{{opacity:0}}}}")
        rm = ",".join(f".{sel}-p{i}" for i in range(len(marks)))
        css.append(f"@media (prefers-reduced-motion:reduce){{{rm}{{animation:none}}}}")
        return "".join(marks), "".join(css)


def _x_at(plan, t):
    for (t0, x0), (t1, x1) in zip(plan, plan[1:]):
        if t0 <= t <= t1:
            return x0 if t1 == t0 else x0 + (x1 - x0) * (t - t0) / (t1 - t0)
    return plan[-1][1]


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


def one_walker_scene(sel, plan, dur, swing, still_t, extra_back="", extra_front="", lift=.12, drag=False, bg=SKY):
    """One walker on the path, its prints behind it; the still is the double-support
    moment nearest still_t."""
    g = Gait(plan, swing, lift)
    t_s = g.double_support(still_t)
    w, home = g.still(t_s, FLOOR)
    prints, pcss = g.prints(sel, dur, FLOOR, t_s, drag=drag)
    style = f"<style>{g.css(sel, home, dur)}{pcss}</style>"
    return svg(bg, "\n".join([style, f"  {path_ground()}{extra_back}", f"  {prints}",
                              f'  <g class="{sel}">{w}</g>', f"  {extra_front}"]), wide=True)


# ── 彳 step / 廴 stride / 夊 go slowly: one path, three gaits ──
# The same walk across the same path, so the three read side by side: small quick steps,
# long ones, slow dragging ones. Grass tufts behind are only there for scale.
BACK_TUFTS = "".join(tuft(x, FLOOR - 3, .9) for x in (-8, 22, 58, 96, 112))


def small_steps():
    """彳 (chì; 說文 小步也: a small step). Short, quick steps: the prints lie close."""
    plan = [(0, -10), (7, 96)]
    return one_walker_scene("st", plan, 9, swing=12, still_t=4.3, extra_back=BACK_TUFTS)


def long_strides():
    """廴 (yǐn; 說文 長行也, 从彳引之: a long walk, 彳 drawn out). Long strides, legs
    swung wide: the prints lie far apart."""
    plan = [(0, -10), (6, 104)]
    return one_walker_scene("sd", plan, 8, swing=34, still_t=3.9, extra_back=BACK_TUFTS)


def snail(x, y, s=1):
    return (f'<g transform="translate({x} {y}) scale({s})">'
            f'<path d="M-7 0 H7 Q9 0 9 -2 L10 -5 M9 -2 L11 -4" fill="none" stroke="#8E8A80" stroke-width="1.3" stroke-linecap="round"/>'
            f'<circle cx="-1" cy="-4.5" r="4.5" fill="#B4AA98"/><path d="M-1 -4.5 m0 -2.2 a2.2 2.2 0 1 1 -2.2 2.2" fill="none" stroke="#8E8A80" stroke-width=".9"/></g>')


def slow_walk():
    """夊 (suī; 說文 行遲曳夊夊: walking slow, dragging the feet). Slow, wide steps, the
    feet never lifting: each scrapes along the path to its next print. A snail keeps
    pace by the path."""
    plan = [(0, -6), (12, 66)]
    crawl = ("<style>.sn{animation:sn 14s linear infinite}@keyframes sn{0%{transform:translateX(-6px)}86%,100%{transform:translateX(8px)}}"
             "@media (prefers-reduced-motion:reduce){.sn{animation:none}}</style>")
    return one_walker_scene("sl", plan, 14, swing=28, still_t=6.5, lift=0, drag=True,
                            extra_back=BACK_TUFTS + crawl + f'<g class="sn">{snail(84, FLOOR - 3, 1.4)}</g>')


# ── 辵 walk: walk a while, stop a while ──
def signpost(x, y):
    return (f'<g fill="{MUTED}"><rect x="{x - .8}" y="{y - 22}" width="1.6" height="22"/>'
            f'<path d="M{x - .8} {y - 21} h9 l3 2.5 l-3 2.5 h-9 Z"/><path d="M{x + .8} {y - 13} h-9 l-3 2.5 l3 2.5 h9 Z"/></g>')


def flower(x, y):
    return (f'<g><path d="M{x} {y} V{y - 7}" stroke="#9DB07A" stroke-width="1"/>'
            f'<circle cx="{x}" cy="{y - 8}" r="2.2" fill="#C8BFD8"/><circle cx="{x}" cy="{y - 8}" r=".9" fill="#E8D9A0"/></g>')


def stop_mark(sel, x, t, dur, y=FLOOR):
    """At a stop (t, at x): a ripple spreads from the feet and 辵 springs up over the head,
    then fades, like the thud of stopping. Hidden in a still."""
    a, b, c, d = (_pct(t + o, dur) for o in (0, .12, .3, 1.25))
    glyph = text("辵", "song", x, y - 52, 20, "#3E4A5C").strip()
    return (f'<g class="{sel}" opacity="0"><ellipse class="{sel}-r" cx="{x + 1:g}" cy="{y + .4:g}" rx="6" ry="1.6" fill="none" stroke="#8C7A60" stroke-width=".9"/>'
            f'<g class="{sel}-g">{glyph}</g></g>',
            f".{sel}{{animation:{sel} {dur}s linear infinite}}@keyframes {sel}{{0%,{a}{{opacity:0}}{b},{_pct(t + .8, dur)}{{opacity:1}}{d},100%{{opacity:0}}}}"
            f".{sel}-g{{transform-box:fill-box;transform-origin:50% 100%;animation:{sel}-g {dur}s ease-out infinite}}"
            f"@keyframes {sel}-g{{0%,{a}{{transform:scale(.5) translateY(6px)}}{c}{{transform:scale(1.12)}}{_pct(t + .45, dur)},100%{{transform:scale(1)}}}}"
            f".{sel}-r{{transform-box:fill-box;transform-origin:center;animation:{sel}-r {dur}s ease-out infinite}}"
            f"@keyframes {sel}-r{{0%,{a}{{transform:scale(.4);opacity:.9}}{d},100%{{transform:scale(2.4);opacity:0}}}}"
            f"@media (prefers-reduced-motion:reduce){{.{sel},.{sel}-g,.{sel}-r{{animation:none}}}}")


def walk_and_stop():
    """辵 (chuò; 說文 乍行乍止: now walking, now stopping), the 辶 of 道 进 过. The walker
    goes a little way, stops at a flower, goes on, stops at a signpost, goes on: the
    prints come in runs with a pair side by side at each stop. Each stop lands with a
    ripple at the feet and 辵 springing up over the head."""
    plan = [(0, -12), (2.6, 22), (4.4, 22), (6.8, 60), (8.6, 60), (10.8, 102)]
    dur = 12.5
    marks = [stop_mark(f"wk-s{i}", x, t, dur) for i, (t, x) in enumerate([(2.6, 22), (6.8, 60)])]
    scene = BACK_TUFTS + flower(30, FLOOR - 3) + signpost(70, FLOOR - 3)
    return one_walker_scene("wk", plan, dur, swing=22, still_t=5.6, extra_back=scene,
                            extra_front=f"<style>{''.join(c for _, c in marks)}</style>" + "".join(m for m, _ in marks))


# ── 夂 follow behind: one walker comes up behind another ──
def follow_behind():
    """夂 (zhǐ; 說文 从後至也: to come up from behind). The one ahead walks at an easy
    pace; the one behind, ringed, walks faster with longer steps, closes the gap and
    stops just behind. The still is the ringed one nearly there."""
    lead = Gait([(0, 34), (7, 92)], swing=18)
    tail = Gait([(0, -22), (7, 70)], swing=28)
    t_s = tail.double_support(5.6)
    lw, lh = lead.still(lead.double_support(5.6), FLOOR)
    tw, th = tail.still(t_s, FLOOR)
    # the ring goes inside the walker's own group, so it moves with them
    ring = '<ellipse cx=".5" cy="-18" rx="11" ry="23" fill="#F2B544" fill-opacity=".14" stroke="#E0952E" stroke-width="1.5"/>'
    tw = tw.replace('<ellipse cy="0.5"', ring + '<ellipse cy="0.5"', 1)
    css = lead.css("ld", lh, 9) + tail.css("fl", th, 9)
    return svg(SKY, "\n".join([f"<style>{css}</style>", f"  {path_ground()}{BACK_TUFTS}",
                               f'  <g class="ld">{lw}</g>', f'  <g class="fl">{tw}</g>']), wide=True)


# ── 舛 oppose: two walkers back to back, going apart ──
def back_to_back():
    """舛 (chuǎn; 說文 从夊𡕒相背: two feet set back to back). Two people start back to back
    in the middle and walk away from each other. The one going left is the same figure
    mirrored."""
    mid = 50
    g = Gait([(0, mid + 3), (.6, mid + 3), (6, mid + 62)], swing=24)
    w, home = g.still(g.double_support(2.6), FLOOR)
    css = g.css("rt", home, 8)
    # mirrored about x=mid: the left walker runs the same plan, flipped
    left = f'<g transform="translate({2 * mid} 0) scale(-1 1)"><g class="rt">{w}</g></g>'
    right = f'<g class="rt">{w}</g>'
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
    flight = f'<path d="M-6 14 Q30 16 54 44 Q70 66 {gx} {FLOOR - 12}" fill="none" stroke="#8FA3B5" stroke-width="1" stroke-dasharray="2 2.5"/>'
    body = ('<path d="M-7 -1 Q-4 -6 3 -5 Q7 -5 8 -2 L11 -1 L8 0 Q6 3 0 3 Q-5 3 -7 -1 Z" fill="#7A5A44"/>'
            '<path d="M-7 -1 L-12 -3 L-11 1 Z" fill="#5E4434"/><circle cx="5.2" cy="-3.2" r=".7" fill="#1C1A18"/>'
            '<path d="M1 3 V7 M-1.5 3 V7 M-2.5 7 H0 M0 7 H2.5" stroke="#5E4434" stroke-width=".7" stroke-linecap="round"/>')
    wing = '<path class="wing" d="M-3 -2 Q2 -14 9 -12 Q4 -6 4 -1 Z" fill="#9C7A5E"/>'
    folded = '<path class="fold" d="M-6 -1 Q-1 -5 5 -2 Q0 1 -6 -1 Z" fill="#9C7A5E"/>'
    s = 1.6
    # the flight path, sampled into translate keyframes relative to the landing point
    segs = [((-6, 14), (30, 16), (54, 44)), ((54, 44), (70, 66), (gx, FLOOR - 12))]
    pts = []
    for p0, c, p1 in segs:
        for k in range(12):
            u = k / 12
            pts.append(tuple((1 - u) ** 2 * a + 2 * (1 - u) * u * b + u * u * e for a, b, e in zip(p0, c, p1)))
    pts.append((gx, FLOOR - 12))
    fly_t, dur = 3.2, 6
    kf = [f"{_pct(fly_t * i / (len(pts) - 1), dur)}{{transform:translate({x - gx:.1f}px,{y - FLOOR + 12:.1f}px)}}" for i, (x, y) in enumerate(pts)]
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
    bird_g = (f'<g transform="translate({gx} {FLOOR - 12})"><g class="bird"><g transform="scale({s})">'
              f'{body}{wing}{folded}</g></g></g>')
    ring, ring_css = arrive_ring(gx, FLOOR + 10, fly_t, dur, 6.5)
    target = f"<style>{ring_css}</style>{x_mark(gx, FLOOR + 10, 3.4)}{ring}"
    return svg("#E3EDF4", "\n".join([css, f"  {ground}", f"  {target}", f"  {flight}", f"  {bird_g}"]), wide=True)


# ── 至 arrive, on a map: a car, a boat, a walker each reach an X ──
# The map is muted; the traveller and the X carry the colour. The X is there from the
# start, so the trip reads as heading for it; on arrival a ring pulses out from it.
X_RED = "#C8453A"


def _route(pts, r=8, step=.5):
    """A polyline with its corners rounded (radius r), as dense points."""
    out = [pts[0]]
    for a, b, c in zip(pts, pts[1:], pts[2:]):
        la, lb = math.dist(a, b), math.dist(b, c)
        k1, k2 = min(r, la / 2) / la, min(r, lb / 2) / lb
        p0 = (b[0] + (a[0] - b[0]) * k1, b[1] + (a[1] - b[1]) * k1)
        p1 = (b[0] + (c[0] - b[0]) * k2, b[1] + (c[1] - b[1]) * k2)
        out.append(p0)
        out += [tuple((1 - u) ** 2 * q0 + 2 * (1 - u) * u * q1 + u * u * q2 for q0, q1, q2 in zip(p0, b, p1))
                for u in (i / 10 for i in range(1, 10))]
        out.append(p1)
    out.append(pts[-1])
    dense = [out[0]]                       # resample to even spacing
    for q in out[1:]:
        while math.dist(dense[-1], q) > step:
            d = math.dist(dense[-1], q)
            dense.append((dense[-1][0] + (q[0] - dense[-1][0]) * step / d, dense[-1][1] + (q[1] - dense[-1][1]) * step / d))
    return dense + [out[-1]]


def x_mark(x, y, s=4.2):
    return (f'<path d="M{x - s:g} {y - s:g} L{x + s:g} {y + s:g} M{x + s:g} {y - s:g} L{x - s:g} {y + s:g}" '
            f'stroke="{X_RED}" stroke-width="2.6" stroke-linecap="round"/>')


def arrive_ring(x, y, t, dur, r=8):
    """A ring around the X that pulses out when it is reached and then stays; the still
    shows it (arrived)."""
    a, b = _pct(t, dur), _pct(t + .9, dur)
    return (f'<circle class="ar-p" cx="{x:g}" cy="{y:g}" r="{r}" fill="none" stroke="{X_RED}" stroke-width="1.4" opacity="0"/>'
            f'<circle class="ar-s" cx="{x:g}" cy="{y:g}" r="{r}" fill="none" stroke="{X_RED}" stroke-width="1.3"/>',
            f".ar-p{{transform-box:fill-box;transform-origin:center;animation:ar-p {dur}s ease-out infinite}}"
            f"@keyframes ar-p{{0%,{a}{{opacity:0;transform:scale(.6)}}{_pct(t + .05, dur)}{{opacity:1}}{b},100%{{opacity:0;transform:scale(2.2)}}}}"
            f".ar-s{{animation:ar-s {dur}s linear infinite}}@keyframes ar-s{{0%,{a}{{opacity:0}}{_pct(t + .3, dur)},{_pct(dur - .7, dur)}{{opacity:1}}100%{{opacity:0}}}}"
            "@media (prefers-reduced-motion:reduce){.ar-p,.ar-s{animation:none}}")


def map_trip(bg, scenery, pts, traveller, trail, r=8, travel=5.0, dur=8, gap=9, x_size=4.2, ring=8):
    """A traveller (drawn facing +x at the origin) follows the route pts at an even pace
    for `travel`s and stops `gap` short of the X at the route's end; `trail(x, y, i,
    heading)` draws one mark of the trail it leaves, every few units."""
    route = _route(pts, r)
    ex, ey = route[-1]
    # stop short of the X: cut the route back by `gap`
    left, cut = gap, len(route) - 1
    while left > 0 and cut > 0:
        left -= math.dist(route[cut], route[cut - 1])
        cut -= 1
    path = route[:cut + 1]
    n = len(path) - 1

    def heading(i):
        a, b = path[max(0, i - 2)], path[min(n, i + 2)]
        return math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))

    t0 = .3
    kf, h_prev, unwrap = [], None, 0
    for i in range(0, n + 1, 4) if n % 4 == 0 else [*range(0, n + 1, 4), n]:
        h = heading(i)
        if h_prev is not None:
            unwrap += ((h - h_prev + 180) % 360) - 180
        else:
            unwrap = h
        h_prev = h
        x, y = path[i]
        kf.append(f"{_pct(t0 + travel * i / n, dur)}{{transform:translate({x:.1f}px,{y:.1f}px) rotate({unwrap:.1f}deg)}}")
    lx, ly = path[-1]
    marks, css = [], []
    for j, i in enumerate(range(6, n - 2, 10)):
        x, y = path[i]
        t = t0 + travel * i / n
        marks.append(f'<g class="tr{j}">{trail(x, y, j, heading(i))}</g>')
        css.append(f".tr{j}{{animation:tr{j} {dur}s linear infinite}}@keyframes tr{j}{{0%,{_pct(t, dur)}{{opacity:0}}{_pct(t + .1, dur)},{_pct(dur - .7, dur)}{{opacity:1}}100%{{opacity:0}}}}")
    ring_svg, ring_css = arrive_ring(ex, ey, t0 + travel, dur, ring)
    rm = ",".join(f".tr{j}" for j in range(len(marks)))
    style = (f"<style>.trav{{animation:trav {dur}s linear infinite}}@keyframes trav{{{''.join(kf)}"
             f"{_pct(dur - .7, dur)}{{opacity:1}}100%{{opacity:0;transform:translate({lx:.1f}px,{ly:.1f}px) rotate({unwrap:.1f}deg)}}}}"
             f"{''.join(css)}{ring_css}@media (prefers-reduced-motion:reduce){{.trav,{rm}{{animation:none}}}}</style>")
    trav = f'<g class="trav" transform="translate({lx:.1f} {ly:.1f}) rotate({unwrap:.1f})">{traveller}</g>'
    return svg(bg, "\n".join([style, f"  {scenery}", f"  {''.join(marks)}", f"  {x_mark(ex, ey, x_size)}{ring_svg}", f"  {trav}"]), wide=True)


def _dot(c, r=1.1):
    return lambda x, y, i, h: f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{c}"/>'


def car_top():
    """A car seen from above, nose to +x."""
    return ('<g transform="scale(1.5)">'
            '<rect x="-5.6" y="-3.6" width="2.4" height="1.3" rx=".5" fill="#2A2A2A"/><rect x="2.6" y="-3.6" width="2.4" height="1.3" rx=".5" fill="#2A2A2A"/>'
            '<rect x="-5.6" y="2.3" width="2.4" height="1.3" rx=".5" fill="#2A2A2A"/><rect x="2.6" y="2.3" width="2.4" height="1.3" rx=".5" fill="#2A2A2A"/>'
            f'<rect x="-7" y="-3.1" width="14" height="6.2" rx="2.2" fill="{WALK_TOP}"/>'
            '<path d="M1.2 -2.5 Q3.6 -2.3 4 0 Q3.6 2.3 1.2 2.5 Z" fill="#CFE0EE"/>'
            '<path d="M-3.4 -2.4 Q-4.8 0 -3.4 2.4 L-5 2.2 Q-5.8 0 -5 -2.2 Z" fill="#CFE0EE"/>'
            '<rect x="-3" y="-2.5" width="4" height="5" rx=".8" fill="#4A6A9C"/></g>')


def car_trip():
    """至 by road: a car drives through a town's streets to the X at the end of a lane."""
    road = "#F7F4EC"
    streets = [[(-20, 66), (120, 66)], [(-20, 24), (120, 24)], [(18, -5), (18, 105)],
               [(56, -5), (56, 105)], [(96, -5), (96, 66)]]
    st = "".join(f'<path d="M{" L".join(f"{x} {y}" for x, y in seg)}" stroke="{road}" stroke-width="12" fill="none"/>' for seg in streets)
    parks = ('<rect x="25" y="31" width="24" height="28" rx="2" fill="#C9D6B2"/>'
             + "".join(f'<circle cx="{x}" cy="{y}" r="3" fill="#B3C59A"/>' for x, y in ((31, 38), (42, 41), (35, 51), (44, 53))))
    scenery = f'<rect x="{-WIDE:g}" width="{100 + 2 * WIDE:g}" height="100" rx="12" fill="#DDD6C8"/>{parks}{st}'
    pts = [(-22, 66), (56, 66), (56, 24), (96, 24), (96, 54)]
    return map_trip("#DDD6C8", scenery, pts, car_top(), _dot("#7C9BC8", 1.2), r=9, gap=15)


def boat_top():
    """A small boat from above, bow to +x, a wake fanning out behind."""
    return ('<g transform="scale(1.3)"><path d="M-9 -4.5 Q-13 -6 -16 -8 M-9 4.5 Q-13 6 -16 8" fill="none" stroke="#F4F8FA" stroke-width="1.2" stroke-linecap="round" opacity=".85"/>'
            '<path d="M-9 -4 H2 Q8 -3.6 11 0 Q8 3.6 2 4 H-9 Q-10 0 -9 -4 Z" fill="#F7F3EA" stroke="#5E6B78" stroke-width=".8"/>'
            f'<rect x="-6" y="-2.4" width="6.5" height="4.8" rx="1" fill="{WALK_TOP}"/></g>')


def boat_trip():
    """至 by sea: a boat comes round a headland to the X on a jetty in a cove."""
    land = "#E3D8BC"
    coast = (f'<path d="M58 -5 Q62 18 80 22 Q104 26 120 18 V-5 Z" fill="{land}"/>'
             f'<path d="M120 52 Q100 50 96 62 Q94 76 104 86 Q112 92 120 92 Z" fill="{land}"/>'
             f'<path d="M-20 105 Q10 84 34 92 Q46 96 52 105 Z" fill="{land}"/>'
             f'<path d="M30 50 Q34 36 48 40 Q58 44 54 54 Q48 62 38 60 Q28 58 30 50 Z" fill="{land}"/>'
             '<circle cx="42" cy="49" r="5" fill="#C5D3A8"/><circle cx="100" cy="6" r="6" fill="#C5D3A8"/><circle cx="110" cy="74" r="6" fill="#C5D3A8"/>'
             '<rect x="86" y="66" width="12" height="3.4" fill="#A88E6A"/>')
    swell = "".join(f'<path d="M{x} {y} q3 -2 6 0 t6 0" fill="none" stroke="#D6E7EF" stroke-width=".8"/>' for x, y in ((-6, 22), (8, 70), (70, 38), (20, 30), (74, 86)))
    scenery = f'<rect x="{-WIDE:g}" width="{100 + 2 * WIDE:g}" height="100" rx="12" fill="#BCD7E4"/>{swell}{coast}'
    pts = [(-24, 14), (14, 16), (70, 56), (90, 67.7)]
    return map_trip("#BCD7E4", scenery, pts, boat_top(), _dot("#F4F8FA", 1.2), r=26, gap=25, ring=7)


def person_top():
    """A person seen from above, walking to +x: shoulders, head, feet stepping."""
    return ('<g transform="scale(2.1)">'
            '<ellipse class="pf1" cx="1.5" cy="-1.6" rx="1.5" ry=".85" fill="#2A2A2A"/><ellipse class="pf2" cx="-1.5" cy="1.6" rx="1.5" ry=".85" fill="#2A2A2A"/>'
            f'<circle class="pf2" cx="0" cy="-4.4" r=".9" fill="{SKIN}"/><circle class="pf1" cx="0" cy="4.4" r=".9" fill="{SKIN}"/>'
            f'<ellipse cx="-.3" cy="0" rx="1.9" ry="4.3" fill="{WALK_TOP}"/><circle cx=".4" cy="0" r="1.9" fill="{WALK_HAIR}"/>'
            f'<path d="M2.2 -.7 Q2.7 0 2.2 .7" fill="none" stroke="{SKIN}" stroke-width=".6"/></g>'
            '<style>.pf1{animation:pf 0.45s ease-in-out infinite alternate}.pf2{animation:pf 0.45s ease-in-out infinite alternate-reverse}'
            '@keyframes pf{from{transform:translateX(-2.4px)}to{transform:translateX(1.4px)}}'
            '@media (prefers-reduced-motion:reduce){.pf1,.pf2{animation:none}}</style>')


def walk_trip():
    """至 on foot: a walker follows a path through a park, past a pond, to the X under a tree."""
    trees = "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="#B9CB9C"/>' for x, y, r in
                    ((-6, 12, 7), (8, 6, 5), (40, 10, 6), (74, 14, 7), (110, 12, 8), (-4, 86, 6), (60, 92, 7), (112, 88, 6), (102, 34, 6)))
    pond = '<ellipse cx="36" cy="66" rx="17" ry="10" fill="#BCD7E4"/>'
    trail = "M-22 46 C0 46 6 30 24 34 S54 54 70 46 S88 30 94 50 S100 66 98 70"
    scenery = (f'<rect x="{-WIDE:g}" width="{100 + 2 * WIDE:g}" height="100" rx="12" fill="#DCE5C4"/>{pond}'
               f'<path d="{trail}" fill="none" stroke="#EADFC4" stroke-width="7" stroke-linecap="round"/>{trees}')
    # the drawn path's waypoints, close enough that the rounded route follows it
    pts = [(-22, 46), (0, 44), (12, 36), (24, 34), (38, 40), (54, 50), (70, 46), (82, 36), (92, 42), (97, 56), (98, 70)]

    def foot_mark(x, y, i, h):
        side = 1.8 if i % 2 else -1.8
        r = math.radians(h)
        return (f'<ellipse cx="{x - side * math.sin(r):.1f}" cy="{y + side * math.cos(r):.1f}" rx="1.5" ry=".8" '
                f'transform="rotate({h:.0f} {x - side * math.sin(r):.1f} {y + side * math.cos(r):.1f})" fill="#A38F6C"/>')
    return map_trip("#DCE5C4", scenery, pts, person_top(), foot_mark, r=6, travel=6, dur=9, gap=13)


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
    "arrive/car": car_trip(),
    "arrive/boat": boat_trip(),
    "arrive/walk": walk_trip(),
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
                        "en": "walk a bit, stop, walk on: 辵 (說文: now walking, now stopping), written 辶 in 道, 进, 过; it springs up at each stop"},
    "follow-behind/walk": {"cn": "后面（圈着的）那个人加快脚步，赶上前面的人：“夂”（《说文》：从后至也），“各”“冬”的上半",
                           "jp": "後ろの（丸で囲んだ）人が足を速めて、前の人に追いつく：「夂」（ふゆがしら）、「各」「冬」の上",
                           "en": "the one behind (ringed) speeds up and catches up with the one ahead: 夂 (說文: to come up from behind), the top of 各 and 冬"},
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
    "arrive/car": {"cn": "汽车开过几条街，到了打叉的地方：“至”，到达",
                   "jp": "車が何本かの通りを走って、×印の所に着く：「至」、いたる",
                   "en": "a car drives through the streets and gets to the X: 至, to arrive"},
    "arrive/boat": {"cn": "小船绕过小岛，到了码头上打叉的地方：“至”，到达",
                    "jp": "小舟が島を回って、桟橋の×印に着く：「至」、いたる",
                    "en": "a boat rounds an island and reaches the X on the jetty: 至, to arrive"},
    "arrive/walk": {"cn": "一个人沿着公园的小路走，走到打叉的地方：“至”，到达",
                    "jp": "人が公園の小道を歩いて、×印の所に着く：「至」、いたる",
                    "en": "someone walks the path through a park and reaches the X: 至, to arrive"},
})

# Each radical's page leads with its walk; 舛's footprints are the alternative.
LEADS |= {"step/walk", "stride/walk", "go-slowly/walk", "walk/stop-start", "follow-behind/walk",
          "oppose/walk", "footsteps/prints", "arrive/bird"}

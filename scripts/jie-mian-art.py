"""The screen-side pictures for /jie-mian/: one SVG per deck sentence, jie-mian/art/<key>.svg.

Drawn from a few shared parts (page, clipboard, cursor, monitor, badge …) in one style:
ink outlines, gold for the thing that changes, red for an error or a close. 160×120 each.
Edit a drawing here and re-run; picks and notes on them come from /draft/jie-mian/.

    python3 scripts/jie-mian-art.py
"""
import math
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "jie-mian" / "art"
INK, GOLD, RED, PAPER, SCR, GREEN = "#2B3A55", "#C9A227", "#C0392B", "#FFFFFF", "#EEF1F7", "#3E9B5C"
S = f'fill="none" stroke="{INK}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"'


def page(x, y, w=44, h=56, lines=4, hi=None):
    """A document with a folded corner and text lines; `hi` = index of a highlighted line."""
    f = 10
    out = [f'<path d="M{x} {y}h{w-f}l{f} {f}v{h-f}h-{w}z" fill="{PAPER}" {S[12:]}/>',
           f'<path d="M{x+w-f} {y}v{f}h{f}" {S}/>']
    for i in range(lines):
        ly = y + 20 + i * 9
        if i == hi:
            out.append(f'<rect x="{x+5}" y="{ly-4}" width="{w-12}" height="8" rx="2" fill="{GOLD}" opacity=".55"/>')
        out.append(f'<path d="M{x+7} {ly}h{w-16}" stroke="{INK}" stroke-width="2.4" stroke-linecap="round"/>')
    return "".join(out)


def scissors(cx, cy, k=1.0):
    r = 6 * k
    return (f'<circle cx="{cx-7*k}" cy="{cy+10*k}" r="{r}" {S}/><circle cx="{cx+7*k}" cy="{cy+10*k}" r="{r}" {S}/>'
            f'<path d="M{cx-4*k} {cy+5*k}L{cx+9*k} {cy-14*k}M{cx+4*k} {cy+5*k}L{cx-9*k} {cy-14*k}" {S}/>')


def clipboard(x, y, hi=False):
    return (f'<rect x="{x}" y="{y}" width="40" height="52" rx="5" fill="{PAPER}" {S[12:]}/>'
            f'<rect x="{x+11}" y="{y-5}" width="18" height="10" rx="3" fill="{GOLD}" stroke="{INK}" stroke-width="3"/>'
            + (f'<rect x="{x+7}" y="{y+18}" width="26" height="8" rx="2" fill="{GOLD}" opacity=".55"/>'
               f'<path d="M{x+9} {y+22}h22" stroke="{INK}" stroke-width="2.4" stroke-linecap="round"/>' if hi else ""))


def arrow(x1, y, x2):
    return f'<path d="M{x1} {y}H{x2}M{x2-7} {y-6}l7 6-7 6" stroke="{GOLD}" stroke-width="3.5" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'


def cursor(x, y, k=1.0):
    return (f'<path d="M{x} {y}v{26*k}l{7*k} -{6*k}l{5*k} {11*k}l{5*k} -{2*k}l-{5*k} -{11*k}h{10*k}z" '
            f'fill="{PAPER}" stroke="{INK}" stroke-width="2.6" stroke-linejoin="round"/>')


def monitor(x, y, w=96, h=62, fill=SCR):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="{fill}" {S[12:]}/>'
            f'<path d="M{x+w/2} {y+h}v10M{x+w/2-18} {y+h+10}h36" {S}/>')


def bin_(x, y):
    return (f'<path d="M{x} {y+8}h34M{x+11} {y+8}v-5h12v5M{x+4} {y+8}l3 34h20l3-34" {S}/>'
            f'<path d="M{x+13} {y+17}v18M{x+21} {y+17}v18" stroke="{INK}" stroke-width="2.4" stroke-linecap="round"/>')


def badge(x, y, mark, color=RED):
    """A round badge: x (error), ok (done) or q (are you sure?)."""
    if mark == "q":
        return (f'<circle cx="{x}" cy="{y}" r="14" fill="{color}"/>'
                f'<text x="{x}" y="{y+7}" text-anchor="middle" font: font-family="Arial, sans-serif" font-weight="700" '
                f'font-size="21" fill="{PAPER}">?</text>').replace(" font: ", " ")
    d = {"x": f"M{x-6} {y-6}l12 12M{x+6} {y-6}l-12 12", "ok": f"M{x-6} {y}l4 5 8-10"}[mark]
    return f'<circle cx="{x}" cy="{y}" r="13" fill="{color}"/><path d="{d}" stroke="{PAPER}" stroke-width="3.4" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'


def bar(x, y, w, frac, color=GOLD):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="10" rx="5" fill="{PAPER}" stroke="{INK}" stroke-width="2.6"/>'
            f'<rect x="{x+2}" y="{y+2}" width="{(w-4)*frac:.0f}" height="6" rx="3" fill="{color}"/>')


def floppy(x, y, w=40):
    k = w / 40
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{w}" rx="{4*k}" fill="{INK}"/>'
            f'<rect x="{x+9*k}" y="{y}" width="{20*k}" height="{12*k}" fill="{PAPER}"/><rect x="{x+22*k}" y="{y+2*k}" width="{4*k}" height="{8*k}" fill="{INK}"/>'
            f'<rect x="{x+7*k}" y="{y+20*k}" width="{26*k}" height="{16*k}" rx="{2*k}" fill="{PAPER}"/>')


def close_btn(x, y, w=34):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{w}" rx="6" fill="{RED}"/>'
            f'<path d="M{x+w*.3} {y+w*.3}L{x+w*.7} {y+w*.7}M{x+w*.7} {y+w*.3}L{x+w*.3} {y+w*.7}" stroke="{PAPER}" stroke-width="4" stroke-linecap="round"/>')


def speaker(x, y):
    return f'<path d="M{x} {y+12}h10l14-12v40l-14-12h-10z" fill="{PAPER}" {S[12:]}/>'


ART = {
    # pairs: the screen side
    "cut-02": page(14, 30, hi=1) + scissors(80, 52) + arrow(96, 60, 112) + clipboard(116, 34, hi=True),
    "paste-02": clipboard(10, 34, hi=True) + arrow(58, 60, 78) + page(90, 30, hi=2)
                + f'<path d="M128 46v14" stroke="{RED}" stroke-width="2.6"/>',
    "drag-02": page(12, 18, w=34, h=44, lines=3)
               + f'<path d="M48 44C80 30 100 50 112 70" stroke="{GOLD}" stroke-width="3" fill="none" stroke-dasharray="5 6" stroke-linecap="round"/>'
               + cursor(66, 34) + bin_(110, 66),
    "unload-02": monitor(32, 12)
                 + "".join(f'<rect x="{50+i*16}" y="{26+(i%2)*6}" width="12" height="12" rx="2" fill="{GOLD}" stroke="{INK}" stroke-width="2" opacity="{1-i*.22:.2f}"/>' for i in range(4))
                 + bar(46, 54, 68, .3, RED),
    "save-02": floppy(22, 40) + arrow(72, 60, 96) + close_btn(106, 43),
    "open-02": page(52, 26, w=50, h=64, lines=4) + badge(102, 84, "x"),
    "click-01": f'<path d="M30 40c0-16 10-26 26-26s26 10 26 26v34c0 16-10 26-26 26s-26-10-26-26z" fill="{PAPER}" {S[12:]}/>'
                f'<path d="M30 40c0-16 10-26 26-26v34H30z" fill="{GOLD}" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/>'
                f'<path d="M56 14v34M30 48h52" {S}/>'
                + f'<circle cx="112" cy="50" r="10" fill="none" stroke="{GOLD}" stroke-width="2.6"/><circle cx="112" cy="50" r="20" fill="none" stroke="{GOLD}" stroke-width="2" opacity=".5"/>'
                + cursor(112, 50, .9),
    "pause-01": monitor(32, 12)
                + f'<path d="M48 64l16-18 12 10 16-20 20 28z" fill="{INK}" opacity=".18"/>'
                + f'<circle cx="80" cy="43" r="19" fill="{PAPER}" stroke="{INK}" stroke-width="3"/><rect x="72" y="34" width="5" height="18" rx="1.5" fill="{INK}"/><rect x="83" y="34" width="5" height="18" rx="1.5" fill="{INK}"/>',
    "bright-02": (f'<path d="M98 30L136 18v64L98 92z" fill="#DCEBFF" {S[12:]}/>'          # a screen, turned toward the face
                  f'<path d="M98 34L44 46v26l54 16z" fill="#BFD8FF" opacity=".55"/>'          # its glare
                  + "".join(f'<path d="M{90-8*i} {44+12*i}l-14 {(i-1)*3}" stroke="#6FA4E8" stroke-width="3" stroke-linecap="round"/>' for i in range(3))
                  + f'<path d="M136 82l6 16h-24" {S}/>'
                  + f'<circle cx="34" cy="62" r="20" fill="{PAPER}" {S[12:]}/>'                  # the face, wincing
                  + f'<path d="M24 56l6 3-6 3M44 56l-6 3 6 3M26 74q4-4 8 0t8 0" {S}/>'
                  # a raised hand shielding the eyes: palm toward the screen, fingers up
                  + f'<path d="M58 78V52a3.5 3.5 0 0 1 7 0v-6a3.5 3.5 0 0 1 7 0v4a3.5 3.5 0 0 1 7 0v24c0 8-6 12-12 12h-2c-4 0-6-3-7-8z" fill="#F3E6BE" {S[12:]}/>'),
    "copy-01": (page(14, 30, lines=4)
                + f'<rect x="17" y="45" width="38" height="16" rx="2" fill="none" stroke="{GOLD}" stroke-width="2.6" stroke-dasharray="4 3"/>'
                + f'<rect x="70" y="50" width="14" height="16" rx="2" fill="{PAPER}" stroke="{INK}" stroke-width="2.4"/>'
                + f'<rect x="75" y="45" width="14" height="16" rx="2" fill="{PAPER}" stroke="{INK}" stroke-width="2.4"/>'
                + arrow(94, 58, 108) + page(112, 30, lines=4, hi=1)),
    "delete-01": page(20, 30, w=34, h=44, lines=3) + arrow(60, 56, 84) + bin_(96, 34) + badge(136, 28, "q", GOLD),
    "quit-01": (f'<path d="M40 16h44v88H40z" fill="{PAPER}" {S[12:]}/><path d="M84 16l-20 10v86l20-8" fill="{SCR}" {S[12:]}/>'
                + arrow(96, 60, 132) + badge(130, 26, "q", GOLD)),
    "shut-01": (f'<rect x="20" y="18" width="120" height="84" rx="6" fill="{SCR}" {S[12:]}/><path d="M20 38h120" {S}/>'
                + f'<rect x="114" y="21" width="22" height="14" rx="3" fill="{RED}"/><path d="M121 24l8 8M129 24l-8 8" stroke="{PAPER}" stroke-width="2.6" stroke-linecap="round"/>'
                + cursor(126, 30, .8) + badge(80, 70, "q", GOLD)),
    "load-01": "".join(f'<circle cx="{80+30*math.cos(k*math.pi/4):.1f}" cy="{58+30*math.sin(k*math.pi/4):.1f}" r="6" fill="{GOLD}" opacity="{(k+1)/8:.2f}"/>'
                       for k in range(8)),
    "download-01": (f'<path d="M36 18v36M22 42l14 14 14-14" stroke="{GOLD}" stroke-width="5" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
                    + f'<path d="M12 64v18h48V64" {S}/>'
                    + arrow(70, 60, 90)                                                            # then install:
                    + f'<path d="M100 48l22-10 22 10v32l-22 10-22-10z" fill="#F3E6BE" {S[12:]}/><path d="M100 48l22 10 22-10M122 58v32" {S}/>'
                    + badge(140, 86, "ok", GREEN)),
    "update-01": f'<path d="M50 48a32 32 0 0 1 58-14M110 72a32 32 0 0 1-58 14" stroke="{GOLD}" stroke-width="5" fill="none" stroke-linecap="round"/>'
                 + f'<path d="M110 20v16H94M50 100V84h16" stroke="{GOLD}" stroke-width="5" fill="none" stroke-linecap="round" stroke-linejoin="round"/>',
    "mute-01": speaker(40, 40) + f'<path d="M84 44l24 32M108 44l-24 32" stroke="{RED}" stroke-width="4.5" stroke-linecap="round"/>',
    "password-01": (f'<rect x="12" y="58" width="72" height="44" rx="6" fill="{GOLD}" {S[12:]}/><path d="M26 58V42a22 22 0 0 1 44 0v16" {S}/>'
                    + f'<rect x="90" y="66" width="60" height="26" rx="5" fill="{PAPER}" stroke="{RED}" stroke-width="3"/>'
                    + "".join(f'<circle cx="{102+i*12}" cy="79" r="3.5" fill="{INK}"/>' for i in range(4))
                    + badge(146, 64, "x")),
    # a window with two pages in it: you are on page 2 (gold); back takes you to page 1
    "back-01": (f'<rect x="12" y="12" width="136" height="96" rx="6" fill="{SCR}" {S[12:]}/><path d="M12 32h136" {S}/>'
                + f'<circle cx="26" cy="22" r="7" fill="{GOLD}"/><path d="M29 22h-7M25 18l-4 4 4 4" stroke="{PAPER}" stroke-width="2.2" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
                + page(26, 46, w=40, h=52, lines=3)
                + f'<rect x="94" y="46" width="40" height="52" rx="2" fill="{PAPER}" stroke="{GOLD}" stroke-width="4"/>'
                + "".join(f'<path d="M101 {64+i*9}h26" stroke="{INK}" stroke-width="2.4" stroke-linecap="round"/>' for i in range(3))
                + f'<path d="M110 42C104 34 84 34 74 42M80 36l-6 6 8 2" stroke="{GOLD}" stroke-width="3.5" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'),
}

for key, body in ART.items():
    (OUT / f"{key}.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 160 120" role="img" aria-label="{key}">{body}</svg>\n')
print(len(ART), "svgs")

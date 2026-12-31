"""letters: the skeletons. One drawing per character, in centre lines, that any Pen can
draw. Widths and positions come from the pen, so a heavy condensed style and a thin
typewriter style share the same construction and still look like different typefaces.
"""
import math

from typekit import Glyph, both, ellipse, polygon, rect

DRAW = {}


def glyph(*chars):
    def keep(fn):
        for c in chars:
            DRAW[c] = fn
        return fn
    return keep


def draw(ch, pen):
    g = Glyph(pen)
    fn = DRAW[ch]
    fn(pen, g) if fn.__code__.co_argcount == 2 else fn(pen, g, ch)
    return g.path()


def mix(a, b, t): return a + (b - a) * t


def D(g, x0, y0, a0, x1, y1, a1, kind="auto", m=1.0, cut0=None, cut1=None):
    """A diagonal given by the edges it must touch. a = -1: x is the left end of the level
    cut, 1: the right end, 0: its middle. cut0, cut1: the width of a cut, set outright."""
    p = g.p
    c0, c1 = float(x0), float(x1)
    for _ in range(12):
        ang = math.atan2(y1 - y0, c1 - c0)
        s = abs(math.sin(ang))
        h0 = cut0 / 2 if cut0 is not None else p.thick(ang, y0, kind) * m / 2 / s
        h1 = cut1 / 2 if cut1 is not None else p.thick(ang, y1, kind) * m / 2 / s
        c0, c1 = x0 - a0 * h0, x1 - a1 * h1
    g.d(c0, y0, c1, y1, kind, m, cut0, cut1)
    return lambda y: c0 + (c1 - c0) * (y - y0) / (y1 - y0)


def _under(g, line):
    """Trim the last stroke to the lower right side of a rising line."""
    g.parts[-1] = both(g.parts[-1], polygon([(line(-400), -400), (3000, -400), (3000, 1200), (line(1200), 1200)]))


def ring(g, x0, y0, x1, y1, k=None, over=True, kind="auto"):
    p = g.p
    o = p.o if over else 0
    ym = (y0 + y1) / 2
    xl, xr = x0 + p.s(ym) / 2, x1 - p.s(ym) / 2
    yb, yt = p.lo(y0 - o), p.hi(y1 + o)
    xm, ym = (xl + xr) / 2, (yb + yt) / 2
    g.c([(xr, ym, 90), (xm, yt, 180), (xl, ym, 270), (xm, yb, 0)], kind, closed=True, k=k)


# ------------------------------------------------------------------ capitals
@glyph("A")
def _(p, g):
    w, C = p.w(660), p.cap
    if p.contrast:
        a = D(g, 0, 0, -1, w / 2 + p.s(C) * .10, C, 1, "thin")
        b = D(g, w, 0, 1, w / 2 - p.s(C) * .55, C, -1, "thick")
    else:
        a = D(g, 0, 0, -1, w / 2, C, 0)
        b = D(g, w, 0, 1, w / 2, C, 0)
    y = C * p.flag("a_bar", 0.27)
    g.h(y, a(y), b(y))
    g.foot(a(0), 0, kind="thin")
    g.foot(b(0), 0)


@glyph("B")
def _(p, g):
    w, C = p.w(605), p.cap
    xs, yt, yb, ym = p.s(0) / 2, p.hi(C), p.lo(0), C * 0.525
    x1, x2 = w * .95 - p.s(C * .75) / 2, w - p.s(C * .25) / 2
    xa = xs + (x2 - xs) * .46
    g.v(xs, 0, C)
    g.c([(xs, yt, 0), (xa, yt, 0), (x1, (yt + ym) / 2, 270), (xa, ym, 180), (xs, ym, 180)])
    g.c([(xs, ym, 0), (xa, ym, 0), (x2, (ym + yb) / 2, 270), (xa, yb, 180), (xs, yb, 180)])
    g.foot(xs, 0, right=False)
    g.head(xs, C, right=False)


def _round_open(p, w, y0, y1, hook=.19):
    o = p.o
    xl, xr = p.s((y0 + y1) / 2) / 2, w - p.s((y0 + y1) / 2) * .46
    yb, yt = p.lo(y0 - o), p.hi(y1 + o)
    return xl, xr, yb, yt, xl + (xr - xl) * .53, yt - yb


@glyph("C")
def _(p, g):
    w, C = p.w(640), p.cap
    xl, xr, yb, yt, xm, H = _round_open(p, w, 0, C)
    if p.serif == "hair":
        g.c([(xr, yt - .24 * H, 100), (xm, yt, 180), (xl, (yt + yb) / 2, 270), (xm, yb, 0), (xr + p.s(0) * .3, yb + .24 * H, 78)],
            prof=[p.b(0), p.b(0), p.s(0), p.b(0), p.b(0)])
        g.arm(xr + p.s(0) * .42, C + p.o, False, C * .30)
        return
    g.c([(xr, yt - .19 * H, 114), (xm, yt, 180), (xl, (yt + yb) / 2, 270), (xm, yb, 0), (xr, yb + .19 * H, 66)])
    if p.serif:
        g.arm(xr + p.s(0) * .6, C, False, C * .30)


@glyph("D")
def _(p, g):
    w, C = p.w(660), p.cap
    xs, yt, yb = p.s(0) / 2, p.hi(C), p.lo(0)
    xr = w - p.s(C / 2) / 2
    xa = xs + (xr - xs) * .38
    g.v(xs, 0, C)
    g.c([(xs, yt, 0), (xa, yt, 0), (xr, (yt + yb) / 2, 270), (xa, yb, 180), (xs, yb, 180)])
    g.foot(xs, 0, right=False)
    g.head(xs, C, right=False)


@glyph("E", "F")
def _(p, g, ch):
    w, C = p.w(515 if ch == "E" else 490), p.cap
    xs = p.s(0) / 2
    ym = C * (.53 if ch == "E" else .50)
    g.v(xs, 0, C)
    g.h(p.hi(C), xs, w * .97)
    g.h(ym, xs, w * .88)
    g.arm(w * .97, C, False)
    if p.serif == "hair":
        g.poly((w * .88 - 60, ym), (w * .88 - 8, ym + 78), (w * .88 + 6, ym + 78), (w * .88 + 6, ym - 78), (w * .88 - 8, ym - 78))
    elif p.serif:
        g.v(w * .88 - p.serif_t / 2, ym - 62, ym + 62)
    if ch == "E":
        g.h(p.lo(0), xs, w)
        g.arm(w, 0, True, p.flag("arm", 150) * 1.12)
        g.foot(xs, 0, right=False)
    else:
        g.foot(xs, 0)
    g.head(xs, C, right=False)


@glyph("G")
def _(p, g):
    w, C = p.w(675), p.cap
    xl, xr, yb, yt, xm, H = _round_open(p, w, 0, C)
    yh = C * .42
    if p.serif == "hair":
        xr = w - p.s(0) / 2
        g.c([(xr, yt - .24 * H, 100), (xm, yt, 180), (xl, (yt + yb) / 2, 270), (xm, yb, 0), (xr, yb + .2 * H, 60)],
            prof=[p.b(0), p.b(0), p.s(0), p.b(0), p.b(0)])
        g.arm(xr + p.s(0) * .3, C + p.o, False, C * .30)
        g.v(xr, .04 * C, yh)
        g.foot(xr, yh, up=True)
        return
    xr = w - p.s(C * .25) / 2
    g.c([(xr - .01 * w, yt - .19 * H, 114), (xm, yt, 180), (xl, (yt + yb) / 2, 270), (xm, yb, 0), (xr, .30 * C, 90), (xr, yh, 90)])
    g.h(yh, xm + .04 * w, xr + p.s(yh) / 2)
    if p.serif:
        g.arm(xr + p.s(0) * .4, C, False, C * .30)


@glyph("H")
def _(p, g):
    w, C = p.w(660), p.cap
    a, b = p.s(0) / 2, w - p.s(0) / 2
    g.v(a, 0, C)
    g.v(b, 0, C)
    g.h(C * p.flag("h_bar", .5), a, b)
    for x in (a, b):
        g.foot(x)
        g.head(x, C)


@glyph("I")
def _(p, g):
    x = p.s(0) / 2
    g.v(x, 0, p.cap)
    g.foot(x)
    g.head(x, p.cap)


@glyph("J")
def _(p, g):
    w, C = p.w(455), p.cap
    xr, xl, yb = w - p.s(C * .3) / 2, p.s(C * .15) * .42, p.lo(-p.o)
    xm = xl + (xr - xl) * .46
    g.c([(xr, C, 270), (xr, .29 * C, 270), (xm, yb, 180), (xl, yb + C * p.flag("hook_j", .135), 118)], ball1=1)
    g.head(xr, C)


@glyph("K")
def _(p, g):
    w, C = p.w(665), p.cap
    xs = p.s(0) / 2
    g.v(xs, 0, C)
    arm = D(g, xs - p.s(0) * .16, .09 * C, 0, w * .955, C, 1, "thin", .94)
    g.clip(x0=xs)
    y = .56 * C
    D(g, arm(y), y, 0, w, 0, 1, "thick")
    _under(g, arm) if p.contrast else g.clip(x0=xs)
    g.foot(xs)
    g.head(xs, C)
    if p.serif:
        g.head(arm(C), C, kind="thin")
        g.foot(w - p.s(0) * .62)


@glyph("L")
def _(p, g):
    w, C = p.w(490), p.cap
    xs = p.s(0) / 2
    g.v(xs, 0, C)
    g.h(p.lo(0), xs, w)
    g.arm(w, 0, True, p.flag("arm", 150) * 1.2)
    g.foot(xs, right=False)
    g.head(xs, C)


@glyph("M")
def _(p, g):
    w, C = p.w(830), p.cap
    a, b = (p.t(0) if p.contrast else p.s(0)) / 2, w - p.s(0) / 2
    yv = C * p.flag("m_vertex", .10)
    g.v(a, 0, C, "thin")
    g.v(b, 0, C)
    xv = w * .5
    h = (p.t(C) if p.contrast else p.s(C)) / 2
    ha = p.s(C) / 2
    m = p.flag("m_diag", .84)
    D(g, a - h, C, -1, xv, yv, 0, "thick", 1.0 if p.contrast else m)
    D(g, b + ha, C, 1, xv, yv, 0, "thin", 1.0 if p.contrast else m)
    if p.serif:
        g.foot(a, kind="thin")
        g.foot(b)
        g.head(a, C, right=False, kind="thin")
        g.head(b, C, left=False)


@glyph("N")
def _(p, g):
    w, C = p.w(690), p.cap
    a, b = (p.t(0) if p.contrast else p.s(0)) / 2, w - (p.t(0) if p.contrast else p.s(0)) / 2
    g.v(a, 0, C, "thin")
    g.v(b, 0, C, "thin")
    h = (p.t if p.contrast else p.s)
    D(g, a - h(C) / 2, C, -1, b + h(0) / 2, 0, 1, "thick", .98)
    if p.serif:
        g.foot(a, kind="thin")
        g.head(a, C, right=False, kind="thin")
        g.head(b, C, kind="thin")


@glyph("O")
def _(p, g):
    ring(g, 0, 0, p.w(705), p.cap)


@glyph("P")
def _(p, g):
    w, C = p.w(590), p.cap
    xs, yt, ym = p.s(0) / 2, p.hi(C), C * .41
    xr = w - p.s(C * .7) / 2
    xa = xs + (xr - xs) * .48
    g.v(xs, 0, C)
    g.c([(xs, yt, 0), (xa, yt, 0), (xr, (yt + ym) / 2, 270), (xa, ym, 180), (xs, ym, 180)])
    g.foot(xs)
    g.head(xs, C, right=False)


@glyph("Q")
def _(p, g):
    w, C = p.w(705), p.cap
    ring(g, 0, 0, w, C)
    if p.contrast:
        g.c([(w * .46, .20 * C, 20), (w * .74, .02 * C, 300), (w * 1.02, -.13 * C, 0)], prof=[p.b(0), p.s(0) * .8, p.b(0)])
        return
    t = p.thick(-.8, 0, "auto") * .84
    x, y = w * .565, .325 * C
    g.c([(x, y, 312), (x + .62 * C, y - .62 * C * math.tan(math.radians(48)), 312)], kind=t)
    g.clip(y0=0 if p.flag("hang") else -.045 * C, x1=w * 1.03)


@glyph("R")
def _(p, g):
    w, C = p.w(640), p.cap
    xs, yt, ym = p.s(0) / 2, p.hi(C), C * .455
    xr = w * .955 - p.s(C * .7) / 2
    xa = xs + (xr - xs) * .48
    g.v(xs, 0, C)
    g.c([(xs, yt, 0), (xa, yt, 0), (xr, (yt + ym) / 2, 270), (xa, ym, 180), (xs, ym, 180)])
    D(g, xa - p.s(ym) * .10, ym, 0, w, 0, 1, "thick", .98)
    g.foot(xs)
    g.head(xs, C, right=False)
    if p.serif:
        g.foot(w - p.s(0) * .55, left=False)


def _ess(p, g, w, y0, y1):
    o = p.o
    sm = p.s((y0 + y1) / 2)
    xl, xr = sm * .5, w - sm * .5
    yb, yt = p.lo(y0 - o), p.hi(y1 + o)
    H, xm = yt - yb, (xl + xr) / 2
    k = p.flag("s_k", max(p.k, .56))
    h1, h0 = p.flag("hook_t", .15), p.flag("hook_b", .16)
    a1, a0 = p.flag("hook_ta", 122), p.flag("hook_ba", 122)
    n = [(xr - .03 * w, yt - h1 * H, a1), (xm, yt, 180), (xl + .02 * w, yb + .755 * H, 270), (xm, yb + .515 * H, p.flag("s_ang", -20)),
         (xr, yb + .265 * H, 270), (xm, yb, 180), (xl - .02 * w, yb + h0 * H, a0)]
    if p.contrast:
        t, s = p.b(y0), p.s(y0)
        g.c(n, prof=[t, t, s * .52, s * .98, s * .52, t, t], k=k)
        g.arm(w - .02 * w, y1 + o, False, (y1 - y0) * .32)
        g.poly((.02 * w + 104, y0 - o), (.02 * w, y0 - o), (.02 * w - 6, y0 + (y1 - y0) * .32), (.02 * w + 16, y0 + (y1 - y0) * .32),
               (.02 * w + 46, y0 + (y1 - y0) * .13))
        return
    m = p.flag("s_spine", 1.0)
    g.c(n, k=k) if m == 1.0 else g.c(n, k=k, prof=[p.thick(math.radians(a), y, "auto") * (m if i == 3 else 1) for i, (x, y, a) in enumerate(n)])
    if p.serif:
        g.arm(w - .02 * w + p.serif_t * .4, y1, False, (y1 - y0) * .26)
        g.parts.append(rect(.02 * w - p.serif_t * .4, y0, .02 * w + p.serif_t * .6, y0 + (y1 - y0) * .26))


@glyph("S")
def _(p, g):
    _ess(p, g, p.w(575), 0, p.cap)


@glyph("T")
def _(p, g):
    w, C = p.w(600), p.cap
    g.h(p.hi(C), 0, w)
    g.v(w / 2, 0, C)
    g.foot(w / 2)
    if p.serif:
        g.arm(w, C, False)
        if p.serif == "hair":
            g.poly((104, C), (0, C), (-6, C - 150), (16, C - 150), (46, C - 63))
        else:
            g.parts.append(rect(0, C - p.flag("arm", 150), p.serif_t, C))


@glyph("U")
def _(p, g):
    w, C = p.w(650), p.cap
    a, b = p.s(0) / 2, w - (p.t(0) if p.contrast else p.s(0)) / 2
    yb, xm = p.lo(-p.o), (a + b) / 2
    y = .34 * C
    prof = [p.s(0), p.s(0), p.b(0) * 1.3, p.t(0), p.t(0)] if p.contrast else None
    g.c([(a, C, 270), (a, y, 270), (xm, yb, 0), (b, y, 90), (b, C, 90)], prof=prof)
    g.head(a, C)
    g.head(b, C, kind="thin")


@glyph("V", "v")
def _(p, g, ch):
    w, H = (p.w(665), p.cap) if ch == "V" else (p.w(530), p.x)
    m = 1.0 if p.contrast else p.flag("v_m", .90)
    a = D(g, 0, H, -1, w / 2, 0, 0, "thick", m)
    b = D(g, w, H, 1, w / 2, 0, 0, "thin", m)
    g.head(a(H), H)
    g.head(b(H), H, kind="thin")


@glyph("W", "w")
def _(p, g, ch):
    w, H = (p.w(960), p.cap) if ch == "W" else (p.w(800), p.x)
    m = .94 if p.contrast else p.flag("w_m", .84)
    q, r, c = w * .285, w * .715, w / 2
    a = D(g, 0, H, -1, q, 0, 0, "thick", m)
    D(g, c, H * p.flag("w_mid", 1.0), 0, q, 0, 0, "thin", m)
    D(g, c, H * p.flag("w_mid", 1.0), 0, r, 0, 0, "thick", m)
    b = D(g, w, H, 1, r, 0, 0, "thin", m)
    g.head(a(H), H)
    g.head(b(H), H, kind="thin")


@glyph("X", "x")
def _(p, g, ch):
    w, H = (p.w(655), p.cap) if ch == "X" else (p.w(540), p.x)
    i = w * .025
    a = D(g, i, H, -1, w, 0, 1, "thick", .97)
    b = D(g, w - i, H, 1, 0, 0, -1, "thin", .97)
    if p.serif:
        g.head(a(H), H)
        g.foot(a(0))
        g.head(b(H), H, kind="thin")
        g.foot(b(0), kind="thin")


@glyph("Y")
def _(p, g):
    w, C = p.w(645), p.cap
    y = .38 * C
    cut = None if p.contrast else p.s(y)
    a = D(g, 0, C, -1, w / 2, y, 0, "thick", .96, cut1=p.s(y))
    b = D(g, w, C, 1, w / 2, y, 0, "thin", .96, cut1=cut)
    g.v(w / 2, 0, y + 2)
    g.foot(w / 2)
    g.head(a(C), C)
    g.head(b(C), C, kind="thin")


@glyph("Z", "z")
def _(p, g, ch):
    w, H = (p.w(585), p.cap) if ch == "Z" else (p.w(455), p.x)
    g.h(p.hi(H), .03 * w, w * .98)
    g.h(p.lo(0), 0, w)
    D(g, 0, 0, -1, w * .98, H, 1, "thick", .96)
    if p.serif:
        r = p.flag("arm", 150) * (1 if ch == "Z" else .72)
        g.arm(w, 0, True, r)
        if p.serif == "hair":
            g.poly((.03 * w + 90, H), (.03 * w, H), (.03 * w - 6, H - r), (.03 * w + 16, H - r), (.03 * w + 40, H - r * .42))
        else:
            g.parts.append(rect(.03 * w, H - r, .03 * w + p.serif_t, H))


# ------------------------------------------------------------------ lowercase
def _bowl(p, g, xs, xr, y0, y1, flip=False, flat=False):
    """The bowl of b, d, p, q, g: it leaves the stem thin and comes back thin.
    flat: it lands level on the baseline beside the stem (b, d)."""
    yt, yb = p.hi(y1 + p.o), p.lo(y0 - (0 if flat else p.o))
    H, ym, xm = yt - yb, (yt + yb) / 2, xs + (xr - xs) * .55
    f = p.flag("join_drop", .30)
    if not flip:
        n = [(xs, yt - f * H, 64), (xm, yt, 0), (xr, ym, 270), (xm, yb, 180)]
        n.append((xs, yb, 180) if flat else (xs, yb + f * H, 116))
    else:
        n = [(xs, yt - f * H, 116), (xm, yt, 180), (xr, ym, 270), (xm, yb, 0)]
        n.append((xs, yb, 0) if flat else (xs, yb + f * H, 64))
    g.c(n, m0=p.join, m1=1.0 if flat else p.join, reach=.24)


def _arch(p, g, xs, xr, H, foot=0):
    yt = p.hi(H + p.o)
    xm = xs + (xr - xs) * .56
    g.c([(xs, yt - .36 * H, 66), (xm, yt, 0), (xr, .60 * H, 270), (xr, foot, 270)], m0=p.join, reach=.20)


@glyph("a")
def _(p, g):
    flat = p.flag("flat", True) and not p.serif
    if p.flag("single_a"):
        w = p.w(530)
        xs, xl = w - p.s(0) / 2, p.s(p.x / 2) / 2
        g.v(xs, 0, p.x)
        _bowl(p, g, xs, xl, 0, p.x, flip=True, flat=flat)
        g.foot(xs, left=False)
        return
    w, X = p.w(505), p.x
    xr, xl = w - p.s(0) / 2, p.s(X * .3) / 2
    yt, yb = p.hi(X + p.o), p.lo(0 if flat else -p.o)
    xm, yc = xl + (xr - xl) * .47, X * .575
    g.c([(xl + .035 * w, yt - p.flag("hook_a", .17) * X, 58), (xm, yt, 0), (xr, X * .60, 270), (xr, 0, 270)], ball0=1,
        prof=[p.b(X), p.b(X), p.s(X * .6), p.s(0)] if p.contrast else None)
    g.c([(xr, yc, 180), (xm + .06 * w, yc, 180), (xl, (yc + yb) / 2, 270), (xm - .02 * w, yb, 0),
         (xr, yb, 0) if flat else (xr, X * .25, 52)], m1=1.0 if flat else p.join, reach=.2)
    g.foot(xr, left=False)


@glyph("b")
def _(p, g):
    w = p.w(545)
    xs, xr = p.s(0) / 2, w - p.s(p.x / 2) / 2
    g.v(xs, 0, p.asc)
    _bowl(p, g, xs, xr, 0, p.x, flat=p.flag("flat", True))
    g.head(xs, p.asc, right=False)


@glyph("c")
def _(p, g):
    w, X = p.w(475), p.x
    xl, xr, yb, yt, xm, H = _round_open(p, w, 0, X)
    prof = [p.b(0), p.b(0), p.s(0), p.b(0), p.b(0)] if p.contrast else None
    g.c([(xr, yt - .20 * H, 116), (xm, yt, 180), (xl, (yt + yb) / 2, 270), (xm, yb, 0), (xr, yb + .20 * H, 64)], prof=prof, ball0=1)


@glyph("d")
def _(p, g):
    w = p.w(545)
    xs, xl = w - p.s(0) / 2, p.s(p.x / 2) / 2
    g.v(xs, 0, p.asc)
    _bowl(p, g, xs, xl, 0, p.x, flip=True, flat=p.flag("flat", True) and not p.serif)
    g.head(xs, p.asc, right=False)
    g.foot(xs, left=False)


@glyph("e")
def _(p, g):
    w, X = p.w(525), p.x
    xl, xr = p.s(X * .5) / 2, w - p.s(X * .65) / 2
    yb, yt = p.lo(-p.o), p.hi(X + p.o)
    H, ye = yt - yb, X * .505
    t = p.b(ye) * p.flag("e_bar", .92)
    xm = (xl + xr) / 2
    n = [(xr, ye - t / 2, 90), (xm, yt, 180), (xl, (yt + yb) / 2, 270), (xm + .02 * w, yb, 0),
         (xr + .015 * w, yb + p.flag("hook_e", .15) * H, 52)]
    if p.contrast:
        g.c(n, prof=[p.s(0) * .8, p.b(0), p.s(0), p.b(0), p.b(0)])
    else:
        g.c(n)
    g.h(ye, xl, xr, t)


@glyph("f")
def _(p, g):
    w, A = p.w(355), p.asc
    xs = p.w(120) + p.s(0) * .28
    yt = p.hi(A)
    r = max(p.w(125), p.s(A) * .9)
    g.c([(w, yt, 180), (xs + r * .92, yt, 180), (xs, yt - r, 270), (xs, 0, 270)], ball0=0)
    if p.ball:
        g.dot(w, yt - p.ball * .32, p.ball * .5)
    g.h(p.hi(p.x), 0, w * .92)
    g.foot(xs)


@glyph("g")
def _(p, g):
    w, X = p.w(540), p.x
    xs, xl = w - p.s(0) / 2, p.s(X / 2) / 2
    yd = p.lo(p.desc)
    _bowl(p, g, xs, xl, 0, X, flip=True)
    g.c([(xs, X, 270), (xs, 0, 270), (xl + (xs - xl) * .44, yd, 180),
         (xl - .02 * w, yd + abs(p.desc) * p.flag("hook_g", .22), 142)],
        prof=[p.s(X), p.s(0), p.b(0) * 1.2, p.b(0)] if p.contrast else None, ball1=1)


@glyph("h", "n")
def _(p, g, ch):
    w = p.w(520)
    a, b = p.s(0) / 2, w - p.s(0) / 2
    H = p.asc if ch == "h" else p.x
    g.v(a, 0, H)
    _arch(p, g, a, b, p.x)
    g.head(a, H, right=False)
    g.foot(a)
    g.foot(b)


def _dot(p, g, x):
    r = p.flag("dot", .60) * p.s(p.x)
    g.dot(x, p.flag("dot_y", p.asc - r * .9), r)


@glyph("i")
def _(p, g):
    x = p.s(0) / 2
    g.v(x, 0, p.x)
    _dot(p, g, x)
    g.head(x, p.x, right=False)
    g.foot(x)


@glyph("j")
def _(p, g):
    xs = p.w(215) - p.s(0) / 2 + 40
    yd = p.lo(p.desc)
    g.c([(xs, p.x, 270), (xs, 0, 270), (xs - p.w(158), yd, 180), (xs - p.w(205), yd, 180)], ball1=0,
        prof=[p.s(0), p.s(0), p.b(0), p.b(0)] if p.contrast else None)
    if p.ball:
        g.dot(xs - p.w(200), yd + p.ball * .32, p.ball * .5)
    _dot(p, g, xs)
    g.head(xs, p.x, right=False)


@glyph("k")
def _(p, g):
    w, X = p.w(545), p.x
    xs = p.s(0) / 2
    g.v(xs, 0, p.asc)
    arm = D(g, xs - p.s(0) * .16, .06 * X, 0, w * .95, X, 1, "thin", .92)
    g.clip(x0=xs)
    y = .57 * X
    D(g, arm(y), y, 0, w, 0, 1, "thick", .96)
    _under(g, arm) if p.contrast else g.clip(x0=xs)
    g.head(xs, p.asc, right=False)
    g.foot(xs)
    if p.serif:
        g.head(arm(X), X, kind="thin")
        g.foot(w - p.s(0) * .62)


@glyph("l")
def _(p, g):
    x = p.s(0) / 2
    g.v(x, 0, p.asc)
    g.head(x, p.asc, right=False)
    g.foot(x)


@glyph("m")
def _(p, g):
    w = p.w(820)
    a, c = p.s(0) / 2, w - p.s(0) / 2
    b = (a + c) / 2
    g.v(a, 0, p.x)
    _arch(p, g, a, b, p.x)
    _arch(p, g, b, c, p.x)
    g.head(a, p.x, right=False)
    for x in (a, b, c):
        g.foot(x, left=x == a or not p.flag("tight_m"), right=x == c or not p.flag("tight_m"))


@glyph("o")
def _(p, g):
    ring(g, 0, 0, p.w(545), p.x)


@glyph("p")
def _(p, g):
    w = p.w(545)
    xs, xr = p.s(0) / 2, w - p.s(p.x / 2) / 2
    g.v(xs, p.desc, p.x)
    _bowl(p, g, xs, xr, 0, p.x)
    g.head(xs, p.x, right=False)
    g.foot(xs, p.desc)


@glyph("q")
def _(p, g):
    w = p.w(545)
    xs, xl = w - p.s(0) / 2, p.s(p.x / 2) / 2
    g.v(xs, p.desc, p.x)
    _bowl(p, g, xs, xl, 0, p.x, flip=True)
    g.foot(xs, p.desc)


@glyph("r")
def _(p, g):
    w, X = p.w(385), p.x
    xs, yt = p.s(0) / 2, p.hi(X + p.o * .5)
    g.v(xs, 0, X)
    if p.ball:
        g.c([(xs, yt - .34 * X, 66), (w * .84, yt, 0)], m0=p.join, reach=.5)
        g.dot(w * .86, yt - p.ball * .34, p.ball * .5)
    else:
        g.c([(xs, yt - .36 * X, 64), (w * .86, yt, 0), (w, yt, 0)], m0=p.join, reach=.5)
    g.head(xs, X, right=False)
    g.foot(xs)


@glyph("s")
def _(p, g):
    _ess(p, g, p.w(455), 0, p.x)


@glyph("t")
def _(p, g):
    w, X = p.w(360), p.x
    xs = p.w(108) + p.s(0) * .28
    yb = p.lo(-p.o)
    r = max(p.w(130), p.s(0) * .80)
    top = X * p.flag("t_top", 1.30)
    g.c([(xs, top, 270), (xs, r + yb, 270), (xs + r, yb, 0), (w, yb, 0)] if not p.ball else
        [(xs, top, 270), (xs, r + yb, 270), (xs + r * .95, yb, 0), (w, yb + .16 * X, 62)],
        prof=([p.s(0), p.s(0), p.b(0), p.b(0)] if p.contrast else None))
    g.h(p.hi(X), 0, w * .97)


@glyph("u")
def _(p, g):
    w, X = p.w(520), p.x
    a, b = p.s(0) / 2, w - p.s(0) / 2
    flat = p.flag("flat", True) and not p.serif
    yb = p.lo(0 if flat else -p.o)
    g.c([(a, X, 270), (a, .42 * X, 270), (a + (b - a) * .44, yb, 0), (b, yb, 0) if flat else (b, yb + .34 * X, 64)],
        m1=1.0 if flat else p.join, reach=.2)
    g.v(b, 0, X)
    g.head(a, X, right=False)
    g.head(b, X, right=False)
    g.foot(b, left=False)


@glyph("y")
def _(p, g):
    w, X = p.w(525), p.x
    m = 1.0 if p.contrast else p.flag("v_m", .90)
    xe = p.w(110)
    if p.contrast or p.ball:
        a = D(g, 0, X, -1, w / 2, 0, 0, "thick")
        b = D(g, w, X, 1, xe + p.w(28), p.desc * .92, 0, "thin")
        g.dot(xe, p.desc + p.ball * .5, p.ball * .5)
    else:
        a = D(g, 0, X, -1, w / 2, 0, 0, "thick", m)
        b = D(g, w, X, 1, w / 2, 0, 0, "thin", m)
        D(g, w / 2, 0, 0, b(p.desc), p.desc, 0, "thin", m)
    g.head(a(X), X)
    g.head(b(X), X, kind="thin")


# ------------------------------------------------------------------ figures
@glyph("0")
def _(p, g):
    ring(g, 0, 0, p.w(600), p.cap, k=max(p.k, .58))


@glyph("1")
def _(p, g):
    C = p.cap
    xs = p.w(210) + p.s(0) * .30
    g.v(xs, 0, C)
    if p.contrast:
        g.d(xs - p.w(150), C * .80, xs, C, "thin")
    else:
        D(g, xs - p.w(215), C * .70, -1, xs + p.s(C) * .3, C, 1, "auto", .92)
    g.foot(xs)


@glyph("2")
def _(p, g):
    w, C = p.w(560), p.cap
    xl, xr = p.s(C * .75) / 2, w * .965 - p.s(C * .7) / 2
    yt, yb = p.hi(C + p.o), p.lo(0)
    xm = xl + (xr - xl) * .48
    prof = [p.b(0), p.b(0), p.s(0), p.b(0) * 1.4] if p.contrast else None
    g.c([(xl, C * .745, 78), (xm, yt, 0), (xr, C * .685, 270), (p.s(0) * .46, yb, 224)], prof=prof, ball0=1)
    g.h(yb, 0, w)
    g.arm(w, 0, True, 130)


@glyph("3")
def _(p, g):
    w, C = p.w(560), p.cap
    x1, x2, xl = w * .95 - p.s(C * .75) / 2, w - p.s(C * .25) / 2, p.s(C * .2) / 2
    yt, yb, ym = p.hi(C + p.o), p.lo(-p.o), C * .53
    xm = xl + (x2 - xl) * .46
    pa = [p.b(0), p.b(0), p.s(0), p.b(0)] if p.contrast else None
    pb = [p.b(0), p.s(0), p.b(0), p.b(0)] if p.contrast else None
    g.c([(xl + .02 * w, C * .80, 62), (xm, yt, 0), (x1, (yt + ym) / 2, 270), (xm, ym, 180)], prof=pa, ball0=1)
    g.c([(xm, ym, 0), (x2, (ym + yb) / 2, 270), (xm, yb, 180), (xl - .02 * w, yb + C * p.flag("hook_3", .115), 128)], prof=pb, ball1=1)
    g.h(ym, xm - .13 * w, xm + 2)


@glyph("4")
def _(p, g):
    w, C = p.w(610), p.cap
    xs, y = w * .70, C * .235
    g.v(xs, 0, C)
    g.h(y, 0, w)
    D(g, 0, y - p.b(y) / 2, -1, xs + p.s(C) / 2, C, 1, "thin", .92)
    g.foot(xs)


@glyph("5")
def _(p, g):
    w, C = p.w(560), p.cap
    x5 = w * .10 + p.s(C) * .5
    xr, xl = w - p.s(C * .3) / 2, p.s(C * .2) / 2
    yb = p.lo(-p.o)
    g.h(p.hi(C), x5, w * .93)
    pr = [p.b(0), p.b(0), p.s(0), p.b(0), p.b(0)] if p.contrast else None
    yt = C * .615
    y5 = yt - p.b(yt) * .5 - .055 * C
    g.c([(x5, y5 + p.b(y5) * .46, 36), (xl + (xr - xl) * .52, yt, 0), (xr, C * .315, 270), (xl + (xr - xl) * .46, yb, 180),
         (xl - .02 * w, yb + C * p.flag("hook_3", .115), 128)], prof=pr, ball1=1, m0=.62, reach=.16)
    g.clip(x0=x5 - (p.t(y5) if p.contrast else p.s(y5)) / 2 if not p.contrast else -9e3)
    g.v(x5, y5, C, "thin")


@glyph("6", "9")
def _(p, g, ch):
    w, C = p.w(585), p.cap
    if ch == "6":
        xl, xr = p.s(C * .32) / 2, w - p.s(C * .30) / 2
        yb, yt, yc = p.lo(-p.o), p.hi(C + p.o), p.hi(C * .63)
        xm = (xl + xr) / 2
        n = [(w * .93 - p.s(C) * .3, C * .82, 122), (w * .54, yt, 180), (xl, C * .345, 270), (xm, yb, 0), (xr, (yb + yc) / 2, 90),
             (xm, yc, 180), (xl, C * .37, 246)]
    else:
        xl, xr = p.s(C * .70) / 2, w - p.s(C * .68) / 2
        yb, yt, yc = p.lo(-p.o), p.hi(C + p.o), p.lo(C * .37)
        xm = (xl + xr) / 2
        n = [(w * .07 + p.s(0) * .14, yb + C * p.flag("hook_3", .115), 308), (w * .46, yb, 0), (xr, C * .655, 90), (xm, yt, 180), (xl, (yt + yc) / 2, 270),
             (xm, yc, 0), (xr, C * .63, 66)]
    b, s = p.b(0), p.s(0)
    g.c(n, prof=[b, b, s, b, s * .9, b, b] if p.contrast else None, ball0=1, m1=p.join, reach=.12)


@glyph("7")
def _(p, g):
    w, C = p.w(550), p.cap
    g.h(p.hi(C), 0, w)
    D(g, w * .14, 0, -1, w, C, 1, "thick", .98)
    if p.serif == "hair":
        g.poly((104, C), (0, C), (-6, C - 150), (16, C - 150), (46, C - 63))
    elif p.serif:
        g.parts.append(rect(0, C - p.flag("arm", 150), p.serif_t, C))


@glyph("8")
def _(p, g):
    w, C = p.w(590), p.cap
    ym = C * .53
    ring(g, .04 * w, ym - p.b(ym) / 2 + p.o, .96 * w, C)
    ring(g, 0, 0, w, ym + p.b(ym) / 2 - p.o)


# ------------------------------------------------------------------ signs
def _r(p): return p.flag("dot", .60) * p.s(0)


@glyph(".")
def _(p, g): g.dot(_r(p), _r(p) - 4, _r(p))


@glyph(",")
def _(p, g):
    r = _r(p)
    g.dot(r, r - 4, r)
    g.poly((r * .55, r * .6), (r * 2, r * .9), (r * 1.05, -r * 1.55), (r * .25, -r * 1.55))


@glyph(":")
def _(p, g):
    r = _r(p)
    g.dot(r, r - 4, r)
    r2 = p.flag("dot", .60) * p.s(p.x)
    g.dot(r, p.x - r2, r2)


@glyph(";")
def _(p, g):
    DRAW[","](p, g)
    r2 = p.flag("dot", .60) * p.s(p.x)
    g.dot(_r(p), p.x - r2, r2)


@glyph("!")
def _(p, g):
    r, C = _r(p) * p.flag("mark_dot", 1.0), p.cap
    top, low = p.s(C) * 1.10, p.s(C * .3) * .66
    if p.flag("hang"):
        top, low = p.s(C), p.s(C * .3)
    y = r * 2 + C * .075
    g.poly((r - low / 2, y), (r + low / 2, y), (r + top / 2, C), (r - top / 2, C))
    g.dot(r, r - 4, r)


@glyph("?")
def _(p, g):
    w, C = p.w(500), p.cap
    r = _r(p) * p.flag("mark_dot", 1.0)
    xl, xr = p.s(C * .8) / 2, w - p.s(C * .7) / 2
    yt = p.hi(C + p.o)
    xm = xl + (xr - xl) * .48
    prof = [p.b(0), p.b(0), p.s(0), p.s(0) * .45] if p.contrast else None
    y = r * 2 + C * .075
    g.c([(xl, C * .78, 74), (xm, yt, 0), (xr, C * .745, 270), (xm, y, 270)], prof=prof, ball0=1)
    g.dot(xm, r - 4, r)


def _tick(p, g, x, m=1.0):
    C, t = p.cap, p.s(p.cap) * m
    t2 = p.s(C * .66) * m * (1.0 if p.flag("hang") else .7)
    g.poly((x - t2 / 2, C * .64), (x + t2 / 2, C * .64), (x + t / 2, C), (x - t / 2, C))


@glyph("'")
def _(p, g): _tick(p, g, p.s(p.cap) / 2)


@glyph('"')
def _(p, g):
    t = p.s(p.cap)
    _tick(p, g, t / 2)
    _tick(p, g, t / 2 + t + max(46, t * .42))


def _curl(p, g, x, up):
    """One curly quote. up: it opens (6), otherwise it closes (9)."""
    C = p.cap
    r = max(56, p.flag("dot", .60) * p.s(C) * 1.12)
    if up:
        cy = C * .70
        g.dot(x + r, cy, r)
        g.poly((x, cy), (x + r * 1.5, cy + r * .8), (x + r * 1.95, C), (x + r * 1.05, C))
    else:
        cy = C - r
        g.dot(x + r, cy, r)
        g.poly((x + r * 2, cy), (x + r * .5, cy - r * .8), (x + r * .05, C * .64), (x + r * .95, C * .64))
    return x + r * 2 + max(34, r * .5)


@glyph("\u2018")
def _(p, g): _curl(p, g, 0, True)


@glyph("\u2019")
def _(p, g): _curl(p, g, 0, False)


@glyph("\u201c")
def _(p, g): _curl(p, g, _curl(p, g, 0, True), True)


@glyph("\u201d")
def _(p, g): _curl(p, g, _curl(p, g, 0, False), False)


@glyph("-", "\u2013", "\u2014", "_", "\u2022", "\u00b7")
def _(p, g, ch):
    if ch in "\u2022\u00b7":
        r = _r(p) * (1.25 if ch == "\u2022" else .9)
        g.dot(r, p.x * .5, r)
        return
    w = p.w({"-": 270, "\u2013": 460, "\u2014": 800, "_": 520}[ch])
    y = -p.b(0) * .9 if ch == "_" else p.x * .5
    g.h(y, 0, w)


@glyph("\u2026")
def _(p, g):
    r = _r(p)
    for i in range(3):
        g.dot(r + i * (2 * r + 78), r - 4, r)


@glyph("/", "\\")
def _(p, g, ch):
    w, C = p.w(430), p.cap
    a, b = (0, w) if ch == "/" else (w, 0)
    D(g, a, -40, -1 if ch == "/" else 1, b, C + 40, 1 if ch == "/" else -1, "auto", .8)


@glyph("|")
def _(p, g): g.v(p.s(0) / 2, p.desc, p.asc)


@glyph("(", ")")
def _(p, g, ch):
    w, C = p.w(290), p.cap
    y0, y1, ym = -110, C + 60, (C - 50) / 2
    t = (p.s(ym) if not p.contrast else p.s(ym) * .7)
    m = t / 2
    n = [(w, y1, 218), (m, ym, 270), (w, y0, 322)]
    if ch == ")":
        n = [(0, y1, 322), (w - m, ym, 270), (0, y0, 218)]
    g.c(n, prof=[t * .55, t, t * .55] if p.contrast else None)


@glyph("[", "]")
def _(p, g, ch):
    w, C = p.w(270), p.cap
    y0, y1 = -110, C + 60
    x = p.s(0) / 2 if ch == "[" else w - p.s(0) / 2
    g.v(x, y0, y1)
    g.h(p.hi(y1), 0, w)
    g.h(p.lo(y0), 0, w)


@glyph("+", "=", "\u00d7")
def _(p, g, ch):
    w, y = p.w(480), p.cap * .44
    if ch == "\u00d7":
        h = w * .42
        D(g, w * .06, y - h, -1, w * .94, y + h, 1, "auto", .86)
        D(g, w * .06, y + h, -1, w * .94, y - h, 1, "auto", .86)
        return
    if ch == "+":
        g.h(y, 0, w)
        g.v(w / 2, y - w / 2, y + w / 2)
    else:
        gap = p.b(y) * .5 + 42
        g.h(y + gap, 0, w)
        g.h(y - gap, 0, w)


@glyph("<", ">")
def _(p, g, ch):
    w, y, h = p.w(470), p.cap * .44, p.cap * .30
    a, b = (w, 0) if ch == "<" else (0, w)
    s = 1 if ch == "<" else -1
    D(g, a, y + h, s, b, y - p.b(y) * .16, -s, "auto", .84)
    D(g, a, y - h, s, b, y + p.b(y) * .16, -s, "auto", .84)


@glyph("*")
def _(p, g):
    r, C = p.w(170), p.cap
    cx, cy = r, C - r
    t = p.b(C) * p.flag("star", .9) + 14
    for a in (90, 210, 330):
        dx, dy = r * math.cos(math.radians(a)), r * math.sin(math.radians(a))
        nx, ny = -dy / r * t / 2, dx / r * t / 2
        g.poly((cx - dx + nx, cy - dy + ny), (cx + dx + nx, cy + dy + ny), (cx + dx - nx, cy + dy - ny), (cx - dx - nx, cy - dy - ny))


@glyph("&")
def _(p, g):
    w, C = p.w(690), p.cap
    xl = p.s(C * .25) / 2
    yt, yb = p.hi(C + p.o), p.lo(-p.o)
    # one line: from the foot at the right, up the diagonal, round the head, back down and round the bowl
    dx, dy = w * .90 - w * .27, C * .70
    a = math.degrees(math.atan2(dy, -dx))
    x0, y0 = w * .90 + dx * .25, -dy * .25
    n = [(x0, y0, a), (w * .285, C * .685, a), (w * .43, yt, 0), (w * .60, C * .80, 270), (w * .34, C * .475, 212),
         (xl * .92, C * .235, 270), (w * .37, yb, 0), (w * .90, C * .40, 66)]
    if p.contrast:
        t, s = p.b(0), p.s(0)
        g.c(n, prof=[s, s, t, s * .5, t * 1.6, s, t, t])
    else:
        g.c(n, mul=[1, 1, 1, 1, .92, .80, .96, .96])
    # the foot is cut level on the baseline, the bowl keeps its overshoot
    g.cut(rect(w * .52, -9e2, 9e3, 0))


@glyph("@")
def _(p, g):
    w, C = p.w(860), p.cap
    t = p.s(C / 2) * .50
    y0, y1 = -.10 * C, C
    m = t / 2
    cx, cy = w / 2, (y0 + y1) / 2
    g.c([(w * .80, y0 + .10 * C, 205), (cx, y0 + m, 180), (m, cy, 90), (cx, y1 - m, 0), (w - m, cy + .02 * C, 270), (w * .80, C * .235, 180),
         (w * .685, C * .36, 90), (w * .685, C * .66, 90)], kind=t)
    r = w * .185
    q = [(w * .685, cy, 90), (w * .50, cy + r * 1.05, 180), (w * .315, cy, 270), (w * .50, cy - r * 1.05, 0)]
    g.c(q, kind=t, closed=True)


@glyph("#")
def _(p, g):
    w, C = p.w(640), p.cap
    m = .74
    for x in (.30, .66):
        D(g, w * (x - .06), 0, 0, w * (x + .10), C, 0, "auto", m)
    t = p.b(C * .5) * .86
    g.h(C * .665, w * .04, w, t)
    g.h(C * .335, 0, w * .96, t)


@glyph("$")
def _(p, g):
    w, C = p.w(575), p.cap
    _ess(p, g, w, 0, C)
    t = p.s(C / 2) * .52
    for a, b in ((p.hi(C), C + 88), (-88, p.lo(0))):
        g.parts.append(rect(w / 2 - t / 2, a, w / 2 + t / 2, b))


@glyph("%")
def _(p, g):
    w, C = p.w(860), p.cap
    t = p.s(C / 2) * .56
    rx, ry = w * .205, C * .245
    for cx, cy in ((rx, C - ry), (w - rx, ry)):
        a, b = rx - t / 2, ry - t / 2
        g.c([(cx + a, cy, 90), (cx, cy + b, 180), (cx - a, cy, 270), (cx, cy - b, 0)], kind=t, closed=True)
    D(g, w * .22, 0, 0, w * .78, C, 0, "auto", .56)


@glyph("\u20ac")
def _(p, g):
    w, C = p.w(660), p.cap
    xl, xr, yb, yt, xm, H = _round_open(p, w, 0, C)
    xl += w * .09
    prof = [p.b(0), p.b(0), p.s(0), p.b(0), p.b(0)] if p.contrast else None
    g.c([(xr, yt - .17 * H, 118), (xm + .05 * w, yt, 180), (xl, (yt + yb) / 2, 270), (xm + .05 * w, yb, 0), (xr, yb + .17 * H, 60)], prof=prof)
    t = p.b(C * .5) * .68
    g.h(C * .60, 0, w * .66, t)
    g.h(C * .40, 0, w * .62, t)


@glyph("\u00a3")
def _(p, g):
    w, C = p.w(590), p.cap
    xs, yt = w * .30, p.hi(C + p.o)
    prof = [p.b(0), p.b(0), p.s(0), p.s(0), p.b(0)] if p.contrast else None
    g.c([(w * .92 - p.s(C) * .3, C * .79, 110), (w * .60, yt, 180), (xs, C * .70, 270), (xs, C * .32, 270), (w * .10, p.lo(0), 215)], prof=prof, ball0=1)
    g.h(p.lo(0), w * .04, w)
    g.h(C * .43, 0, w * .72, p.b(C * .43) * .86)


@glyph("\u00a1", "\u00bf")
def _(p, g, ch):
    from typekit import turned
    base = draw("!" if ch == "\u00a1" else "?", p)
    x0, y0, x1, y1 = base.bounds
    g.parts.append(turned(base, 180, (x0 + x1) / 2, p.x / 2))


@glyph("^", "`", "~")
def _(p, g, ch):
    C = p.cap
    if ch == "^":
        w = p.w(420)
        D(g, 0, C * .64, -1, w / 2, C, 0, "auto", .74)
        D(g, w, C * .64, 1, w / 2, C, 0, "auto", .74)
    elif ch == "`":
        t = p.s(C) if p.flag("hang") else p.s(C) * .9
        g.poly((0, C), (t * 1.25, C), (t * 1.25 + 74, C * .80), (t * .55 + 74, C * .80))
    else:
        w, y, t = p.w(480), C * .44, p.b(C * .44) * .88
        g.c([(t / 2, y - 34, 66), (w * .29, y + 36, 0), (w * .71, y - 36, 0), (w - t / 2, y + 34, 66)], kind=t)


@glyph("{", "}")
def _(p, g, ch):
    w, C = p.w(330), p.cap
    y0, y1 = -110, C + 60
    yt, yb, ym = p.hi(y1), p.lo(y0), (y0 + y1) / 2
    s = 1 if ch == "{" else -1
    x = lambda v: v * w if s > 0 else w - v * w
    r = (y1 - y0) * .15
    a, b = (180, 0) if s > 0 else (0, 180)
    g.c([(x(1), yt, a), (x(.52), yt - r, 270), (x(.52), ym + r, 270), (x(0), ym, a)])
    g.c([(x(0), ym, b), (x(.52), ym - r, 270), (x(.52), yb + r, 270), (x(1), yb, b)])


CAPS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
LOWER = "abcdefghijklmnopqrstuvwxyz"
FIGURES = "0123456789"
SIGNS = ".,:;!?'\"\u2018\u2019\u201c\u201d-\u2013\u2014_\u2022\u00b7\u2026/\\|()[]+=\u00d7<>*&@#$%\u20ac\u00a3\u00a1\u00bf^`~{}"

"""typekit: a small drawing kit for display fonts.

A letter is a list of strokes (centre lines). A Pen decides how thick a stroke is at
each point, from its direction and its height on the page. The kit turns the strokes
into closed outlines, fits clean cubic curves to them and merges everything into one
shape. No outline is taken from any existing font.

Needs fontTools and skia-pathops.
"""
import math

import pathops
from pathops import PathOp

KAPPA = 0.5523


# ------------------------------------------------------------------ vectors
def vadd(a, b): return (a[0] + b[0], a[1] + b[1])
def vsub(a, b): return (a[0] - b[0], a[1] - b[1])
def vmul(a, k): return (a[0] * k, a[1] * k)
def vdot(a, b): return a[0] * b[0] + a[1] * b[1]
def vcross(a, b): return a[0] * b[1] - a[1] * b[0]
def vlen(a): return math.hypot(a[0], a[1])


def vunit(a):
    n = math.hypot(a[0], a[1])
    return (a[0] / n, a[1] / n) if n else (0.0, 0.0)


def deg(a): return (math.cos(math.radians(a)), math.sin(math.radians(a)))


# ------------------------------------------------------------------ curves
def bez(c, t):
    m = 1 - t
    a, b, d, e = m * m * m, 3 * m * m * t, 3 * m * t * t, t * t * t
    return (a * c[0][0] + b * c[1][0] + d * c[2][0] + e * c[3][0],
            a * c[0][1] + b * c[1][1] + d * c[2][1] + e * c[3][1])


def bez1(c, t):
    m = 1 - t
    a, b, d = 3 * m * m, 6 * m * t, 3 * t * t
    return (a * (c[1][0] - c[0][0]) + b * (c[2][0] - c[1][0]) + d * (c[3][0] - c[2][0]),
            a * (c[1][1] - c[0][1]) + b * (c[2][1] - c[1][1]) + d * (c[3][1] - c[2][1]))


def bez2(c, t):
    m = 1 - t
    return (6 * m * (c[2][0] - 2 * c[1][0] + c[0][0]) + 6 * t * (c[3][0] - 2 * c[2][0] + c[1][0]),
            6 * m * (c[2][1] - 2 * c[1][1] + c[0][1]) + 6 * t * (c[3][1] - 2 * c[2][1] + c[1][1]))


def _velocity(th, ph):
    st, ct, sf, cf = math.sin(th), math.cos(th), math.sin(ph), math.cos(ph)
    num = 2 + math.sqrt(2) * (st - sf / 16) * (sf - st / 16) * (ct - cf)
    den = 3 * (1 + 0.5 * (math.sqrt(5) - 1) * ct + 0.5 * (3 - math.sqrt(5)) * cf)
    return num / den


def segment(n0, n1, k=KAPPA):
    """The curve between two nodes (x, y, direction in degrees). k is the roundness:
    0.5523 is an ellipse, larger is squarer."""
    p0, p1, d0, d1 = (n0[0], n0[1]), (n1[0], n1[1]), deg(n0[2]), deg(n1[2])
    ch = vsub(p1, p0)
    L = vlen(ch)
    if abs(vcross(d0, ch)) < 1e-6 * L and abs(vcross(d1, ch)) < 1e-6 * L:
        return ("L", p0, p1)
    if abs(vdot(d0, d1)) < 1e-9:
        h0, h1 = k * abs(vdot(ch, d0)), k * abs(vdot(ch, d1))
        return ("C", p0, vadd(p0, vmul(d0, h0)), vsub(p1, vmul(d1, h1)), p1)
    a = math.atan2(ch[1], ch[0])
    th, ph = math.radians(n0[2]) - a, a - math.radians(n1[2])
    th, ph = (th + math.pi) % (2 * math.pi) - math.pi, (ph + math.pi) % (2 * math.pi) - math.pi
    s = k / KAPPA
    return ("C", p0, vadd(p0, vmul(d0, L * _velocity(th, ph) * s)),
            vsub(p1, vmul(d1, L * _velocity(ph, th) * s)), p1)


def _fit_once(pts, u, t0, t1):
    p0, p3 = pts[0], pts[-1]
    c00 = c01 = c11 = x0 = x1 = 0.0
    for q, t in zip(pts, u):
        m = 1 - t
        b0, b1, b2, b3 = m * m * m, 3 * m * m * t, 3 * m * t * t, t * t * t
        a0, a1 = vmul(t0, b1), vmul(t1, -b2)
        r = (q[0] - p0[0] * (b0 + b1) - p3[0] * (b2 + b3), q[1] - p0[1] * (b0 + b1) - p3[1] * (b2 + b3))
        c00 += vdot(a0, a0)
        c01 += vdot(a0, a1)
        c11 += vdot(a1, a1)
        x0 += vdot(a0, r)
        x1 += vdot(a1, r)
    det = c00 * c11 - c01 * c01
    L = vlen(vsub(p3, p0))
    if abs(det) > 1e-9:
        al, ar = (x0 * c11 - x1 * c01) / det, (c00 * x1 - c01 * x0) / det
    else:
        al = ar = L / 3
    if al < 0.02 * L or ar < 0.02 * L:
        al = ar = L / 3
    return (p0, vadd(p0, vmul(t0, al)), vsub(p3, vmul(t1, ar)), p3)


def fit(pts, t0, t1, tol=0.7, depth=0):
    """Schneider's curve fit: the fewest cubics through pts within tol units."""
    if len(pts) == 2:
        d = vlen(vsub(pts[1], pts[0])) / 3
        return [(pts[0], vadd(pts[0], vmul(t0, d)), vsub(pts[1], vmul(t1, d)), pts[1])]
    acc = [0.0]
    for a, b in zip(pts, pts[1:]):
        acc.append(acc[-1] + vlen(vsub(b, a)))
    if acc[-1] < 1e-6:
        return []
    u = [a / acc[-1] for a in acc]
    best = None
    for _ in range(10):
        c = _fit_once(pts, u, t0, t1)
        err, at = 0.0, len(pts) // 2
        for i, (q, t) in enumerate(zip(pts, u)):
            e = vlen(vsub(bez(c, t), q))
            if e > err:
                err, at = e, i
        if best is None or err < best[0]:
            best = (err, at, c)
        if err < tol:
            return [c]
        nu = []
        for q, t in zip(pts, u):
            d, d1, d2 = vsub(bez(c, t), q), bez1(c, t), bez2(c, t)
            den = vdot(d1, d1) + vdot(d, d2)
            nu.append(min(1.0, max(0.0, t - vdot(d, d1) / den)) if abs(den) > 1e-9 else t)
        u = nu
    if depth > 6 or len(pts) < 5:
        return [best[2]]
    at = min(max(best[1], 2), len(pts) - 3)
    tm = vunit(vsub(pts[at + 1], pts[at - 1]))
    return fit(pts[:at + 1], t0, tm, tol, depth + 1) + fit(pts[at:], tm, t1, tol, depth + 1)


# ------------------------------------------------------------------ shapes
def polygon(pts):
    p = pathops.Path()
    p.moveTo(*pts[0])
    for q in pts[1:]:
        p.lineTo(*q)
    p.close()
    return p


def rect(x0, y0, x1, y1):
    return polygon([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])


def chopped(pts, cuts):
    """What is left of a polygon (a list of points) after straight cuts. A cut is (nx, ny, h):
    it keeps the side where nx * x + ny * y <= h."""
    for nx, ny, h in cuts:
        out = []
        for a, b in zip(pts, pts[1:] + pts[:1]):
            da, db = a[0] * nx + a[1] * ny - h, b[0] * nx + b[1] * ny - h
            if da <= 0:
                out.append(a)
            if (da < 0) != (db < 0) and da != db:
                t = da / (da - db)
                out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
        pts = out
    return pts


def ellipse(cx, cy, rx, ry, k=KAPPA):
    p = pathops.Path()
    p.moveTo(cx + rx, cy)
    p.cubicTo(cx + rx, cy + ry * k, cx + rx * k, cy + ry, cx, cy + ry)
    p.cubicTo(cx - rx * k, cy + ry, cx - rx, cy + ry * k, cx - rx, cy)
    p.cubicTo(cx - rx, cy - ry * k, cx - rx * k, cy - ry, cx, cy - ry)
    p.cubicTo(cx + rx * k, cy - ry, cx + rx, cy - ry * k, cx + rx, cy)
    p.close()
    return p


def union(paths):
    """Merged one at a time: Skia's batch builder cancels overlaps when a ring meets a
    shape drawn the other way round."""
    out = None
    for p in paths:
        if p is None:
            continue
        out = pathops.simplify(p, fix_winding=True, keep_starting_points=False) if out is None else \
            pathops.op(out, p, PathOp.UNION, fix_winding=True, keep_starting_points=False)
    return cubic(out) if out is not None else pathops.Path()


def minus(a, b): return cubic(pathops.op(a, b, PathOp.DIFFERENCE, fix_winding=True, keep_starting_points=False))
def both(a, b): return cubic(pathops.op(a, b, PathOp.INTERSECTION, fix_winding=True, keep_starting_points=False))


def moved(path, a=1.0, b=0.0, c=0.0, d=1.0, e=0.0, f=0.0):
    """x' = a x + c y + e,  y' = b x + d y + f"""
    out = pathops.Path()
    pen = out.getPen()
    t = lambda q: (a * q[0] + c * q[1] + e, b * q[0] + d * q[1] + f)
    for verb, pts in path.segments:
        pts = [t(q) for q in pts]
        if verb == "moveTo":
            pen.moveTo(pts[0])
        elif verb == "lineTo":
            pen.lineTo(pts[0])
        elif verb == "curveTo":
            pen.curveTo(*pts)
        elif verb == "qCurveTo":
            pen.qCurveTo(*pts)
        elif verb == "closePath":
            pen.closePath()
        elif verb == "endPath":
            pen.endPath()
    if a * d - b * c < 0:      # a mirror turns every contour round: turn them back
        out.reverse()
    return out


def shifted(path, dx, dy): return moved(path, e=dx, f=dy)


def turned(path, angle, cx=0.0, cy=0.0):
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    return moved(path, c, s, -s, c, cx - c * cx + s * cy, cy - s * cx - c * cy)


def cubic(path):
    """The same shape with every curve written as a cubic."""
    out, V, last = pathops.Path(), pathops.PathVerb, (0.0, 0.0)
    for verb, pts in path:
        if verb == V.MOVE:
            out.moveTo(*pts[0])
        elif verb == V.LINE:
            out.lineTo(*pts[0])
        elif verb == V.QUAD:
            c, e = pts
            out.cubicTo(last[0] + (c[0] - last[0]) * 2 / 3, last[1] + (c[1] - last[1]) * 2 / 3,
                        e[0] + (c[0] - e[0]) * 2 / 3, e[1] + (c[1] - e[1]) * 2 / 3, *e)
        elif verb == V.CUBIC:
            out.cubicTo(*pts[0], *pts[1], *pts[2])
        elif verb == V.CLOSE:
            out.close()
        if pts:
            last = pts[-1]
    return out


def outlined(path, width, join="miter", limit=4):
    """The outline of a shape as a line of its own, centred on the edge."""
    p = pathops.Path(path)
    j = {"miter": pathops.LineJoin.MITER_JOIN, "round": pathops.LineJoin.ROUND_JOIN,
         "bevel": pathops.LineJoin.BEVEL_JOIN}[join]
    p.stroke(width, pathops.LineCap.BUTT_CAP, j, limit)
    p.convertConicsToQuads(0.25)
    p.simplify(fix_winding=True, keep_starting_points=False)
    return cubic(p)


def grown(path, r, join="round"): return union([path, outlined(path, 2 * r, join)])
def shrunk(path, r, join="miter"): return minus(path, outlined(path, 2 * r, join))


def tidy(path, min_area=40.0):
    """Drop slivers a boolean operation can leave behind."""
    out = pathops.Path()
    pen = out.getPen()
    for c in path.contours:
        if abs(c.area) >= min_area:
            c.draw(pen)
    return out


# ------------------------------------------------------------------ the pen
class Pen:
    """How a style draws. stem(y) and bar(y) give the thickness of vertical and
    horizontal strokes at height y. thin is used for the light strokes of contrast
    styles (None: the same as stem)."""

    def __init__(self, stem, bar, cap=700, x=500, asc=740, desc=-200, wf=1.0, k=0.56, over=10,
                 thin=None, contrast=False, serif=None, serif_len=60, serif_t=None, ball=0.0, join=0.62, **flags):
        self.s = stem if callable(stem) else (lambda y, v=stem: v)
        self.b = bar if callable(bar) else (lambda y, v=bar: v)
        self.t = (thin if callable(thin) else (lambda y, v=thin: v)) if thin is not None else self.s
        self.cap, self.x, self.asc, self.desc = cap, x, asc, desc
        self.wf, self.k, self.o = wf, k, over
        self.contrast, self.serif, self.serif_len = contrast, serif, serif_len
        self.serif_t = serif_t if serif_t is not None else self.b(0)
        self.ball, self.join = ball, join
        self.flags = flags

    def w(self, v): return v * self.wf

    def lo(self, y0):
        """Middle of a bar whose lower edge is y0."""
        y = y0
        for _ in range(12):
            y = y0 + self.b(y) / 2
        return y

    def hi(self, y1):
        """Middle of a bar whose upper edge is y1."""
        y = y1
        for _ in range(12):
            y = y1 - self.b(y) / 2
        return y

    def flag(self, name, default=False): return self.flags.get(name, default)

    def thick(self, ang, y, kind):
        if kind == "thick" and self.contrast:
            return self.s(y)
        if kind == "thin" and self.contrast:
            return self.t(y)
        if isinstance(kind, (int, float)):
            return float(kind)
        return math.hypot(self.s(y) * math.sin(ang), self.b(y) * math.cos(ang))


class Glyph:
    """Collects the strokes of one letter for one pen."""

    def __init__(self, pen):
        self.p, self.parts, self.holes = pen, [], []

    # -- straight strokes
    def v(self, x, y0, y1, kind="thick"):
        """Vertical stem centred on x."""
        if y0 > y1:
            y0, y1 = y1, y0
        f = (lambda y: self.p.t(y)) if (kind == "thin" and self.p.contrast) else self.p.s
        ys = [y0] + ([0.0] if y0 < 0 < y1 else []) + [y1]
        self.parts.append(polygon([(x + f(y) / 2, y) for y in ys] + [(x - f(y) / 2, y) for y in reversed(ys)]))
        return self

    def h(self, y, x0, x1, t=None):
        """Horizontal bar centred on y."""
        t = self.p.b(y) if t is None else t
        self.parts.append(rect(min(x0, x1), y - t / 2, max(x0, x1), y + t / 2))
        return self

    def d(self, x0, y0, x1, y1, kind="auto", m=1.0, cut0=None, cut1=None):
        """Diagonal with level cuts at y0 and y1; the points are the middles of the cuts.
        cut0 and cut1 give the width of a cut outright, where it has to meet another stroke."""
        ang = math.atan2(y1 - y0, x1 - x0)
        s = abs(math.sin(ang))
        h0 = (cut0 if cut0 is not None else self.p.thick(ang, y0, kind) * m / s) / 2
        h1 = (cut1 if cut1 is not None else self.p.thick(ang, y1, kind) * m / s) / 2
        self.parts.append(polygon([(x0 - h0, y0), (x0 + h0, y0), (x1 + h1, y1), (x1 - h1, y1)]))
        return self

    def clip(self, x0=-9e3, y0=-9e3, x1=9e3, y1=9e3):
        """Trim the last stroke to a box: gives it a level or upright cut."""
        self.parts[-1] = both(self.parts[-1], rect(x0, y0, x1, y1))
        return self

    # -- curved strokes
    def c(self, nodes, kind="auto", m0=1.0, m1=1.0, reach=0.4, k=None, closed=False, prof=None, mul=None, ball0=0.0, ball1=0.0):
        """A smooth stroke through nodes (x, y, direction). m0 and m1 thin the stroke at its
        two ends, fading in over `reach` of its length. prof gives a thickness per node, mul
        a factor per node on the pen's own thickness."""
        k = self.p.k if k is None else k
        segs = [segment(a, b, k) for a, b in zip(nodes, nodes[1:])]
        if closed:
            segs.append(segment(nodes[-1], nodes[0], k))
        self.parts += self._sweep(segs, kind, m0, m1, reach, closed, prof, mul)
        for n, r, sgn in ((nodes[0], ball0, 1), (nodes[-1], ball1, -1)):
            if r and self.p.ball:
                rad = r * self.p.ball / 2
                self.parts.append(ellipse(n[0], n[1], rad, rad))
        return self

    def _sweep(self, segs, kind, m0, m1, reach, closed, prof, mul=None):
        N = 40

        def ease(t): return t * t * (3 - 2 * t)

        runs, total = [], 0.0
        for s in segs:
            c = s[1:] if s[0] == "C" else (s[1], vadd(s[1], vmul(vsub(s[2], s[1]), 1 / 3)),
                                           vadd(s[1], vmul(vsub(s[2], s[1]), 2 / 3)), s[2])
            pts = [bez(c, i / N) for i in range(N + 1)]
            acc = [total]
            for a, b in zip(pts, pts[1:]):
                acc.append(acc[-1] + vlen(vsub(b, a)))
            total = acc[-1]
            runs.append((c, pts, acc))
        plain = m0 == 1.0 and m1 == 1.0 and prof is None and mul is None

        rows = []          # per run: (point, direction, half left, half right)
        for i, (c, pts, acc) in enumerate(runs):
            row = []
            for j, q in enumerate(pts):
                t = j / N
                d1, d2 = bez1(c, t), bez2(c, t)
                if vlen(d1) < 1e-6:
                    d1 = vsub(bez(c, min(1, t + 1e-3)), bez(c, max(0, t - 1e-3)))
                n = vlen(d1)
                if prof is not None:
                    a, b = prof[i], prof[(i + 1) % len(prof)]
                    w = a + (b - a) * ease(t)
                else:
                    w = self.p.thick(math.atan2(d1[1], d1[0]), q[1], kind)
                    if mul is not None:
                        a, b = mul[i], mul[(i + 1) % len(mul)]
                        w *= a + (b - a) * ease(t)
                u = acc[j] / total
                if m0 != 1.0 and u < reach:
                    w *= m0 + (1 - m0) * ease(u / reach)
                if m1 != 1.0 and u > 1 - reach:
                    w *= m1 + (1 - m1) * ease((1 - u) / reach)
                h, bend = w / 2, vcross(d1, d2) / (n ** 3)
                room = .80 / abs(bend) if abs(bend) > 1e-6 else 1e9
                tight = h * (1 + (h / room) ** 6) ** (-1 / 6)
                row.append([q, vunit(d1), h, (tight if bend > 0 else h) / h, (tight if bend < 0 else h) / h])
            rows.append(row)
        # ease the trimmed inside edge across the joints between curve pieces
        for side in (3, 4):
            if all(r[side] > .9995 for row in rows for r in row):
                continue
            flat = [r for i, row in enumerate(rows) for r in (row if i == 0 else row[1:])]
            for _ in range(4):
                v = [r[side] for r in flat]
                m = len(v)
                for i in range(m):
                    ids = [(i + k) % m if closed else min(m - 1, max(0, i + k)) for k in (-4, -3, -2, -1, 0, 1, 2, 3, 4)]
                    flat[i][side] = sum(v[x] for x in ids) / 9
            for a, b in zip(rows, rows[1:]):
                b[0][side] = a[-1][side]
            if closed:
                rows[-1][-1][side] = rows[0][0][side]

        sides = []
        for side in (1, -1):
            work = []
            for i, s in enumerate(segs):
                pts = [(q[0] - d[1] * h * (l if side > 0 else r) * side, q[1] + d[0] * h * (l if side > 0 else r) * side)
                       for q, d, h, l, r in rows[i]]
                straight = s[0] == "L" and plain and not (min(s[1][1], s[2][1]) < -1e-6 and max(s[1][1], s[2][1]) > 1e-6)
                if straight:
                    pts = [pts[0], pts[-1]]
                    t0 = t1 = vunit(vsub(pts[1], pts[0]))
                else:
                    t0 = vunit((-3 * pts[0][0] + 4 * pts[1][0] - pts[2][0], -3 * pts[0][1] + 4 * pts[1][1] - pts[2][1]))
                    t1 = vunit((3 * pts[-1][0] - 4 * pts[-2][0] + pts[-3][0], 3 * pts[-1][1] - 4 * pts[-2][1] + pts[-3][1]))
                work.append([straight, pts, t0, t1])
            pairs = list(zip(range(len(work) - 1), range(1, len(work)))) + ([(len(work) - 1, 0)] if closed else [])
            for a, b in pairs:
                ta, tb = work[a][3], work[b][2]
                if vdot(ta, tb) > 0.97:
                    t = ta if work[a][0] and not work[b][0] else tb if work[b][0] and not work[a][0] else vunit(vadd(ta, tb))
                    work[a][3], work[b][2] = t, t
            curve = []
            for straight, pts, t0, t1 in work:
                for ax in ((1, 0), (-1, 0), (0, 1), (0, -1)):      # keep level and upright exact
                    t0 = ax if vdot(t0, ax) > .99992 else t0
                    t1 = ax if vdot(t1, ax) > .99992 else t1
                if straight:
                    curve.append(("L", pts[0], pts[1]))
                else:
                    curve += [("C",) + tuple(c) for c in fit(pts, t0, t1, .55)]
            sides.append(curve)

        def rev(curve):
            return [("L", s[2], s[1]) if s[0] == "L" else ("C", s[4], s[3], s[2], s[1]) for s in reversed(curve)]

        def emit(path, curve, first):
            if first:
                path.moveTo(*curve[0][1])
            for s in curve:
                if s[0] == "L":
                    path.lineTo(*s[2])
                else:
                    path.cubicTo(*s[2], *s[3], *s[4])

        if closed:
            a, b = pathops.Path(), pathops.Path()
            emit(a, sides[0], True)
            a.close()
            emit(b, sides[1], True)
            b.close()
            big, small = (a, b) if abs(a.area) > abs(b.area) else (b, a)
            return [minus(big, small)]
        path = pathops.Path()
        emit(path, sides[1], True)
        back = rev(sides[0])
        path.lineTo(*back[0][1])
        emit(path, back, False)
        path.close()
        return [path]

    # -- details
    def dot(self, x, y, r):
        if self.p.flag("round_dots", True):
            self.parts.append(ellipse(x, y, r, r))
        else:
            self.parts.append(rect(x - r, y - r, x + r, y + r))
        return self

    def poly(self, *pts):
        self.parts.append(polygon(pts))
        return self

    def foot(self, x, y=0.0, left=True, right=True, kind="thick", up=False):
        """A serif where a stem lands. up=True: the serif hangs from its top edge instead."""
        p = self.p
        if not p.serif:
            return self
        half = (p.s(y) if kind == "thick" else p.t(y)) / 2
        a = x - half - (p.serif_len if left else 0)
        b = x + half + (p.serif_len if right else 0)
        self.parts.append(rect(a, y - p.serif_t, b, y) if up else rect(a, y, b, y + p.serif_t))
        return self

    def head(self, x, y, left=True, right=True, kind="thick"):
        return self.foot(x, y, left, right, kind, up=True)

    def arm(self, x, y, up, reach=None):
        """The upright serif at the free end of a horizontal arm. y is the arm's outer edge."""
        p = self.p
        if not p.serif:
            return self
        reach = reach or p.flag("arm", 150)
        s = 1 if up else -1
        if p.serif == "hair":
            self.poly((x - 104, y), (x, y), (x + 6, y + s * reach), (x - 16, y + s * reach),
                      (x - 46, y + s * reach * 0.42))
        else:
            self.parts.append(rect(x - p.serif_t, min(y, y + s * reach), x, max(y, y + s * reach)))
        return self

    def cut(self, path):
        self.holes.append(path)
        return self

    def path(self):
        out = union(self.parts)
        for h in self.holes:
            out = minus(out, h)
        return tidy(out)

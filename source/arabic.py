"""arabic: the Arabic skeletons. One drawing per letter and position, in centre lines, that
any Pen can draw, the same way letters.py holds the Latin ones.

An Arabic letter changes with its place in the word, so every joining letter is drawn up to
four times: alone, first, in the middle and last. A letter that joins its neighbour carries
the joining stroke far past its own body. The scissors cut it later, so a clipping keeps a
stump of the stroke that led to the next letter, the way one cut out of a printed word does.

The pen gives the measures: p.x is the height of a tooth, p.cap the height of alef, p.desc
the depth of a bowl.
"""
import math

import blackletter
from typekit import Glyph, Pen, both, chopped, ellipse, minus, polygon, rect, tidy, union

FAR = 900.0
ISOL, INIT, MEDI, FINA = "isol", "init", "medi", "fina"
DRAW = {}

DUAL = "\u0628\u062a\u062b\u062c\u062d\u062e\u0633\u0634\u0635\u0636\u0637\u0638\u0639\u063a\u0641\u0642\u0643\u0644\u0645\u0646\u0647\u064a\u0626\u0649"
RIGHT = "\u0627\u0622\u0623\u0625\u062f\u0630\u0631\u0632\u0648\u0624\u0629"
LETTERS = ("\u0621\u0622\u0623\u0624\u0625\u0626\u0627\u0628\u0629\u062a\u062b\u062c\u062d\u062e\u062f\u0630\u0631\u0632\u0633\u0634\u0635\u0636\u0637\u0638\u0639\u063a"
           "\u0641\u0642\u0643\u0644\u0645\u0646\u0647\u0648\u0649\u064a")
LAM, ALEFS = "\u0644", "\u0627\u0623\u0625\u0622"
LAM_ALEF = [LAM + a for a in ALEFS]            # written as one piece
TATWEEL = "\u0640"
FIGURES = "\u0660\u0661\u0662\u0663\u0664\u0665\u0666\u0667\u0668\u0669"
COMMA, SEMICOLON, QUESTION = "\u060c", "\u061b", "\u061f"
ABOVE = "\u064b\u064c\u064e\u064f\u0651\u0652\u0653\u0654\u0670"      # the marks that sit over a letter
BELOW = "\u064d\u0650\u0655"                                           # and under one
MARKS = "\u064b\u064c\u064d\u064e\u064f\u0650\u0651\u0652\u0653\u0654\u0655\u0670"


class Reed(Pen):
    """A reed pen cut at a slant, the pen Arabic is written with: a stroke is widest across
    the edge of the pen and a hairline along it."""

    def __init__(self, nib, edge, tilt=62.0, **kw):
        a = math.radians(tilt)
        super().__init__(math.hypot(nib * math.cos(a), edge * math.sin(a)), math.hypot(nib * math.sin(a), edge * math.cos(a)), contrast=True, **kw)
        self.nib, self.edge, self.tilt = nib, edge, a

    def thick(self, ang, y, kind):
        if isinstance(kind, (int, float)):
            return float(kind)
        return math.hypot(self.nib * math.sin(ang - self.tilt), self.edge * math.cos(ang - self.tilt))


class Broad(Pen):
    """The broad nib of blackletter.py. It writes straight from point to point, so every curve
    of a skeleton breaks into facets, and a stroke ends in the slant of the nib."""

    def __init__(self, nib, edge, tilt=42.0, **kw):
        a = math.radians(tilt)
        super().__init__(nib * math.cos(a) + edge * math.sin(a), nib * math.sin(a) + edge * math.cos(a), **kw)
        self.nib, self.edge, self.tilt = nib, edge, tilt

    def reach(self, ang, k=1.0):
        """How far the nib sticks out past a point, along a direction."""
        a = math.radians(self.tilt) - ang
        return (abs(self.nib * k * math.cos(a)) + abs(self.edge * math.sin(a))) / 2


def forms(ch):
    """The positions a letter is drawn in."""
    if ch in DUAL:
        return (ISOL, INIT, MEDI, FINA)
    if ch in RIGHT or ch in LAM_ALEF:
        return (ISOL, FINA)
    if ch == TATWEEL:
        return (MEDI,)
    return (ISOL,)


def shape(*chars):
    def keep(fn):
        for c in chars:
            DRAW[c] = fn
        return fn
    return keep


class Drawn:
    """A finished letter: its strokes, its dots and marks, and where a joining stroke leaves the body
    on each side (None: that side is free)."""

    def __init__(self, body, marks, left, right):
        self.body, self.marks, self.left, self.right = body, marks, left, right

    @property
    def path(self):
        return tidy(union([self.body, self.marks])) if self.marks is not None else self.body


class Sketch:
    """Collects the strokes of one letter in one position, for one pen."""

    def __init__(self, pen):
        p = self.p = pen
        self.g = Glyph(pen)
        self.S, self.B = p.s(0), p.b(0)
        self.yb = self.B / 2                       # the middle of a stroke that sits on the line
        self.T, self.A, self.D = float(p.x), float(p.cap), float(p.desc)
        self.r = p.flag("r", self.S * .5 + 40)     # how a stem turns into the line
        self.d = p.flag("dot", max(self.S, self.B) * .86)
        self.G = p.flag("gap", 28)
        self.eye = p.flag("eye", 50)                 # the least white a loop keeps inside
        self.rt = min(self.r, self.S * .5 + 16)      # a tooth turns tightly into the line, or its stump reads as the tail of reh
        self.ring_d = max(self.T * .92, 2 * self.S + self.eye + 4, 2 * self.B + self.eye + 4)
        self.marks = []
        self.left = self.right = None

    def w(self, v): return self.p.w(v)

    # -- strokes
    def stroke(self, nodes, t=None, wt=1.0, closed=False, free=(True, True), **kw):
        """One stroke through nodes (x, y, direction) as a finished shape. t: its thickness outright,
        wt: a share of the pen's own. free: which of its two ends stand in the open; an end that
        starts inside another stroke is not."""
        p = self.p
        if isinstance(p, Broad):
            k = wt if t is None else t / p.b(0)
            pts = [(n[0], n[1]) for n in nodes]
            if closed:
                pts.append(pts[0])
            else:                                   # pull the free ends in, so the nib stops where a flat cut would
                for (i, j), open_end in zip(((0, 1), (-1, -2)), free):
                    dx, dy = pts[j][0] - pts[i][0], pts[j][1] - pts[i][1]
                    n = math.hypot(dx, dy)
                    if n > 1e-6 and open_end:
                        e = min(p.reach(math.atan2(dy, dx), k), n * .45)
                        pts[i] = (pts[i][0] + dx / n * e, pts[i][1] + dy / n * e)
            return union(blackletter.write(pts, w=p.nib * k, t=p.edge, tilt=p.tilt))
        g = Glyph(p)
        if t is not None:
            kw["kind"] = t
        elif wt != 1.0:
            kw["mul"] = [wt] * (len(nodes) + 1)
        g.c(list(nodes), closed=closed, **kw)
        return g.parts[0]

    def line(self, *nodes, wt=1.0, closed=False, free=(True, True), **kw):
        self.g.parts.append(self.stroke(nodes, wt=wt, closed=closed, free=free, **kw))
        return self

    def down_left(self, first, x, *rest, r=None):
        """A stem that comes down at x and turns left along the line, then on through `rest`. `first` is
        where it starts. Half way round so tight a turn a reed is moving along its own edge and leaves
        a hairline, so it writes the two strokes apart and lets them meet in a sharp corner."""
        yb, r = self.yb, r or self.r
        if self.p.contrast:
            self.line(first, (x, yb + r * .9, 270), (x, 0, 270))
            return self.line((x + self.S / 2, yb, 180), *rest, free=(False, True))
        return self.line(first, (x, yb + r, 270), (x - r, yb, 180), *rest)

    def ring(self, x0, y0, x1, y1, lean=0.0, **kw):
        """A closed loop inside a box (outer edges)."""
        S, B = self.S, self.B
        xl, xr, yb, yt = x0 + S / 2, x1 - S / 2, y0 + B / 2, y1 - B / 2
        xm, ym = (xl + xr) / 2, (yb + yt) / 2
        if self.p.contrast:
            kw.setdefault("wt", .80)                # a reed goes round a loop lightly, or the eye fills up
        if isinstance(self.p, Broad):               # eight sides
            c = min(xr - xl, yt - yb) * .30
            return self.line((xr, yb + c, 90), (xr, yt - c, 90), (xr - c + lean, yt, 180), (xl + c + lean, yt, 180), (xl, yt - c, 270), (xl, yb + c, 270),
                             (xl + c - lean, yb, 0), (xr - c - lean, yb, 0), closed=True, **kw)
        return self.line((xr, ym, 90), (xm + lean, yt, 180), (xl, ym, 270), (xm - lean, yb, 0), closed=True, **kw)

    def wedge(self, xl, xr, flat, xc):
        """A three sided loop: a flat side at height `flat` whose two other sides run to a point on the
        line. Over the line it is the head of ain inside a word; one over and one under it make heh.
        The corners are cut upright. A heavy pen writes the sides lighter than its other strokes, or
        the loop closes into a plain wedge and no longer reads as a head with an eye."""
        p, B, yv = self.p, self.B, self.yb
        k = min(1.0, 88 / max(self.S, B))
        up = 1 if flat > yv else -1
        yt = flat - up * B / 2
        if isinstance(p, Broad):
            # three straight sides under a flat top: with its corners cut it is the round head of feh
            return self.line((xr, yt, 180), (xl, yt, 300), (xc, yv, 60), closed=True, wt=k)
        big = [(-9e3, -9e3), (9e3, -9e3), (9e3, 9e3), (-9e3, 9e3)]
        outer = [(0, up, up * flat), (0, -up, -up * (0 if up > 0 else B)), (-1, 0, -(xl - self.S / 2)), (1, 0, xr + self.S / 2)]
        inner = [(0, up, up * flat - p.thick(0, yt, "auto") * k)]
        for (ax, ay), (bx, by) in (((xl, yt), (xc, yv)), ((xc, yv), (xr, yt))):
            ang = math.atan2(by - ay, bx - ax)
            t = max(p.thick(ang, (ay + by) / 2, "auto") * k, 40)      # thinner, and a reed's hairline looks like a crack
            nx, ny = up * math.sin(ang), -up * math.cos(ang)      # pointing out of the loop
            h = ax * nx + ay * ny
            outer.append((nx, ny, h + t / 2))
            inner.append((nx, ny, h - t / 2))
        shape = polygon(chopped(big, outer))
        hole = chopped(big, inner)
        if len(hole) > 2 and max(q[1] for q in hole) - min(q[1] for q in hole) > 30:
            shape = minus(shape, polygon(hole))
        self.g.parts.append(shape)
        return self

    def trim(self, x0=-9e3, y0=-9e3, x1=9e3, y1=9e3):
        self.g.clip(x0, y0, x1, y1)
        return self

    def from_right(self, x, edge):
        """The joining stroke that arrives from the letter before."""
        self.line((x, self.yb, 0), (x + FAR, self.yb, 0), free=(False, True))
        self.right = edge

    def to_left(self, x, edge):
        self.line((x, self.yb, 180), (x - FAR, self.yb, 180), free=(False, True))
        self.left = edge

    # -- dots
    def _dot(self, cx, cy, k=1.0):
        d, kind = self.d * k, self.p.flag("dots", "round")
        if kind == "round":
            self.marks.append(ellipse(cx, cy, d / 2, d / 2))
        elif kind == "square":
            h = d * .45
            self.marks.append(rect(cx - h, cy - h, cx + h, cy + h))
        elif kind == "nib":                           # one short pull across the nib: a square on its corner, not a dash
            w = self.p.nib * .64 * k
            a = math.radians(self.p.tilt - 90)
            h = (w - self.p.edge) / 2
            self.marks.append(self.stroke([(cx - math.cos(a) * h, cy - math.sin(a) * h, 0), (cx + math.cos(a) * h, cy + math.sin(a) * h, 0)], wt=.64 * k, free=(False, False)))
        else:
            h = d * .58
            self.marks.append(polygon([(cx + h, cy), (cx, cy + h), (cx - h, cy), (cx, cy - h)]))

    def dots(self, n, cx, y, above=True, k=1.0):
        """n dots in the usual cluster. y is the edge nearest the letter."""
        d = self.d * k
        s = 1 if above else -1
        step = d + self.p.flag("dot_gap", d * .36)
        row = y + s * d / 2
        if n == 1:
            self._dot(cx, row, k)
        elif n == 2:
            self._dot(cx - step / 2, row, k)
            self._dot(cx + step / 2, row, k)
        else:
            self._dot(cx - step / 2, row, k)
            self._dot(cx + step / 2, row, k)
            self._dot(cx, row + s * step * .88, k)
        return self

    def hamza(self, cx, y0, h=None, wt=.62):
        """The little hamza. y0 is its foot, h its height."""
        h = h or self.A * .25
        self.marks += hamza_parts(self, cx, y0, h, min(wt * self.B, (.58 * h - 22) / 2))
        return y0 + h

    def madda(self, cx, y0):
        """The wave over alef."""
        t, h, half = min(.62 * self.B, 50), self.A * .085, self.A * .17
        y = y0 + t / 2 + h / 2
        self.marks.append(self.stroke([(cx - half, y - h / 2, 62), (cx - half * .42, y + h / 2, 0), (cx + half * .42, y - h / 2, 0), (cx + half, y + h / 2, 62)], t=t))
        return y0 + h + t

    def finish(self):
        return Drawn(self.g.path(), tidy(union(self.marks)) if self.marks else None, self.left, self.right)


def hamza_parts(s, cx, y0, h, t):
    """A hook open to the right, then a stroke back to the left and down: the head of ain on a short foot."""
    top, lip = y0 + h - t / 2, y0 + h * .44
    xv = cx + .40 * h                                 # the point where the hook turns back
    cut = rect(-9e3, -9e3, xv, 9e3)
    hook = s.stroke([(cx + .34 * h, top - .20 * h, 128), (cx, top, 180), (cx - .33 * h, (top + lip) / 2, 270), (cx - .02 * h, lip, 0), (xv + t * 2, lip, 0)], t=t)
    ang = math.radians(197)
    x1, y1 = cx - .50 * h, y0 + t / 2
    x0 = xv + t * 2
    foot = s.stroke([(x0, y1 + (x0 - x1) * math.tan(ang), 197), (x1, y1, 197)], t=t)
    return [both(hook, cut), both(foot, cut)]


def draw(ch, form, pen):
    s = Sketch(pen)
    DRAW[ch](s, form, ch)
    return s.finish()


# ------------------------------------------------------------------ parts many letters share
def _tooth(s, x, h):
    """A tooth standing on the line that turns left into the joining stroke."""
    s.down_left((x, h, 270), x, (x - s.rt - FAR, s.yb, 180), r=s.rt)
    s.left = x - max(s.rt, s.S / 2)                   # the stump is measured from where the turn is over


def _bowl(s, x, top, width, depth, tip):
    """The deep bowl of noon, seen, sad, qaf and lam: down its right side from `top`, round the
    bottom and up to a tip at the left. x is the middle of the right side."""
    S, B = s.S, s.B
    yl, xl = depth + B / 2, x - width
    rb = width / 2
    nodes, weight = [(x, top, 270)], [S]              # weight: how a reed swells round a bowl, thin down the right, full along the bottom
    if top > yl + rb + 1:
        nodes.append((x, yl + rb, 270))
        weight.append(S * .82)
    nodes.append((x - rb, yl, 180))
    weight.append(B * .94)
    if tip > yl + rb + 1:
        nodes += [(xl, yl + rb, 90), (xl, tip, 90)]
        weight += [S * .95, S * .46]
    else:
        nodes.append((xl, tip, 90))
        weight.append(S * .46)
    s.line(*nodes, **(dict(prof=weight) if s.p.contrast else {}))
    return xl


def _boat(s, x, top, width, tip):
    """The long flat body of beh and feh: from `top` at the right, along the line, up to a tip at the left."""
    xl, r = x - width, s.r
    s.down_left((x, top, 270), x, (xl + r, s.yb, 180), (xl, s.yb + r, 90), (xl, max(tip, s.yb + r + 1), 90))
    return xl


def _cup(s, x, y, width, depth, end):
    """The bowl of hah and ain: it leaves (x, y) to the lower left, swings round and ends open at the right."""
    S, B = s.S, s.B
    yl = depth + B / 2
    xl = x - width
    s.line((x, y, 202), (xl, (y + yl) / 2 + .04 * (y - yl), 270), (xl + width * .50, yl, 0), (end, yl + (y - yl) * .16, 38),
           **(dict(prof=[B * .78, S, B * .94, B * .30]) if s.p.contrast else {}))
    return xl


# ------------------------------------------------------------------ alef and hamza
@shape("\u0627", "\u0623", "\u0625", "\u0622")
def _(s, form, ch):
    S, A = s.S, s.A
    hz = A * .25
    top = A if ch in "\u0627\u0625" else A - hz * (.62 if ch == "\u0623" else .50)
    x = S / 2 if ch == "\u0627" else max(S / 2, hz * .42)
    if form == FINA:
        s.line((x, top, 270), (x, s.yb + s.rt, 270), (x + s.rt, s.yb, 0), (x + s.rt + FAR, s.yb, 0))
        s.right = x + s.rt
    else:
        s.line((x, top, 270), (x, 0, 270))
    if ch == "\u0623":
        s.hamza(x + hz * .04, top + s.G * .8, hz)
    elif ch == "\u0625":
        s.hamza(x + hz * .04, -s.G * .8 - hz, hz)
    elif ch == "\u0622":
        s.madda(x, top + s.G)


@shape("\u0621")
def _(s, form, ch):
    h = max(s.T * 1.02, 250)
    s.g.parts += hamza_parts(s, h * .52, s.B * .10, h, min(.80 * s.B, (.58 * h - 26) / 2))


# ------------------------------------------------------------------ beh, noon, yeh: the tooth
ONE_BELOW, TWO_ABOVE, THREE_ABOVE, ONE_ABOVE, TWO_BELOW = "\u0628", "\u062a", "\u062b", "\u0646", "\u064a"


def _tooth_dots(s, ch, x, h):
    if ch == ONE_BELOW:
        s.dots(1, x - s.S * .12, -s.G, above=False)
    elif ch == TWO_BELOW:
        s.dots(2, x - s.S * .12, -s.G, above=False)
    elif ch == ONE_ABOVE:
        s.dots(1, x, s.T + s.G)
    elif ch == TWO_ABOVE:
        s.dots(2, x, s.T + s.G)
    elif ch == THREE_ABOVE:
        s.dots(3, x, s.T + s.G)
    elif ch == "\u0626":
        s.hamza(x + s.A * .01, h + s.G * .8, s.A * .27)


def _a_tooth(s, form, ch):
    x = s.S / 2
    h = s.T * (.80 if ch == "\u0626" else 1.0)        # under a hamza a full tooth looks like alef
    _tooth(s, x, h)
    if form == MEDI:
        s.from_right(x - s.rt, x + s.S / 2)
    _tooth_dots(s, ch, x, h)


@shape("\u0628", "\u062a", "\u062b")
def _(s, form, ch):
    if form in (INIT, MEDI):
        return _a_tooth(s, form, ch)
    S, T, w = s.S, s.T, s.w(590)
    x = w - S / 2
    xl = _boat(s, x, T * .74, w - S, T * .80)
    if form == FINA:
        s.from_right(x - s.r, x + S / 2)
    cx = (x + xl) / 2
    if ch == ONE_BELOW:
        s.dots(1, cx, -s.G, above=False)
    else:
        # square dots level with the two sides look like more teeth, so they stand half out of the letter
        up = T * .80 - s.d * .30 if s.p.flag("dots", "round") == "square" else 0
        s.dots(2 if ch == TWO_ABOVE else 3, cx, max(s.B + s.G, up))


@shape("\u0646")
def _(s, form, ch):
    if form in (INIT, MEDI):
        return _a_tooth(s, form, ch)
    S, T, B = s.S, s.T, s.B
    w = max(s.w(430), 2 * S + s.d + 56)
    x = w - S / 2
    if form == FINA:
        yl = s.D + B / 2
        s.line((x + s.r + FAR, s.yb, 180), (x + s.r, s.yb, 180), (x, s.yb - (s.yb - yl) * .45, 270), (x - (w - S) / 2, yl, 180), (S / 2, yl + (w - S) / 2 * .8, 90), (S / 2, T * .58, 90),
               **(dict(prof=[B, B, S * .9, B * .94, S * .95, S * .46]) if s.p.contrast else {}))
        s.right = x + s.r
        s.dots(1, w / 2 - S * .1, B + s.G)
    else:
        _bowl(s, x, T * .66, w - S, s.D, T * .58)
        s.dots(1, w / 2, T * .66 - s.d * .42)


def _yeh_dots(s, ch, cx, low, hx, hy):
    if ch == TWO_BELOW:
        s.dots(2, cx, low - s.G, above=False)
    elif ch == "\u0626":
        s.hamza(hx, hy, s.A * .26)


@shape("\u064a", "\u0649", "\u0626")
def _(s, form, ch):
    if form in (INIT, MEDI):
        return _a_tooth(s, form, ch if ch != "\u0649" else "")
    S, B, T = s.S, s.B, s.T
    w = s.w(540)
    xl, rl = S / 2, s.r
    if form == FINA:
        drop = max(.96 * B, -s.D * .66)             # a full stroke down, or it reads as the flat body of beh
        yl = s.yb - drop
        x1 = w - S * .2
        x2 = x1 - drop * 1.45
        s.line((x1 + FAR, s.yb, 180), (x1, s.yb, 180), (x2, yl, 180), (xl + rl, yl, 180), (xl, yl + rl, 90), (xl, max(T * .60, yl + rl + 1), 90),
               **(dict(prof=[B, B, B * .94, B * .94, S * .95, S * .46]) if s.p.contrast else {}))
        s.right = x1
        _yeh_dots(s, ch, (xl + x2) / 2 + S * .1, yl - B / 2 + s.G * (.05 if isinstance(s.p, Broad) else .4), xl + (x2 - xl) * .50, yl + B / 2 + s.G * 1.5)
        return
    low = -max(.5 * B, 58)                      # the bowl sits on the line so the dots fit under it
    gap = max(40, .36 * B)
    y0 = low + B / 2
    y1 = y0 + B + gap
    y2 = y1 + B + gap * 1.05
    xr = w - S / 2
    hook = max(s.w(250), 2 * S + 40)
    xh = xr - hook
    ra, rb = (y2 - y1) / 2, (y1 - y0) / 2
    s.line((xr - hook * .04, y2 - ra * .62, 118), (xh + hook * .56, y2, 180), (xh, y1 + ra, 270), (xh + hook * .50, y1, 0), (xr - rb, y1, 0), (xr, y0 + rb, 270),
           (xr - rb, y0, 180), (xl + rl, y0, 180), (xl, y0 + rl, 90), (xl, max(y1 + B * .2, y0 + rl + 1), 90))
    _yeh_dots(s, ch, (xl + xr) / 2 - S * .1, low, xh + hook * .46, y2 + B / 2 + s.G * .8)


# ------------------------------------------------------------------ jeem, hah, khah
@shape("\u062c", "\u062d", "\u062e")
def _(s, form, ch):
    """A flat arm that ends in a beak at the right, and a back that runs from the beak down to the
    left. The beak hovers over the line: sat on it, the letter would be a dal."""
    S, B, T, yb = s.S, s.B, s.T, s.yb
    w = s.w(350) + S * .55
    top = max(T * 1.04, 2 * B + s.eye + 34)
    yt = top - B / 2
    tip = yb + (yt - yb) * .50
    s.line((S * .06, yt, 0), (w * .52, yt - (yt - tip) * .14, 350), (w + 70, tip - (yt - tip) * .10, 338)).trim(x1=w)
    xd = w * .30                                    # where the back lands on the line
    ang = math.atan2(yb - tip, xd - w)
    ux, uy = math.cos(ang), math.sin(ang)
    if form in (INIT, MEDI):
        s.line((w - ux * 80, tip - uy * 80, math.degrees(ang)), (xd + ux * B, yb + uy * B, math.degrees(ang))).trim(x1=w, y0=0)
        if form == INIT:
            s.line((xd + S * .2, yb, 180), (-FAR, yb, 180), free=(False, True))
        else:
            s.line((w + FAR, yb, 180), (-FAR, yb, 180))
            s.right = w
        s.left = 0
        if ch == "\u062c":
            s.dots(1, w * .46, -s.G, above=False)
    else:
        deep = s.D * 1.04
        cy = deep + B / 2
        if ch == "\u062c":                          # the dot needs room, so the bowl stops short and leaves it its mouth
            xc = w - s.d * .5
            end = xc - s.d * .5 - (78 if isinstance(s.p, Broad) else 46)
            s.line((w + 40, tip + 16, 202), (S * .42, (tip + 16 + cy) / 2 + .04 * (tip + 16 - cy), 270), (end, cy, 0),
                   **(dict(prof=[B * .78, S, B * .70]) if s.p.contrast else {}))
        else:
            _cup(s, w + 40, tip + 16, w + 40 - S * .42, deep, w - S * .30)
        s.trim(x1=w)
        if form == FINA:
            s.from_right(w * .52, w)
        if ch == "\u062c":
            s.dots(1, xc, min(cy + B * .35, -s.G - s.d * .5) - s.d * .5 if form == FINA else cy + B * .45 - s.d * .5)
    if ch == "\u062e":
        s.dots(1, w * .40, top + s.G)


# ------------------------------------------------------------------ dal and reh
@shape("\u062f", "\u0630")
def _(s, form, ch):
    S, T, yb = s.S, s.T, s.yb
    w, h = s.w(330), T * 1.12
    x = w - S / 2
    xt = x - h * .34
    if form == FINA:                                # the line runs straight through and the back leans on it
        s.line((xt, h, 291), (x, yb + s.r * .9, 270), (x, yb, 270))
        s.line((x + FAR, yb, 180), (0, yb, 180))
        s.right = x + S / 2
    else:
        s.down_left((xt, h, 291), x, (0, yb, 180))
    if ch == "\u0630":
        s.dots(1, xt + S * .1, h + s.G)


@shape("\u0631", "\u0632")
def _(s, form, ch):
    S, B, T, yb = s.S, s.B, s.T, s.yb
    w = s.w(330)
    x = w - S / 2
    deep = s.D * .94
    end = (0, deep + B / 2, 192)
    reed = s.p.contrast                             # a reed starts the tail heavy and lets it run out to a point
    if form == FINA and isinstance(s.p, Broad):      # down steeply, then back: along its own edge this nib leaves only a sliver
        s.line((x + S / 2 + FAR, yb, 180), (x - S * .1, yb, 180), (x - S * .3, deep * .55, 250), (0, deep + B * .2, 200))
        s.right = x + S * .3
        head = B
    elif form == FINA:
        s.line((x + S / 2 + FAR, yb, 180), (x + S * .3, yb, 180), (x - w * .22, yb - (yb - deep) * .48, 238), (0, deep + B / 2, 212),
               **(dict(prof=[B, B * .94, B * .46, B * .14]) if reed else {}))
        s.right = x + S * .3
        head = B
    else:
        head = T * .70
        s.line((x, head, 268), (x - w * .04, head * .30, 262), (x - w * .34, deep * .52, 226), end,
               **(dict(prof=[B * .80, B * .70, B * .42, B * .14]) if reed else {}))
    if ch == "\u0632":
        s.dots(1, x - S * .15, head + s.G)


# ------------------------------------------------------------------ seen and sad
def _teeth(s, x1):
    """Two teeth and the valleys after them, going left from x1. Returns where the third tooth stands, and how tall."""
    S, yb = s.S, s.yb
    pitch = max(S + 46, s.w(168))
    h = s.T * .74
    rs = min(s.r * .8, pitch / 2)
    xs = [x1 - i * pitch for i in range(3)]
    for a, b in zip(xs, xs[1:]):
        mid = [(a - rs, yb, 180), (b + rs, yb, 180)] if pitch > 2 * rs + 1 else [((a + b) / 2, yb, 180)]
        s.line((a, h, 270), (a, yb + rs, 270), *mid, (b, yb + rs, 90), (b, h, 90))
    s.line((x1 - rs, yb, 180), (xs[2], yb, 180), free=(False, False))
    return xs[2], h


@shape("\u0633", "\u0634")
def _(s, form, ch):
    S = s.S
    pitch = max(S + 46, s.w(168))
    bw = s.w(330) if form in (ISOL, FINA) else 0
    x1 = bw + 2 * pitch + S / 2
    x3, h = _teeth(s, x1)
    if form in (INIT, MEDI):
        _tooth(s, x3, h)
    else:
        _bowl(s, x3, h, bw, s.D, s.T * .50)
    if form in (MEDI, FINA):
        s.from_right(x1 - S / 2, x1 + S / 2)
    if ch == "\u0634":
        s.dots(3, x1 - pitch, h + s.G)


def _loop(s, xp, width, top):
    """The flat loop of sad and tah: along the line to the right, round, and back down to a point at xp."""
    B, yb = s.B, s.yb
    yt = top - B / 2
    rr = (yt - yb) / 2
    xr = xp + width - s.S / 2
    s.line((xp - 4, yb, 0), (xr - rr, yb, 0), (xr, yb + rr, 90), (xr - rr, yt, 180), (xp + (xr - xp) * .42, yt - (yt - yb) * .16, 196), (xp - 6, yb + B * .10, 214))
    return xr


@shape("\u0635", "\u0636")
def _(s, form, ch):
    S = s.S
    bw = s.w(330) if form in (ISOL, FINA) else 0
    lw = max(s.w(380), 2.2 * S + 110)
    top = max(s.T * 1.04, 2 * s.B + s.eye + 2)
    xt = bw + S / 2                               # the tooth after the loop
    xp = xt + S / 2 - S * .12
    xr = _loop(s, xp, lw, top)
    h = s.T * .70
    if form in (INIT, MEDI):
        _tooth(s, xt, h)
    else:
        _bowl(s, xt, h, bw, s.D, s.T * .50)
    if form in (MEDI, FINA):
        s.from_right(xr - (top - s.B) / 2, xr + S / 2)
    if ch == "\u0636":
        s.dots(1, xp + (xr - xp) * .56, top + s.G)


@shape("\u0637", "\u0638")
def _(s, form, ch):
    S, yb = s.S, s.yb
    lw = max(s.w(360), 2.2 * S + 100)
    top = max(s.T * 1.04, 2 * s.B + s.eye + 2)
    foot = S * .5 if form in (ISOL, FINA) else 0
    xs = foot + S / 2
    xp = xs + S / 2 - S * .10
    xr = _loop(s, xp, lw, top)
    s.line((xs, s.A, 270), (xs, 0, 270))
    if form in (INIT, MEDI):
        s.to_left(xp, xs - S / 2)
    else:
        s.line((xp, yb, 180), (0, yb, 180), free=(False, True))
    if form in (MEDI, FINA):
        s.from_right(xr - (top - s.B) / 2, xr + S / 2)
    if ch == "\u0638":
        s.dots(1, xp + (xr - xp) * .60, top + s.G)


# ------------------------------------------------------------------ ain and ghain
@shape("\u0639", "\u063a")
def _(s, form, ch):
    S, B, T, yb = s.S, s.B, s.T, s.yb
    if form in (INIT, ISOL):
        top = max(T * 1.10, 2 * B + s.eye + 14)
        cw = s.w(270) + S * .5
        extra = s.w(60) if form == ISOL else 0
        xl, xr = extra + S / 2, extra + cw - S * .2
        yt = top - B / 2
        xc = xl + (xr - xl) * .50
        s.line((xr - cw * .02, yt - (yt - yb) * .34, 112), (xc, yt, 180), (xl, (yt + yb) / 2, 270), (xc, yb, 0), (xr + cw * .05, yb, 0))
        if form == INIT:
            s.to_left(xc, xl - S / 2)
        else:
            _cup(s, xr + cw * .05 + 14, yb + 8, xr + cw * .05 + 14 - S / 2, s.D * 1.04, xr + cw * .05)
            s.trim(x1=xr + cw * .05 + B * .2)
        if ch == "\u063a":
            s.dots(1, xc, top + s.G)
        return
    top = max(T * 1.0, 2 * B + s.eye - 10)
    hw = max(s.w(250), 2 * S + s.eye + 20) + S * .2
    extra = s.w(90) if form == FINA else 0
    xl, xr = extra + S / 2, extra + hw - S / 2
    xc = (xl + xr) / 2
    s.wedge(xl, xr, top, xc)
    if form == MEDI:
        s.line((xr + FAR, yb, 180), (xl - FAR, yb, 180))
        s.left, s.right = xl - S / 2, xr + S / 2
    else:
        _cup(s, xc + 16, yb + 4, xc + 16 - S / 2, s.D * 1.04, xr - S * .1)
        s.from_right(xc - S * .3, xr + S / 2)
    if ch == "\u063a":
        s.dots(1, xc, top + s.G)


# ------------------------------------------------------------------ feh, qaf, waw, meem: the ring
@shape("\u0641", "\u0642")
def _(s, form, ch):
    S, B, T, yb = s.S, s.B, s.T, s.yb
    d = s.ring_d
    sits = form in (MEDI, FINA)
    y0 = 0 if sits else s.p.flag("neck", B * .55)
    qaf = ch == "\u0642"
    body = 0 if form in (INIT, MEDI) else (max(s.w(410), d + S * .6) - d if qaf else s.w(560) - d)
    x0 = body
    x = x0 + d - S / 2                             # the right side of the ring, and the neck under it
    s.ring(x0, y0, x0 + d, y0 + d)
    yc = y0 + d / 2
    if form in (INIT, MEDI):
        if sits:
            s.line((x + FAR, yb, 180), (-FAR, yb, 180))
            s.right = x + S / 2
        else:
            s.down_left((x, yc, 270), x, (-FAR, yb, 180))
        s.left = x0
    else:
        if qaf:
            _bowl(s, x, yc, body + d - S, s.D, T * .50)
        else:
            _boat(s, x, yc, body + d - S, T * .78)
        if sits:
            s.from_right(x - s.r * .5, x + S / 2)
    s.dots(2 if qaf else 1, x0 + d / 2, y0 + d + s.G)


@shape("\u0648", "\u0624")
def _(s, form, ch):
    S, B = s.S, s.B
    d = s.ring_d * .96
    x0 = s.w(70)
    y0 = B * .30
    x = x0 + d - S / 2
    s.ring(x0, y0, x0 + d, y0 + d)
    deep = s.D * .95
    s.line((x, y0 + d / 2, 270), (x - d * .06, -.02 * s.T, 256), (0, deep + B / 2, 200),
           **(dict(prof=[S * .80, B * .60, B * .14]) if s.p.contrast else {}))
    if form == FINA:
        s.from_right(x - S * .2, x + S / 2)
    if ch == "\u0624":
        s.hamza(x0 + d / 2, y0 + d + s.G * .8, s.A * .22)


@shape("\u0645")
def _(s, form, ch):
    S, B, yb = s.S, s.B, s.yb
    d = max(s.ring_d * 1.02, 2 * B + s.eye + 34 if not s.p.contrast else 0)
    tail = form in (ISOL, FINA)
    x0 = (S + s.w(46)) if tail else 0
    y0 = -d * .12
    wide = .86 if s.p.contrast else 1.06            # a reed thins the sides, and a flat wide ring reads as sad
    s.ring(x0, y0, x0 + d * wide, y0 + d * .94, lean=d * .07)
    d *= wide
    xm, xe = x0 + S * .5, x0 + d * (.80 if s.p.contrast else 1) - S * .5      # the joining strokes stop in the wall of the ring and leave its eye open
    if tail:
        xt = S / 2
        if s.p.contrast:                            # the same tight turn, the other way round
            s.line((xm, yb, 180), (xt - S / 2, yb, 180))
            s.line((xt, B, 270), (xt, s.D * 1.06, 270), m1=.45, reach=.5)
        else:
            s.line((xm, yb, 180), (xt + s.r, yb, 180), (xt, yb - s.r, 270), (xt, s.D * 1.06, 270))
    else:
        s.to_left(xm, x0)
    if form in (MEDI, FINA):
        s.from_right(xe, x0 + d)


# ------------------------------------------------------------------ heh and teh marbuta
@shape("\u0647", "\u0629")
def _(s, form, ch):
    S, B, T, yb = s.S, s.B, s.T, s.yb
    e = s.eye
    if form == ISOL:
        w, h = max(s.w(300), 2 * S + e + 20), max(T * 1.16, 2 * B + e + 20)
        s.ring(0, 0, w, h, lean=-w * .03)
        top, cx = h, w / 2
    elif form == FINA:
        w, h = max(s.w(265), 2 * S + e + 10), max(T * 1.24, 2 * B + e + 30)
        s.ring(0, 0, w, h, lean=-w * .07)
        s.from_right(w / 2, w)
        top, cx = h, w / 2 - w * .07
    elif form == INIT:                              # one big loop, parted by a stroke that hangs from its top left
        w, h = max(s.w(340), 2 * S + 2 * e + 84), max(T * 1.22, 2 * B + e + 70)
        s.ring(0, 0, w, h)
        wt = .40 if s.p.contrast else min(1.0, 66 / max(S, B) + .1)
        if isinstance(s.p, Broad):                  # one straight pull, so both eyes stay open
            s.line((w * .36, h - B * .6, 290), (w * .56, B * .5, 290), wt=.42, free=(False, False))
        else:
            s.line((S * .70, h - B * .74, 332), (w * .57, h * .52, 270), (w * .42, B * .42, 214), wt=wt)
        s.to_left(w / 2, 0)
        top, cx = h, w / 2
    else:                                           # an eye above the line and one below it, meeting in a point on it
        w = max(s.w(260), 2 * S + e + 46)
        h, low = max(T * .98, 2 * B + e + 6), -max(-s.D * .80, B + e + (24 if isinstance(s.p, Broad) else 6))
        s.wedge(S / 2, w - S / 2, h, w / 2)
        s.wedge(S / 2, w - S / 2, low, w / 2)
        s.line((w + FAR, yb, 180), (-FAR, yb, 180))
        s.left, s.right = 0, w
        top, cx = h, w / 2
    if ch == "\u0629":
        s.dots(2, cx, top + s.G)


# ------------------------------------------------------------------ kaf and lam
@shape("\u0643")
def _(s, form, ch):
    S, B, T, A, yb = s.S, s.B, s.T, s.A, s.yb
    if form in (INIT, MEDI):
        x = S / 2
        sh = A * .47                                # the shoulder, where the arm meets the stem
        run = s.w(250)
        ang = math.degrees(math.atan2(A - sh, run))
        ux, uy = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        arm = max(s.p.thick(math.radians(ang), A, "auto"), .34 * B)
        thin = dict(prof=[arm, arm, S, S, B, B]) if s.p.contrast else {}      # or the reed leaves only a hairline here
        s.line((x + run + ux * 80, A + uy * 80, 180 + ang), (x + ux * 58, sh + uy * 58, 180 + ang), (x, sh - 36, 270), (x, yb + s.rt, 270), (x - s.rt, yb, 180), (x - s.rt - FAR, yb, 180), **thin)
        s.trim(y1=A)
        s.left = x - max(s.rt, S / 2)
        if form == MEDI:
            s.from_right(x - s.rt, x + run + S * .55)
        return
    w = s.w(540)
    x = w - S / 2
    xl = _boat(s, x, A, w - S, T * .62)
    if form == FINA:
        s.from_right(x - s.r, x + S / 2)
    h = A * .28
    s.hamza((xl + x) / 2 + h * .06, B + A * .075, h)


@shape("\u0644")
def _(s, form, ch):
    S = s.S
    if form in (INIT, MEDI):
        x = S / 2
        _tooth(s, x, s.A)
        if form == MEDI:
            s.from_right(x - s.rt, x + S / 2)
        return
    w = max(s.w(340), 2 * S + 90)
    x = w - S / 2
    _bowl(s, x, s.A, w - S, s.D, s.T * .46)
    if form == FINA:
        s.from_right(x, x + S / 2)


def _lam_alef(s, form, ch):
    S, A, yb = s.S, s.A, s.yb
    alef = ch[1]
    w = max(s.w(430), 2 * S + 150)
    x = w - S / 2
    hz = A * .22
    top = A - (hz * .60 if alef == "\u0623" else hz * .46 if alef == "\u0622" else 0)
    xt, xf = S / 2 + (hz * .2 if alef != "\u0627" else 0), S / 2 + w * .30
    s.down_left((x, A, 270), x, (xf, yb, 180))
    dx = (xf - xt) / top
    s.line((xt - dx * 60, top + 60, 270 + math.degrees(math.atan(dx))), (xf + dx * 60, -60, 270 + math.degrees(math.atan(dx)))).trim(y0=0, y1=top)
    if form == FINA:
        s.from_right(x - s.r, x + S / 2)
    if alef == "\u0623":
        s.hamza(xt + hz * .10, top + s.G * .8, hz)
    elif alef == "\u0625":
        s.hamza(xf - hz * .05, -s.G * .8 - hz, hz)
    elif alef == "\u0622":
        s.madda(xt + hz * .1, top + s.G)


for _c in LAM_ALEF:
    DRAW[_c] = _lam_alef


@shape(TATWEEL)
def _(s, form, ch):
    s.line((FAR, s.yb, 180), (-FAR, s.yb, 180))
    s.left = s.right = 0


# ------------------------------------------------------------------ figures
def _fig(s):
    return s.A * .93


@shape("\u0660")
def _(s, form, ch):
    d = s.d * 1.36
    s._dot(d * .58, _fig(s) * .40, 1.36)
    s.g.parts, s.marks = s.marks, []


@shape("\u0661")
def _(s, form, ch):
    h = _fig(s)
    s.line((s.S / 2 + h * .07, h + 40, 266), (s.S / 2 - h * .005, -40, 266)).trim(y0=0, y1=h)


@shape("\u0662", "\u0663")
def _(s, form, ch):
    S, B = s.S, s.B
    h = _fig(s)
    x = S / 2
    pitch = max(S + 52, s.w(200 if ch == "\u0662" else 172))
    depth = max(h * .30, 2 * B + 30)
    yc = h - depth + B / 2
    rc = min(pitch / 2, s.r * .9)
    s.line((x, h, 270), (x, 0, 270))
    for i in range(1 if ch == "\u0662" else 2):
        a, b = x + (i + 1) * pitch, x + i * pitch
        mid = [(a - rc, yc, 180), (b + rc, yc, 180)] if pitch > 2 * rc + 1 else [((a + b) / 2, yc, 180)]
        s.line((a, h, 270), (a, yc + rc, 270), *mid, (b, yc + rc, 90), (b, h, 90))


@shape("\u0664")
def _(s, form, ch):
    S, B = s.S, s.B
    h = _fig(s)
    w = max(s.w(330), 2 * S + 60)
    xl, xr = S / 2, w - S * .3
    yt, ym, y0 = h - B / 2, h * .50, B / 2
    xc = xl + (xr - xl) * .52
    s.line((xr, yt - (yt - ym) * .20, 150), (xc, yt, 180), (xl + (xr - xl) * .10, (yt + ym) / 2 + B * .1, 270), (xc, ym + B * .30, 350), (xr - S * .1, ym + B * .16, 350))
    s.line((xr - S * .1, ym - B * .16, 190), (xc, ym - B * .30, 190), (xl, (ym + y0) / 2 - B * .1, 270), (xc, y0, 0), (xr + S * .1, y0 + (ym - y0) * .30, 52))


@shape("\u0665")
def _(s, form, ch):
    w, h = max(s.w(340), 2 * s.S + 80), max(_fig(s) * .60, 2 * s.B + 80)
    s.ring(0, 0, w, h)


@shape("\u0666")
def _(s, form, ch):
    S, B = s.S, s.B
    h = _fig(s)
    w = s.w(330)
    x = w - S / 2
    yt = h - B / 2
    s.line((0, yt, 0), (x - s.r, yt, 0), (x, yt - s.r, 270), (x - h * .03, 0, 268))


@shape("\u0667", "\u0668")
def _(s, form, ch):
    S = s.S
    h = _fig(s)
    w = max(s.w(420), 2.3 * S + 60)
    top, low = (h, 0) if ch == "\u0667" else (0, h)
    xa, xb, xm = S * .56, w - S * .56, w / 2
    for xo in (xa, xb):
        dx, dy = xm - xo, low - top
        a = math.degrees(math.atan2(dy, dx))
        n = math.hypot(dx, dy)
        ux, uy = dx / n, dy / n
        s.line((xo - ux * 70, top - uy * 70, a), (xm + ux * 70, low + uy * 70, a)).trim(y0=0, y1=h)


@shape("\u0669")
def _(s, form, ch):
    S, B = s.S, s.B
    h = _fig(s)
    d = max(h * .50, 2 * B + 60, 2 * S + 60)
    x = d - S / 2
    s.ring(0, h - d, d, h)
    s.line((x, h - d / 2, 270), (x - h * .02, 0, 269))


# ------------------------------------------------------------------ the marks that ride on a letter
def mark(ch, pen):
    """A vowel sign or other riding mark, drawn round x = 0. Marks over a letter stand on y = 0,
    marks under one hang from it."""
    s = Sketch(pen)
    t = pen.s(0)
    u = pen.flag("unit", 100.0)
    up = ch in ABOVE
    out = []

    def add(nodes, k=1.0, closed=False):
        out.append(s.stroke(nodes, t=t * k, closed=closed))

    def slash(y):
        add([(-u * .74, y - u * .22, 27), (u * .74, y + u * .22, 27)])

    def damma(x, y, k=1.0):
        r = u * .36 * k
        add([(x + r, y + r * 2.2, 90), (x, y + r * 3.2, 180), (x - r, y + r * 2.2, 270), (x, y + r * 1.2, 0)], .92, True)
        add([(x + r, y + r * 2.2, 270), (x + r * .6, y + r * .9, 236), (x - r * 1.5, y, 202)], .92)
    if ch in "\u064e\u0650":
        slash(u * .34 if up else -u * .34)
    elif ch in "\u064b\u064d":
        for k in (0, 1):
            slash((u * .34 + k * u * .50) if up else (-u * .34 - k * u * .50))
    elif ch == "\u064f":
        damma(0, t * .4)
    elif ch == "\u064c":
        damma(u * .42, t * .4)
        add([(-u * .20, t * .4 + u * 1.0, 250), (-u * .52, t * .4 + u * .30, 236), (-u * 1.05, t * .4, 200)], .92)
    elif ch == "\u0651":
        h, p = u * .78, u * .50
        for a, b in ((p, 0), (0, -p)):
            add([(a, h + t * .4, 270), (a, t * .9 + p * .5, 270), ((a + b) / 2, t * .9, 180), (b, t * .9 + p * .5, 90), (b, h + t * .4, 90)], .9)
    elif ch == "\u0652":
        r = u * .44
        add([(r, t * .4 + r, 90), (0, t * .4 + 2 * r, 180), (-r, t * .4 + r, 270), (0, t * .4, 0)], .9, True)
    elif ch == "\u0653":
        y, h = t * .4 + u * .30, u * .36
        add([(-u * .9, y - h / 2, 62), (-u * .38, y + h / 2, 0), (u * .38, y - h / 2, 0), (u * .9, y + h / 2, 62)], .9)
    elif ch in "\u0654\u0655":
        h = u * 1.25
        out += hamza_parts(s, 0, t * .3 if up else -h - t * .3, h, t * .9)
    elif ch == "\u0670":
        add([(u * .04, t * .3 + u * 1.5, 268), (-u * .04, t * .3, 268)])
    return tidy(union(out))


CHARS = LETTERS + TATWEEL + FIGURES

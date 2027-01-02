"""No cops (first drawn as Elmahdy Creepy): a ransom note you can type.

Inspired by the ransom note text effect. Every letter exists in six clippings, each from a
different kind of typeface, and the font picks the next clipping from the one before it, so
a letter that repeats does not come out the same twice in a row.

  s1 headline     condensed gothic, white on a black scrap
  s2 fatface      thick and thin with hairline serifs, cut out close
  s3 typewriter   on a scrap of white paper
  s4 stencil      white in a black circle
  s5 blackletter  written with a broad nib
  s6 outline      open capitals

Small letters mix lowercase and capitals, the way a real note does. Capitals stay capitals.

Arabic comes in the same six clippings (the skeletons are in arabic.py). An Arabic letter changes
with its place in the word, so each one is cut out in that shape and keeps a stump of the strokes
that joined it to its neighbours. There the fat face is written with a slanted reed pen, and the
blackletter with the same broad nib as the Latin one.
"""
import itertools
import math
import os
import random

import arabic
import blackletter
import letters
from arabic import Broad, Reed
from proof import flatten
from fontio import name_of, write_font
from letters import CAPS, FIGURES, LOWER
from typekit import Pen, both, chopped, ellipse, grown, minus, moved, outlined, polygon, rect, shifted, tidy, turned, union
import pathops

FAMILY = "No cops"
VERSION = "0.200"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "fonts", FAMILY)
STYLES = ["headline", "fatface", "typewriter", "stencil", "blackletter", "outline"]
LABELS = ["Headline on black", "Fat face", "Typewriter on paper", "Stencil in a circle", "Blackletter", "Outline"]
DARK = {0, 3}
BIG_SIGNS = "!?&$#@%"
SMALL_SIGNS = ".,:;'\"\u2018\u2019\u201c\u201d-\u2013\u2014\u2026/()+=*\u20ac\u00a3\u2022[]{}<>\\|_^`~\u00d7\u00b7\u00a1\u00bf"

HEADLINE = Pen(150, 104, cap=700, x=530, asc=730, desc=-170, wf=.72, k=.68, join=.55, flat=False, a_bar=.22, m_vertex=.0,
               w_m=.80, v_m=.92, hook_ta=100, hook_ba=100, s_ang=-24)
FATFACE = Pen(172, 24, thin=24, contrast=True, cap=700, x=490, asc=730, desc=-200, k=.575, serif="hair", serif_len=46, serif_t=24,
              ball=128, join=.12, flat=False)
TYPEWRITER = Pen(62, 56, cap=640, x=460, asc=690, desc=-190, wf=.92, k=.57, serif="slab", serif_len=64, serif_t=54, ball=104,
                 join=.8, flat=False, arm=128)
STENCIL = Pen(152, 122, cap=700, x=510, asc=740, desc=-190, wf=.92, k=.60, join=.6, flat=False)
OUTLINE = Pen(150, 132, cap=700, x=510, asc=740, desc=-190, wf=1.0, k=.57, join=.6, flat=False)

# where the stencil bridges fall: v = upright gap at this share of the width, h = level gap at this share of the height,
# m = upright gap through the middle of the letter only (an S cut from top to bottom reads as a dollar sign)
BRIDGES = {
    "A": "v.5", "B": "v.42", "C": "v.55", "D": "v.42", "E": "v.44", "F": "v.46", "G": "v.50", "H": "v.5", "I": "h.5", "J": "h.44", "K": "v.37",
    "L": "v.47", "M": "v.5", "N": "v.5", "O": "v.5", "P": "v.44", "Q": "v.46", "R": "v.42", "S": "m.5", "T": "h.72", "U": "v.5", "V": "v.5",
    "W": "v.5", "X": "h.5", "Y": "h.46", "Z": "v.5", "0": "v.5", "1": "h.5", "2": "v.5", "3": "v.44", "4": "h.42", "5": "v.46", "6": "v.5",
    "7": "h.5", "8": "v.5", "9": "v.5", "&": "v.40", "$": "h.5", "#": "h.5", "@": "v.5", "%": "h.5"}


def stencil(ch):
    p = letters.draw(ch, STENCIL)
    b = BRIDGES.get(ch)
    if not b:
        return p
    x0, y0, x1, y1 = p.bounds
    t = 40
    if b[0] == "m":
        x, h = x0 + (x1 - x0) * float(b[1:]), y1 - y0
        return tidy(minus(p, polygon([(x - t / 2 - 8, y0 + .30 * h), (x + t / 2 - 8, y0 + .30 * h), (x + t / 2 + 8, y0 + .70 * h), (x - t / 2 + 8, y0 + .70 * h)])))
    if b[0] == "v":
        x = x0 + (x1 - x0) * float(b[1:])
        return tidy(minus(p, rect(x - t / 2, y0 - 9, x + t / 2, y1 + 9)))
    y = y0 + (y1 - y0) * float(b[1:])
    return tidy(minus(p, rect(x0 - 9, y - t / 2, x1 + 9, y + t / 2)))


def eye():
    """The one that looks back: it takes the place of the O in the circle."""
    lid = pathops.Path()
    lid.moveTo(-262, -8)
    lid.cubicTo(-150, 150, 40, 190, 262, 22)
    lid.cubicTo(150, -128, -96, -150, -262, -8)
    lid.close()
    iris = both(ellipse(14, 22, 128, 128), lid)
    white = minus(lid, iris)
    ring = both(minus(ellipse(14, 22, 100, 100), ellipse(14, 22, 88, 88)), lid)
    glint = ellipse(52, 62, 25, 25)
    return union([white, ring, glint])


# ------------------------------------------------------------------ paper
def scrap(rng, x0, y0, x1, y1, torn=None, wobble=15):
    """A piece of paper: four scissor cuts that never run quite true, and sometimes a torn side."""
    j = lambda a: rng.uniform(-a, a)
    c = [(x0 + j(wobble), y0 + j(wobble)), (x1 + j(wobble), y0 + j(wobble)), (x1 + j(wobble), y1 + j(wobble)), (x0 + j(wobble), y1 + j(wobble))]
    pts = []
    for i in range(4):
        a, b = c[i], c[(i + 1) % 4]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        nx, ny = (b[1] - a[1]) / L, -(b[0] - a[0]) / L       # outward
        pts.append(a)
        if i == torn:
            n = max(6, int(L / 34))
            drift = 0.0
            for k in range(1, n):
                t = (k + j(.28)) / n
                drift = max(-15, min(15, drift + j(12)))
                d = drift + j(6)
                pts.append((a[0] + (b[0] - a[0]) * t + nx * d, a[1] + (b[1] - a[1]) * t + ny * d))
        elif L > 260 and rng.random() < .72:                   # the scissors changed direction half way
            t = rng.uniform(.3, .7)
            d = rng.choice((-1, 1)) * rng.uniform(6, 13)
            pts.append((a[0] + (b[0] - a[0]) * t + nx * d, a[1] + (b[1] - a[1]) * t + ny * d))
    return polygon(pts)


def round_scrap(rng, cx, cy, rx, ry):
    n = 15
    pts = []
    for i in range(n):
        a = 2 * math.pi * (i + rng.uniform(-.22, .22)) / n
        r = 1 + rng.uniform(-.028, .040)
        pts.append((cx + rx * r * math.cos(a), cy + ry * r * math.sin(a)))
    return polygon(pts)


def cut_round(rng, path, margin=21):
    """Paper cut close around a letter: a handful of straight snips that always clear it."""
    pts = [q for poly in flatten(path, 6) for q in poly]
    angles = sorted([a + rng.uniform(-7, 7) for a in (0, 90, 180, 270)] + [a + rng.uniform(-14, 14) for a in rng.sample((45, 135, 225, 315), rng.choice((1, 2, 2, 3)))])
    lines = []
    for a in angles:
        n = (math.cos(math.radians(a)), math.sin(math.radians(a)))
        lines.append((n, max(x * n[0] + y * n[1] for x, y in pts) + margin * rng.uniform(.85, 1.2)))
    out = []
    for (n0, h0), (n1, h1) in zip(lines, lines[1:] + lines[:1]):
        det = n0[0] * n1[1] - n0[1] * n1[0]
        out.append(((h0 * n1[1] - h1 * n0[1]) / det, (n0[0] * h1 - n1[0] * h0) / det))
    return polygon(out)


def specks(rng, x0, y0, x1, y1, n):
    """Dust from a bad photocopier."""
    out = []
    for _ in range(n):
        cx, cy, r = rng.uniform(x0, x1), rng.uniform(y0, y1), rng.uniform(4, 9.5)
        k = rng.randint(4, 6)
        out.append(polygon([(cx + r * rng.uniform(.6, 1.3) * math.cos(2 * math.pi * i / k), cy + r * rng.uniform(.6, 1.3) * math.sin(2 * math.pi * i / k)) for i in range(k)]))
    return union(out)


# ------------------------------------------------------------------ one clipping
def middle(path):
    x0, y0, x1, y1 = path.bounds
    return (x0 + x1) / 2, (y0 + y1) / 2


def clipping(ch, style):
    """The finished cutting of a character in one style: (letter, paper behind it, side space)."""
    # this text seeds the scissors: change it and every scrap is cut differently, so it keeps the first name
    rng = random.Random("elmahdy creepy 1|%s|%d" % (ch, style))
    small = ch in LOWER
    up = ch.upper()
    tilt = rng.choice((-1, 1)) * rng.uniform(1.4, 6.2)
    drop = rng.uniform(-20, 20)
    size = rng.uniform(.95, 1.06)
    if style == 0:
        p = moved(letters.draw(ch, HEADLINE), a=.93 * size, d=.93 * size)
        x0, y0, x1, y1 = p.bounds
        m = rng.uniform(42, 54)
        narrow = max(0, 250 - (x1 - x0)) / 2
        y0, y1 = min(y0, 0), max(y1, 490 if small else 640)
        if ch in "!?&$#@%":
            y0, y1 = p.bounds[1], p.bounds[3]
        paper = scrap(rng, x0 - m - narrow, y0 - m, x1 + m + narrow, y1 + m, torn=rng.choice((None, 0, 1, 2, 3)))
        p = turned(p, rng.uniform(-2.2, 2.2), *middle(p))
        px0, py0, px1, py1 = paper.bounds
        out = minus(minus(paper, p), specks(rng, px0, py0, px1, py1, 5))
        side = 11
    elif style == 1:
        p = moved(letters.draw(ch, FATFACE), a=1.04 * size, d=1.04 * size)
        out, paper, tilt, side = p, None, tilt * .7, 31
    elif style == 2:
        p = grown(letters.draw(ch, TYPEWRITER), 8)
        s = 1.03 * size
        p = moved(p, a=s, d=s)
        x0, y0, x1, y1 = p.bounds
        m = rng.uniform(48, 62)
        narrow = max(0, 270 - (x1 - x0)) / 2
        if ch not in BIG_SIGNS:
            y0, y1 = min(y0, 0), max(y1, 470 if small else 620)
        paper = scrap(rng, x0 - m - narrow, y0 - m, x1 + m + narrow, y1 + m, torn=rng.choice((0, 2, 0, 1, 3)))
        lift = minus(shifted(paper, 13, -13), paper)
        p = turned(p, rng.uniform(-2.6, 2.6), *middle(p))
        out = union([outlined(paper, 13), lift, p])
        side = 13
    elif style == 3:
        if up in "O":
            p = moved(eye(), a=.98 if small else 1.14, d=.98 if small else 1.14)
            p = shifted(p, 0, 262 if small else 330)
            cx, cy = middle(p)
            rx, ry = (306, 262) if small else (356, 306)
        else:
            s = (.70 if small else .84) * size
            p = moved(stencil(up), a=s, d=s)
            if small:
                p = shifted(p, 0, 18)
            x0, y0, x1, y1 = p.bounds
            cx, cy = middle(p)
            r = math.hypot(x1 - x0, y1 - y0) / 2
            rx = ry = r * .985 + 24
            p = turned(p, rng.uniform(-4, 4), cx, cy)
        paper = round_scrap(rng, cx, cy, rx, ry)
        out = minus(minus(paper, p), specks(rng, cx - rx * .7, cy - ry * .7, cx + rx * .7, cy + ry * .7, 5))
        side = 9
    elif style == 4:
        if ch in blackletter.DRAW:
            p = blackletter.draw(ch)
        else:                                  # signs a scribe never wrote: a second fat face cutting
            p = letters.draw(ch, FATFACE)
        s = 1.08 * size
        out, paper, tilt, side = moved(p, a=s, d=s), None, tilt * .55, 29
    else:
        s = (.80 if small else .98) * size
        p = moved(letters.draw(up, OUTLINE), a=s, d=s)
        out, paper, side = outlined(p, 25), None, 28
        if small:
            out = shifted(out, 0, 12)
    at = middle(out)
    out = shifted(tidy(turned(out, tilt, *at), 26), 0, drop)
    paper = cut_round(rng, out) if paper is None else shifted(turned(paper, tilt, *at), 0, drop)
    return out, paper, side


# ------------------------------------------------------------------ the same six, in Arabic
# A letter cut out of an Arabic word keeps a stump of the stroke that joined it to its neighbours,
# so every clipping is made for its place in the word and the scissors go straight through the joins.
AR_HEADLINE = Pen(126, 130, cap=700, x=344, desc=-168, wf=.98, k=.66, dots="square")
AR_FATFACE = Reed(172, 26, 62, cap=690, x=344, desc=-172, k=.57, dots="diamond", dot=112, dot_gap=62, join=48, eye=62)
AR_TYPEWRITER = Pen(60, 56, cap=640, x=318, desc=-166, wf=1.0, k=.57, dot=76, dot_gap=42, join=60)
AR_STENCIL = Pen(126, 118, cap=700, x=346, desc=-170, k=.60)
AR_NIB = Broad(132, 24, 42, cap=680, x=340, desc=-174, dots="nib", dot=98, dot_gap=34, r=78, join=72)
AR_OUTLINE = Pen(124, 114, cap=700, x=346, desc=-170, wf=1.04, k=.57, dot_gap=56)
AR_PENS = [AR_HEADLINE, AR_FATFACE, AR_TYPEWRITER, AR_STENCIL, AR_NIB, AR_OUTLINE]
AR_SCALE = (.95, 1.0, 1.05, .88, 1.03, .95)
BAND = (-300.0, 920.0)          # the lines the Latin clippings keep between


def bridged(body, pen, key="", t=42):
    """Stencil bridges, only where a stencil needs them: every closed counter gets one gap through
    its wall, so the middle does not fall out. The gap goes up from a counter over the line and
    down from one under it, and leaves the line itself whole. (A gap through every stroke, as in
    the Latin letters, takes an Arabic letter apart: a tooth comes off its line, a tail off its head.)"""
    B = pen.b(0)
    at = .22 if key in tuple("\u0635\u0636\u0637\u0638") else .5      # in a flat loop the gap sits by the tooth: in the middle it looks like the dot
    slots, holes = [], []
    for c in body.contours:
        if c.clockwise:                            # a hole (Path.area has no sign, so it cannot tell)
            x0, y0, x1, y1 = c.bounds
            x, y = x0 + (x1 - x0) * at, (y0 + y1) / 2
            holes.append((x, y, y0, y1))
    for x, y, y0, y1 in holes:
        beside = any(x - q[0] > 1 and abs(y - q[1]) < (y1 - y0) / 2 for q in holes)      # of two eyes side by side the right one opens downward
        slots.append(rect(x - t / 2, y, x + t / 2, y1 + B * 1.4) if y > B / 2 and not beside else rect(x - t / 2, y0 - B * 1.4, x + t / 2, y))
    return tidy(minus(body, union(slots))) if slots else body


def snips(rng, shape, far, lo, hi, yj, margin=21):
    """Paper cut close round a letter, as cut_round does it, but on a side where the letter joins
    its neighbour the scissors go straight through the joining stroke. Returns (letter, paper)."""
    pts = [q for poly in flatten(shape, 6) for q in poly]
    free = [a for a in (0, 90, 180, 270) if not (a == 0 and hi is not None) and not (a == 180 and lo is not None)]
    angles = [a + rng.uniform(-7, 7) for a in free] + [a + rng.uniform(-14, 14) for a in rng.sample((45, 135, 225, 315), rng.choice((1, 2, 2, 3)))]
    lines = []
    for a in angles:
        n = (math.cos(math.radians(a)), math.sin(math.radians(a)))
        lines.append((n, max(x * n[0] + y * n[1] for x, y in pts) + margin * rng.uniform(.85, 1.2)))
    for x, a in ((hi, 0), (lo, 180)):
        if x is not None:
            a += rng.uniform(-5, 5)
            n = (math.cos(math.radians(a)), math.sin(math.radians(a)))
            lines.append((n, x * n[0] + yj * n[1]))
    paper = polygon(chopped([(-9e3, -9e3), (9e3, -9e3), (9e3, 9e3), (-9e3, 9e3)], [(n[0], n[1], h) for n, h in lines]))      # one straight snip at a time
    return tidy(both(far, paper)), paper


def rim_specks(rng, paper, keep, n=5):
    """The dust of specks(), kept clear of the letter: in Arabic a speck next to a letter reads as one of its dots."""
    x0, y0, x1, y1 = paper.bounds
    kx0, ky0, kx1, ky1 = keep
    out = []
    for _ in range(40):
        if len(out) == n:
            break
        cx, cy, r = rng.uniform(x0, x1), rng.uniform(y0, y1), rng.uniform(4, 8.5)
        if kx0 - 34 < cx < kx1 + 34 and ky0 - 34 < cy < ky1 + 34:
            continue
        k = rng.randint(4, 6)
        out.append(polygon([(cx + r * rng.uniform(.6, 1.3) * math.cos(2 * math.pi * i / k), cy + r * rng.uniform(.6, 1.3) * math.sin(2 * math.pi * i / k)) for i in range(k)]))
    return union(out) if out else None


def clipping_ar(key, form, style, band=BAND):
    """The finished cutting of an Arabic letter in one position and one style:
    (letter, paper behind it, space at its left, space at its right)."""
    rng = random.Random("no cops arabic 1|%s|%s|%d" % (key, form, style))
    pen, s = AR_PENS[style], AR_SCALE[style]
    tilt = rng.choice((-1, 1)) * rng.uniform(1.4, 6.2)
    drop = rng.uniform(-20, 20)
    s *= rng.uniform(.95, 1.06)
    d = arabic.draw(key, form, pen)
    body = bridged(d.body, pen, key) if style == 3 else d.body
    far = tidy(union([body, d.marks])) if d.marks is not None else body       # the joins still run far out
    if style == 2:
        far = grown(far, 8)
    far = moved(far, a=s, d=s)
    reach = pen.flag("join", 54)
    mb = d.marks.bounds if d.marks is not None else (9e9, 0, -9e9, 0)
    lo = min(d.left - reach, mb[0] - 16) * s if d.left is not None else None
    hi = max(d.right + reach, mb[2] + 16) * s if d.right is not None else None
    yj = pen.b(0) / 2 * s
    cutbox = rect(lo if lo is not None else -9e3, -9e3, hi if hi is not None else 9e3, 9e3)
    p = both(far, cutbox)
    x0, y0, x1, y1 = p.bounds

    def sheet(m, least, floor):
        wide = max(0, least - (x1 - x0)) / 2
        return (lo - wide if lo is not None else x0 - m - wide, min(y0, 0) - m, hi + wide if hi is not None else x1 + m + wide, max(y1, min(floor, y1 + 170)) + m)
    if style == 0:
        paper = scrap(rng, *sheet(rng.uniform(42, 54), 250, 450), torn=rng.choice((None, 0, 1, 2, 3)))
        far = turned(far, rng.uniform(-2.2, 2.2), *middle(p))
        out = minus(paper, far)
        dust = rim_specks(rng, paper, (x0, y0, x1, y1))
        out = minus(out, dust) if dust is not None else out
        sides = (11, 11)
    elif style == 2:
        paper = scrap(rng, *sheet(rng.uniform(48, 62), 270, 430), torn=rng.choice((0, 2, 0, 1, 3)))
        lift = minus(shifted(paper, 13, -13), paper)
        far = turned(far, rng.uniform(-2.6, 2.6), *middle(p))
        out = union([outlined(paper, 13), lift, both(far, paper)])
        sides = (13, 13)
    elif style == 3:
        cx, cy = middle(p)
        rx = ry = math.hypot(x1 - x0, y1 - y0) / 2 * .985 + 24
        if key == "\u0647" and form == arabic.ISOL:       # the letter that looks like an O gets the eye of the O
            far = p = shifted(moved(eye(), a=.84, d=.84), 0, 222)
            (cx, cy), rx, ry = middle(p), 306 * .84, 262 * .84
        room = min(cy - band[0], band[1] - cy) - 34
        if ry > room:                                   # a circle too tall for the line is pressed into an oval
            ry = room
            rx = max(rx, max(abs(x - cx) / math.sqrt(1 - min(.96, ((y - cy) / (ry - 24)) ** 2)) for poly in flatten(p, 6) for x, y in poly) + 24)
        far = turned(far, rng.uniform(-4, 4), cx, cy)
        paper = round_scrap(rng, cx, cy, rx, ry)
        out = minus(paper, far)
        dust = rim_specks(rng, rect(cx - rx * .7, cy - ry * .7, cx + rx * .7, cy + ry * .7), p.bounds)
        out = minus(out, dust) if dust is not None else out
        sides = (9, 9)
    else:
        if style == 5:
            far = outlined(far, 25)
            p = both(far, cutbox)
        out, paper = snips(rng, p, far, lo, hi, yj)
        tilt *= {1: .7, 4: .55, 5: 1.0}[style]
        free = {1: 31, 4: 29, 5: 28}[style]
        sides = (free if lo is None else 10, free if hi is None else 10)
    at = middle(out)
    out = tidy(turned(out, tilt, *at), 26)
    paper = turned(paper, tilt, *at)
    low, top = min(out.bounds[1], paper.bounds[1]), max(out.bounds[3], paper.bounds[3])
    drop = max(band[0] - low + 2, min(band[1] - top - 2, drop))        # it stays between the lines the Latin letters set
    return shifted(out, 0, drop), shifted(paper, 0, drop), sides


# ------------------------------------------------------------------ what follows what
BIGRAMS = ("th he in er an re on at en nd ti es or te of ed is it al ar st to nt ng se ha as ou io le ve co me de hi ri ro ic ne ea ra ce "
           "li ch ll be ma si om ur ca el ta la ns di fo ho pe ec pr no ct us ac ot il tr ly nc et ut ss so rs un lo wa ge ie wh ee wi em ad ol rt po we na ul ni ts mo ow pa im mi ai sh ir su id os iv ia am fi ci vi pl ig tu ev ld ry mp fe bl ab gh ty op wo sa ay ex ke fr oo av ag if ap gr od bo sp rd do uc bu ei ov by rm ep tt oc fa ef cu rn sc gi da yo cr cl du ga qu ue ff ba ey ls va um pp ua up lu go ht ru ug ds lt pi rc rr eg au ck ew mu br bi pt ak pu ui rg ib tl ny ki rk ys ob mm fu ph og ms ye ud mb ip ub oi rl gu dr hr cc tw ft wn nu af hu nn eo vo rv nf xp gn sm fl iz ok nl my gl aw ju oa eq sy sl ps jo lf nv je nk kn gs dy hy ze ks xt bs ik dd pt")


# how often each letter turns up in English text, in percent
OFTEN = dict(zip("etaoinshrdlcumwfgypbvkjxqz", (12.7, 9.1, 8.2, 7.5, 7.0, 6.7, 6.3, 6.1, 6.0, 4.3, 4.0, 2.8, 2.8, 2.4, 2.4, 2.2, 2.0, 2.0, 1.9, 1.5, 1.0, .8, .15, .15, .1, .07)))


# the same two lists for Arabic, counted in a page of everyday prose. A pair is two letters that
# stand next to each other in a word; lam and alef are left out where they merge into one piece.
AR_BIGRAMS = ("ال لم وا في ين ما لح ير را من ها دي نا لى ار اء با بي رة لع "
              "ات ام لق يد لن إل هم لش ثم تا عل لص وي اح لك لس كت عا لي لخ "
              "قا لت لل مي دة حر هر بر ية وم رج اس ان مة عن عد عر كل دا لو "
              "ور وف مه سا لج ست لف عم مد نت سي يا تب قد يم ري رب قر حد يت "
              "تع رو صم ني يل اد رس مس مج تح جي حت مر مل اك لب ضي صب جد خر "
              "له كب كا حا اف وق لر جل مك يق مع يب خط إن رف لط رق قص وه سو "
              "شا صة ذا شر جم يح اج طا بت رد يس تخ خد دم ائ حك ون هن بع ظه "
              "يف عي غن يو أع نة وك حم اب بة ظر صد قه لذ وع بح ثا مف")
AR_OFTEN = dict(zip("الميورنتبدةفعحهقسجكأصخطثإىشضءغذظزئآؤ",
                    (15.3, 12.7, 7.2, 7.0, 5.2, 5.2, 4.1, 3.9, 3.2, 3.2, 3.0, 2.8, 2.8, 2.5, 2.4, 2.1, 1.9, 1.7, 1.7, 1.7, 1.6, 1.2, 1.0, .9, .8, .8, .7, .7, .6, .5, .4, .4,
                     .3, .3, .1, .1)))


def defaults(rng, letters=LOWER, bigrams=BIGRAMS, often=OFTEN):
    """A first clipping for every letter, chosen so common neighbours differ even in apps
    that do not run contextual alternates."""
    pairs = [(b[0], b[1], 1 / (i + 6)) for i, b in enumerate(bigrams.split())]
    d = {c: rng.randrange(6) for c in letters}

    def cost(d):
        s = sum(w * (4 if d[a] == d[b] else 1.5 if d[a] in DARK and d[b] in DARK else 0) for a, b, w in pairs)
        used = [sum(often[c] for c in letters if d[c] == k) for k in range(6)]
        return s + sum((u - 100 / 6) ** 2 for u in used) * .02
    best = cost(d)
    for _ in range(6000):
        a, b = rng.choice(letters), rng.choice(letters)
        t = dict(d)
        if rng.random() < .5:
            t[a] = rng.randrange(6)
        else:
            t[a], t[b] = d[b], d[a]
        c = cost(t)
        if c < best:
            d, best = t, c
    return d


def follow_table(rng):
    """next clipping = table[previous clipping][group of the letter]. Never the same twice,
    never two dark scraps side by side, and a repeated letter walks through at least four."""
    after = [[s for s in range(6) if s != k and not (s in DARK and k in DARK)] for k in range(6)]
    good = []                       # every rule one group of letters could follow
    for rule in itertools.product(*after):
        ok = True
        for start in range(6):
            seen, k = [], start
            while k not in seen:
                seen.append(k)
                k = rule[k]
            if len(seen) - seen.index(k) < 4:
                ok = False
                break
        if ok:
            good.append(rule)
    best = None
    for _ in range(4000):           # the six rules together should use all clippings evenly
        cols = rng.sample(good, 6)
        v = [1 / 6] * 6
        for _ in range(30):
            v = [sum(v[k] * sum(1 for c in cols if c[k] == s) / 6 for k in range(6)) for s in range(6)]
        variety = sum(len({c[k] for c in cols}) for k in range(6))
        score = (max(v) - min(v)) - variety * .01
        if best is None or score < best[0]:
            best = (score, cols)
    return [[best[1][g][k] for g in range(6)] for k in range(6)]


def ar_name(key, form=arabic.ISOL):
    """uni0628, uni0628.init, and uni06440627 for lam and alef in one piece: a name a PDF can read back as text."""
    n = "uni" + "".join("%04X" % ord(c) for c in key)
    return n if form == arabic.ISOL or key == arabic.TATWEEL else n + "." + form


def span_at(path, x):
    """The bottom and top of a shape on the upright line through x."""
    ys = []
    for poly in flatten(path, 6):
        for a, b in zip(poly, poly[1:] + poly[:1]):
            if (a[0] - x) * (b[0] - x) <= 0 and a[0] != b[0]:
                ys.append(a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0]))
    return (min(ys), max(ys)) if ys else (path.bounds[1], path.bounds[3])


AR_MARK = Pen(42, 42, unit=92)
MARK_UP, MARK_DOWN = 640, -150          # where a mark rides when an app does not place it


def build_arabic(glyphs, papers, cmap, band):
    """Adds the Arabic letters to the two fonts. Returns what the features need to know:
    (every letter in every position, its first clipping, the riding marks, their anchors)."""
    rng = random.Random("no cops arabic order")
    first = defaults(rng, arabic.LETTERS, AR_BIGRAMS, AR_OFTEN)
    first.update({pair: (first[arabic.LAM] + 3) % 6 for pair in arabic.LAM_ALEF})
    first[arabic.TATWEEL] = 1
    first.update({c: i % 6 for i, c in enumerate("\u0660\u0664\u0661\u0669\u0663\u0668\u0662\u0667\u0665\u0666")})
    keys = list(arabic.LETTERS) + arabic.LAM_ALEF + [arabic.TATWEEL] + list(arabic.FIGURES)

    def place(path, paper, sides):
        x0, _, x1, _ = path.bounds
        return shifted(path, sides[0] - x0, 0), shifted(paper, sides[0] - x0, 0), round(x1 - x0 + sides[0] + sides[1])

    names, start, cuts = [], {}, {}
    for key in keys:
        for form in arabic.forms(key):
            n = ar_name(key, form)
            names.append(n)
            start[n] = first[key]
            cuts[n] = [place(*clipping_ar(key, form, s, band)) for s in range(6)]
    n = ar_name(arabic.QUESTION)                    # the question mark of the Latin set, seen in a mirror
    names.append(n)
    start[n] = 3
    cuts[n] = []
    for s in range(6):
        path, paper, side = clipping("?", s)
        cuts[n].append(place(moved(path, a=-1), moved(paper, a=-1), (side, side)))
    for n in names:
        path, paper, adv = cuts[n][start[n]]
        glyphs[n], papers[n] = (path, adv), (paper, adv)
    for s in range(6):                              # one clipping after another, so a style is one run of glyphs
        for n in names:
            path, paper, adv = cuts[n][s]
            glyphs["%s.s%d" % (n, s + 1)], papers["%s.s%d" % (n, s + 1)] = (path, adv), (paper, adv)
    for key in keys:
        if len(key) == 1:
            cmap[ord(key)] = ar_name(key)
    cmap[ord(arabic.QUESTION)] = ar_name(arabic.QUESTION)

    signs = []
    for ch, latin in ((arabic.COMMA, ","), (arabic.SEMICOLON, ";")):      # the Latin signs, turned half way round
        r = random.Random("no cops arabic sign|" + ch)
        p = letters.draw(latin, STENCIL)
        p = turned(p, 180, *middle(p))
        p = shifted(p, 0, -4 - p.bounds[1])
        p = turned(p, r.choice((-1, 1)) * r.uniform(1.5, 5), *middle(p))
        paper = cut_round(r, p, 18)
        x0, _, x1, _ = p.bounds
        glyphs[ar_name(ch)], papers[ar_name(ch)] = (shifted(p, 30 - x0, 0), round(x1 - x0 + 60)), (shifted(paper, 30 - x0, 0), round(x1 - x0 + 60))
        cmap[ord(ch)] = ar_name(ch)
        signs.append(ar_name(ch))

    marks = {}
    for ch in arabic.MARKS:                         # vowel signs: small, no width, and placed by the font
        r = random.Random("no cops arabic mark|" + ch)
        p = arabic.mark(ch, AR_MARK)
        p = turned(p, r.uniform(-4, 4), 0, 0)
        up = ch in arabic.ABOVE
        x0, y0, x1, y1 = p.bounds
        p = shifted(p, -(x0 + x1) / 2, MARK_UP - y0 if up else MARK_DOWN - y1)
        x0, y0, x1, y1 = p.bounds
        glyphs[ar_name(ch)], papers[ar_name(ch)] = (p, 0), (cut_round(r, p, 15), 0)
        cmap[ord(ch)] = ar_name(ch)
        marks[ar_name(ch)] = (up, round(y0 - 6) if up else round(y1 + 6), round(y1 + 12) if up else round(y0 - 12))

    anchors = {}
    for n in names:
        for v, (path, paper, adv) in [(n, cuts[n][start[n]])] + [("%s.s%d" % (n, s + 1), cuts[n][s]) for s in range(6)]:
            xs = (adv * .74, adv * .27) if len(n.split(".")[0]) == 11 else (adv * .5,)      # lam and alef in one piece: a place over each
            anchors[v] = [(round(x), round(span_at(paper, x)[1] + 10), round(span_at(paper, x)[0] - 10)) for x in xs]
    return names, start, signs, marks, anchors


def build(out=OUT):
    rng = random.Random("elmahdy creepy order")
    first = defaults(rng)
    first.update({c: (first[c.lower()] + 2) % 6 for c in CAPS})
    first.update({c: i % 6 for i, c in enumerate("0419382756")})
    first.update({c: s for c, s in zip(BIG_SIGNS, (1, 0, 4, 2, 3, 0, 2))})
    chars = LOWER + CAPS + FIGURES + BIG_SIGNS

    glyphs, papers, cmap, variants, behind = {}, {}, {0x20: "space", 0xA0: "space"}, {}, {}
    top, low = 0, 0

    def place(path, paper, side):
        x0, y0, x1, y1 = path.bounds
        return shifted(path, side - x0, 0), shifted(paper, side - x0, 0), round(x1 - x0 + 2 * side), y0, y1

    for ch in chars:
        n = name_of(ch)
        variants[ch], behind[ch] = [], []
        for s in range(6):
            path, paper, adv, y0, y1 = place(*clipping(ch, s))
            low, top = min(low, y0, paper.bounds[1]), max(top, y1, paper.bounds[3])
            variants[ch].append((path, adv))
            behind[ch].append((paper, adv))
        glyphs[n], papers[n] = variants[ch][first[ch]], behind[ch][first[ch]]
        cmap[ord(ch)] = n
    for ch in chars:
        for s in range(6):
            glyphs["%s.s%d" % (name_of(ch), s + 1)] = variants[ch][s]
            papers["%s.s%d" % (name_of(ch), s + 1)] = behind[ch][s]
    for ch in SMALL_SIGNS:
        r = random.Random("elmahdy creepy sign|" + ch)
        p = letters.draw(ch, FATFACE if ch in "'\"\u2018\u2019\u201c\u201d" else STENCIL)
        p = turned(p, r.choice((-1, 1)) * r.uniform(1.5, 5), *middle(p))
        path, paper, adv, y0, y1 = place(p, cut_round(r, p, 18), 30)
        low, top = min(low, y0), max(top, y1)
        glyphs[name_of(ch)], papers[name_of(ch)] = (path, adv), (paper, adv)
        cmap[ord(ch)] = name_of(ch)
    cmap.update({0x2010: "hyphen", 0x2011: "hyphen", 0x2212: "endash"})
    ascent, descent = int(math.ceil(top / 10) * 10), int(math.floor(low / 10) * 10)      # the Latin letters set the lines

    table = follow_table(rng)
    ar, ar_first, ar_signs, marks, anchors = build_arabic(glyphs, papers, cmap, (descent, ascent))
    latin = [name_of(c) for c in chars]
    base = latin + ar
    start = {**{name_of(c): first[c] for c in chars}, **ar_first}
    f = ["languagesystem DFLT dflt;", "languagesystem latn dflt;", "languagesystem arab dflt;"]
    for k in range(6):
        own = [n for n in base if start[n] == k]
        f.append("@D%d = [%s];" % (k, " ".join(own)))
        f.append("@S%d = [%s];" % (k, " ".join(own + [n + ".s%d" % (k + 1) for n in base])))
    f.append("@SIGNS = [%s];" % " ".join([name_of(c) for c in SMALL_SIGNS] + ar_signs))
    f.append("@BASE = [%s];" % " ".join(base))

    # Arabic: the place in the word first, then lam and alef as one piece, and only then the shuffle
    lam = ar_name(arabic.LAM)
    whole = [ar_name(p, form) for p in arabic.LAM_ALEF for form in (arabic.ISOL, arabic.FINA)]
    pieces = [n + v for n in whole for v in [""] + [".s%d" % (s + 1) for s in range(6)]]
    f.append("@MARKS = [%s];" % " ".join(marks))
    f.append("table GDEF { GlyphClassDef [%s], [%s], @MARKS, ; } GDEF;" % (
        " ".join(n for n in glyphs if n not in marks and n not in pieces), " ".join(pieces)))
    for form in (arabic.INIT, arabic.MEDI, arabic.FINA):
        subs = ["sub %s by %s;" % (ar_name(c), ar_name(c, form)) for c in arabic.LETTERS if form in arabic.forms(c)]
        f.append("feature %s { %s } %s;" % (form, " ".join(subs), form))
    subs = []
    for a in arabic.ALEFS:
        subs.append("sub %s.init %s by %s;" % (lam, ar_name(a, arabic.FINA), ar_name(arabic.LAM + a)))
        subs.append("sub %s.medi %s by %s;" % (lam, ar_name(a, arabic.FINA), ar_name(arabic.LAM + a, arabic.FINA)))
    f.append("feature rlig { lookupflag IgnoreMarks; %s } rlig;" % " ".join(subs))

    for k in range(6):
        f.append("lookup to%d { sub @BASE by [%s]; } to%d;" % (k, " ".join(n + ".s%d" % (k + 1) for n in base), k))
    for k in range(6):          # Arabic shaping runs the shuffle before a stylistic set, so a set also takes back what the shuffle dealt
        rest = [j for j in range(6) if j != k]
        f.append("lookup only%d { sub [%s] by [%s]; } only%d;" % (
            k, " ".join(n + ".s%d" % (j + 1) for j in rest for n in base), " ".join(n + ".s%d" % (k + 1) for j in rest for n in base), k))
    f.append("feature aalt { %s } aalt;" % " ".join("sub %s from [%s];" % (n, " ".join("%s.s%d" % (n, k + 1) for k in range(6))) for n in base))
    for k in range(6):
        f.append('feature ss%02d { featureNames { name "%s"; }; lookup to%d; lookup only%d; } ss%02d;' % (k + 1, LABELS[k], k, k, k + 1))
    rules = []
    for gap in ("", " space", " @SIGNS", " @SIGNS space"):
        for k in range(6):
            for g in range(6):
                rules.append("sub @S%d%s @D%d' lookup to%d;" % (k, gap, g, table[k][g]))
    f.append("feature calt { lookup shuffle { lookupflag IgnoreMarks; %s } shuffle; } calt;" % "\n".join(rules))

    # the vowel signs ride on whatever clipping the shuffle left there
    for n, (up, own, nxt) in marks.items():
        f.append("markClass %s <anchor 0 %d> @%s;" % (n, own, "OVER" if up else "UNDER"))
    pos = []
    for n in ar:
        for v in [n] + ["%s.s%d" % (n, s + 1) for s in range(6)]:
            spots = anchors[v]
            if len(spots) == 1:
                x, hi, lo = spots[0]
                pos.append("pos base %s <anchor %d %d> mark @OVER <anchor %d %d> mark @UNDER;" % (v, x, hi, x, lo))
            else:
                pos.append("pos ligature %s %s;" % (v, " ligComponent ".join("<anchor %d %d> mark @OVER <anchor %d %d> mark @UNDER" % (x, hi, x, lo) for x, hi, lo in spots)))
    f.append("feature mark { %s } mark;" % "\n".join(pos))
    stack = ["pos mark %s <anchor 0 %d> mark @%s;" % (n, nxt, "OVER" if up else "UNDER") for n, (up, own, nxt) in marks.items()]
    f.append("feature mkmk { %s } mkmk;" % "\n".join(stack))

    size = dict(space=235, ascent=ascent, descent=descent, cap=700, x=490, version=VERSION)
    files = write_font(FAMILY, glyphs, cmap, "\n".join(f), out, sample="We have your typewriter",
                       about="A ransom note you can type, in Latin and Arabic: six clippings of every letter, reshuffled as the text runs. Inspired by the ransom note text effect; every letter is an original drawing.", **size)
    files += write_font(FAMILY, papers, cmap, "\n".join(f), out, style="Paper", sample="We have your typewriter",
                        about="The paper behind No cops. Set the same words in it, color them, and place them underneath.", **size)
    return files, len(glyphs) + 2, (ascent, descent), table, first


if __name__ == "__main__":
    files, n, v, table, _ = build()
    print(n, "glyphs, vertical", v, ", ".join("%s %.1f KB" % (os.path.basename(p), os.path.getsize(p) / 1024) for p in files))
    print("order", table)

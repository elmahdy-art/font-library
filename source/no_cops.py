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
"""
import itertools
import math
import os
import random

import blackletter
import letters
from proof import flatten
from fontio import name_of, write_font
from letters import CAPS, FIGURES, LOWER
from typekit import Pen, both, ellipse, grown, minus, moved, outlined, polygon, rect, shifted, tidy, turned, union
import pathops

FAMILY = "No cops"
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


# ------------------------------------------------------------------ what follows what
BIGRAMS = ("th he in er an re on at en nd ti es or te of ed is it al ar st to nt ng se ha as ou io le ve co me de hi ri ro ic ne ea ra ce "
           "li ch ll be ma si om ur ca el ta la ns di fo ho pe ec pr no ct us ac ot il tr ly nc et ut ss so rs un lo wa ge ie wh ee wi em ad ol rt po we na ul ni ts mo ow pa im mi ai sh ir su id os iv ia am fi ci vi pl ig tu ev ld ry mp fe bl ab gh ty op wo sa ay ex ke fr oo av ag if ap gr od bo sp rd do uc bu ei ov by rm ep tt oc fa ef cu rn sc gi da yo cr cl du ga qu ue ff ba ey ls va um pp ua up lu go ht ru ug ds lt pi rc rr eg au ck ew mu br bi pt ak pu ui rg ib tl ny ki rk ys ob mm fu ph og ms ye ud mb ip ub oi rl gu dr hr cc tw ft wn nu af hu nn eo vo rv nf xp gn sm fl iz ok nl my gl aw ju oa eq sy sl ps jo lf nv je nk kn gs dy hy ze ks xt bs ik dd pt")


# how often each letter turns up in English text, in percent
OFTEN = dict(zip("etaoinshrdlcumwfgypbvkjxqz", (12.7, 9.1, 8.2, 7.5, 7.0, 6.7, 6.3, 6.1, 6.0, 4.3, 4.0, 2.8, 2.8, 2.4, 2.4, 2.2, 2.0, 2.0, 1.9, 1.5, 1.0, .8, .15, .15, .1, .07)))


def defaults(rng):
    """A first clipping for every letter, chosen so common neighbours differ even in apps
    that do not run contextual alternates."""
    pairs = [(b[0], b[1], 1 / (i + 6)) for i, b in enumerate(BIGRAMS.split())]
    d = {c: rng.randrange(6) for c in LOWER}

    def cost(d):
        s = sum(w * (4 if d[a] == d[b] else 1.5 if d[a] in DARK and d[b] in DARK else 0) for a, b, w in pairs)
        used = [sum(OFTEN[c] for c in LOWER if d[c] == k) for k in range(6)]
        return s + sum((u - 100 / 6) ** 2 for u in used) * .02
    best = cost(d)
    for _ in range(6000):
        a, b = rng.choice(LOWER), rng.choice(LOWER)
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

    table = follow_table(rng)
    base = [name_of(c) for c in chars]
    f = ["languagesystem DFLT dflt;", "languagesystem latn dflt;"]
    for k in range(6):
        f.append("@D%d = [%s];" % (k, " ".join(name_of(c) for c in chars if first[c] == k)))
        f.append("@S%d = [%s];" % (k, " ".join([name_of(c) for c in chars if first[c] == k] + [n + ".s%d" % (k + 1) for n in base])))
    f.append("@SIGNS = [%s];" % " ".join(name_of(c) for c in SMALL_SIGNS))
    f.append("@BASE = [%s];" % " ".join(base))
    for k in range(6):
        f.append("lookup to%d { sub @BASE by [%s]; } to%d;" % (k, " ".join(n + ".s%d" % (k + 1) for n in base), k))
    f.append("feature aalt { %s } aalt;" % " ".join("sub %s from [%s];" % (n, " ".join("%s.s%d" % (n, k + 1) for k in range(6))) for n in base))
    for k in range(6):
        f.append('feature ss%02d { featureNames { name "%s"; }; lookup to%d; } ss%02d;' % (k + 1, LABELS[k], k, k + 1))
    rules = []
    for gap in ("", " space", " @SIGNS", " @SIGNS space"):
        for k in range(6):
            for g in range(6):
                rules.append("sub @S%d%s @D%d' lookup to%d;" % (k, gap, g, table[k][g]))
    f.append("feature calt { lookup shuffle { %s } shuffle; } calt;" % "\n".join(rules))
    ascent, descent = int(math.ceil(top / 10) * 10), int(math.floor(low / 10) * 10)
    size = dict(space=235, ascent=ascent, descent=descent, cap=700, x=490)
    files = write_font(FAMILY, glyphs, cmap, "\n".join(f), out, sample="We have your typewriter",
                       about="A ransom note you can type: six clippings of every letter, reshuffled as the text runs. Inspired by the ransom note text effect; every letter is an original drawing.", **size)
    files += write_font(FAMILY, papers, cmap, "\n".join(f), out, style="Paper", sample="We have your typewriter",
                        about="The paper behind No cops. Set the same words in it, color them, and place them underneath.", **size)
    return files, len(glyphs) + 2, (ascent, descent), table, first


if __name__ == "__main__":
    files, n, v, table, _ = build()
    print(n, "glyphs, vertical", v, ", ".join("%s %.1f KB" % (os.path.basename(p), os.path.getsize(p) / 1024) for p in files))
    print("order", table)

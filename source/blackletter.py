"""blackletter: letters written with a broad nib held at 42 degrees.

Every letter is a few pen paths. Moving along the nib gives a hairline, moving across it
gives the full width, which is where the thick and thin of the style comes from.
"""
import math

from typekit import Glyph, Pen, polygon, tidy, union

NIB, EDGE, TILT = 128.0, 24.0, 42.0
X, C = 500, 700
A = 52          # how far a stem steps sideways at its broken ends
H = 36


def _corners(w=NIB, t=EDGE, a=TILT):
    u = (math.cos(math.radians(a)), math.sin(math.radians(a)))
    v = (-u[1], u[0])
    return [(u[0] * sx * w / 2 + v[0] * sy * t / 2, u[1] * sx * w / 2 + v[1] * sy * t / 2) for sx, sy in ((1, 1), (1, -1), (-1, -1), (-1, 1))]


def _hull(pts):
    pts = sorted(set((round(x, 3), round(y, 3)) for x, y in pts))

    def half(ps):
        out = []
        for p in ps:
            while len(out) > 1 and (out[-1][0] - out[-2][0]) * (p[1] - out[-2][1]) - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0]) <= 0:
                out.pop()
            out.append(p)
        return out
    a, b = half(pts), half(pts[::-1])
    return a[:-1] + b[:-1]


def write(*paths, w=NIB, t=EDGE, tilt=TILT):
    """Sweep the nib along each path. A path is a list of points, or (points, width, edge)."""
    parts = []
    for path in paths:
        nib = _corners(w, t, tilt)
        if isinstance(path, tuple):
            nib, path = _corners(path[1], path[2], tilt), path[0]
        for a, b in zip(path, path[1:]):
            parts.append(polygon(_hull([(a[0] + n[0], a[1] + n[1]) for n in nib] + [(b[0] + n[0], b[1] + n[1]) for n in nib])))
    return parts


def bar(x0, x1, y, t=46):
    """A crossbar with the ends cut at the nib's angle."""
    s = t / 2 / math.tan(math.radians(TILT))
    return [polygon([(x0 - s, y - t / 2), (x1 - s, y - t / 2), (x1 + s, y + t / 2), (x0 + s, y + t / 2)])]


def hair(x, y0, y1, t=22):
    return [polygon([(x - t / 2, y0 - 9), (x + t / 2, y0 + 9), (x + t / 2, y1 + 9), (x - t / 2, y1 - 9)])]


def diamond(x, y, s=.62):
    return write([(x - 26 * s, y + 26 * s), (x + 26 * s, y - 26 * s)], w=NIB * s, t=EDGE)


def stem(x, y1, y0=0, head=True, foot=True):
    p = [(x - H, y1 - 50), (x, y1 - 50 - H)] if head else [(x, y1 - 50)]
    return p + ([(x, y0 + 50 + H), (x + H, y0 + 50)] if foot else [(x, y0 + 50)])


L, R = 60, 262          # the two stems of a small letter
l_, r_ = 70, 392        # the two sides of a capital
M = (l_ + r_) / 2


def _o(a, b, lo, hi, k=A):
    s = math.tan(math.radians(TILT))
    d = (b - a - k) * s
    return [(a, hi - 50 - d), (a, lo + 50 + k), (a + k, lo + 50), (b, lo + 50 + d), (b, hi - 50 - k), (b - k, hi - 50), (a, hi - 50 - d)]


SMALL = {
    "a": lambda: write([(L, 366), (R - A, 450), (R, 398), (R, 102), (R + 44, 50)], [(R, 318), (L, 200), (L, 102), (L + A, 50), (R, 172)]),
    "b": lambda: write([(L - H, 680), (L, 644), (L, 102), (L + A, 50), (R, 186), (R, 398), (R - A, 450), (L, 318)]),
    "c": lambda: write([(R + 14, 392), (R - 42, 450), (L, 314), (L, 102), (L + A, 50), (R + 16, 160)]),
    "d": lambda: write(_o(L, R, 0, X), [(L - 14, 660), (R, 400)]),
    "e": lambda: write([(L, 236), (R + 6, 336), (R + 6, 392), (R - 48, 450), (L, 314), (L, 102), (L + A, 50), (R + 18, 160)]),
    "f": lambda: write([(L + 176, 616), (L + 120, 670), (L, 560), (L, 86), (L - 30, 50)]) + bar(L - 84, L + 150, 452),
    "g": lambda: write(_o(L, R, 0, X), [(R, 400), (R, -66), (R - 62, -128), (L - 26, -36)]),
    "h": lambda: write(stem(L, 730), [(L, 336), (R - A, 450), (R, 398), (R, 30), (R - 70, -46)]),
    "i": lambda: write(stem(L, X)) + diamond(L, 640),
    "j": lambda: write([(L - H, 450), (L, 414), (L, -66), (L - 74, -134)]) + diamond(L, 640),
    "k": lambda: write(stem(L, 730), [(L, 322), (R - 60, 450), (R - 8, 398), (L + 40, 262)], [(L + 60, 280), (R - 6, 156), (R - 6, 102), (R + 42, 50)]),
    "l": lambda: write(stem(L, 730)),
    "m": lambda: write(stem(L, X), [(L, 336), (R - A, 450), (R, 398), (R, 86), (R + H, 50)],
                       [(R, 336), (R * 2 - L - A, 450), (R * 2 - L, 398), (R * 2 - L, 86), (R * 2 - L + H, 50)]),
    "n": lambda: write(stem(L, X), [(L, 336), (R - A, 450), (R, 398), (R, 86), (R + H, 50)]),
    "o": lambda: write(_o(L, R, 0, X)),
    "p": lambda: write([(L - H, 450), (L, 414), (L, -150)], [(L, 330), (R - A, 450), (R, 398), (R, 186), (L + A, 50), (L, 102)]),
    "q": lambda: write(_o(L, R, 0, X), [(R, 400), (R, -150)]),
    "r": lambda: write(stem(L, X), [(L, 336), (L + 104, 450), (L + 158, 396)]),
    "s": lambda: write([(R - 4, 392), (R - 60, 450), (L, 340), (R - 10, 182), (L + 40, 50), (L - 18, 108)]),
    "t": lambda: write([(L, 590), (L, 102), (L + A, 50), (L + 156, 146)]) + bar(L - 80, L + 146, 452),
    "u": lambda: write([(L - H, 450), (L, 414), (L, 102), (L + A, 50), (R, 172)], stem(R, X)),
    "v": lambda: write([(L - H, 450), (L, 414), (L, 118), (L + 66, 50), (R, 192), (R, 398), (R - A, 450)]),
    "w": lambda: write([(L - H, 450), (L, 414), (L, 102), (L + A, 50), (R, 172)], [(R - H, 450), (R, 414), (R, 118), (R + 66, 50), (R * 2 - L, 192), (R * 2 - L, 398), (R * 2 - L - A, 450)]),
    "x": lambda: write([(L - 26, 450), (R + 30, 50)], ([(R + 10, 450), (L - 10, 50)], NIB * .74, 58)) + bar(L + 14, R - 10, 250, 40),
    "y": lambda: write([(L - H, 450), (L, 414), (L, 118), (L + 60, 50), (R, 180)], [(R - H, 450), (R, 414), (R, 40), (L + 6, -132)]),
    "z": lambda: write([(L - 20, 396), (L + 34, 450)], ([(R + 6, 424), (L + 4, 74)], NIB * .66, 62), [(R - 30, 50), (R + 24, 104)]) + bar(L + 6, R - 4, 436, 78) + bar(L + 4, R + 2, 62, 78),
}

LARGE = {
    "A": lambda: write([(M + 26, 650), (l_ + 6, 470), (l_ + 6, 118), (l_ - 58, 50)], [(l_ + 70, 668), (r_, 540), (r_, 102), (r_ + A, 50)]) + bar(l_, r_, 292),
    "B": lambda: write([(l_ - H, 650), (l_, 614), (l_, 102), (l_ + A, 50), (r_, 214), (r_, 306), (r_ - 74, 378), (l_, 300)], [(l_, 540), (r_ - 104, 650), (r_ - 30, 576), (r_ - 30, 452), (r_ - 104, 378)]),
    "C": lambda: write([(r_ + 14, 574), (r_ - 62, 650), (l_, 420), (l_, 126), (l_ + 76, 50), (r_ + 26, 206)]) + hair(M + 6, 190, 520),
    "D": lambda: write([(l_ - 40, 650), (l_, 610), (l_, 126), (l_ + 76, 50), (r_, 240), (r_, 530), (r_ - 120, 650), (l_, 540)]) + hair(M + 6, 190, 540),
    "E": lambda: write([(r_ + 4, 574), (r_ - 72, 650), (l_, 420), (l_, 126), (l_ + 76, 50), (r_ + 16, 196)]) + bar(l_, r_ - 14, 356, 60),
    "F": lambda: write([(l_ - 40, 566), (l_ + 44, 650), (l_ + 44, 102), (l_ - 10, 50)], [(l_ + 60, 598), (l_ + 118, 650), (r_ + 4, 560)]) + bar(l_ - 20, r_ - 50, 372, 56),
    "G": lambda: write([(r_ + 10, 574), (r_ - 66, 650), (l_, 420), (l_, 126), (l_ + 76, 50), (r_, 206), (r_, 318), (r_ - 62, 380)]) + hair(M + 2, 200, 520),
    "H": lambda: write([(l_ - H, 650), (l_, 614), (l_, 102), (l_ + A, 50)], [(l_, 360), (r_ - 66, 486), (r_, 420), (r_, 40), (r_ - 86, -56)]),
    "I": lambda: write([(l_ - 20, 566), (l_ + 64, 650), (l_ + 64, 110), (l_ + 4, 50)], [(l_ + 64, 86), (l_ + 110, 50)]) + diamond(l_ - 26, 350),
    "J": lambda: write([(l_ - 20, 566), (l_ + 64, 650), (l_ + 64, 20), (l_ - 40, -84)]) + diamond(l_ - 26, 330),
    "K": lambda: write([(l_ - H, 650), (l_, 614), (l_, 102), (l_ + 40, 50)], [(l_, 416), (r_ - 74, 650), (r_ - 14, 590), (l_ + 60, 356)], [(l_ + 90, 386), (r_, 190), (r_, 102), (r_ + A, 50)]),
    "L": lambda: write([(l_ - H, 650), (l_, 614), (l_, 126), (l_ + 76, 50), (r_ + 14, 206)], [(l_, 560), (l_ + 88, 640)]),
    "M": lambda: write([(l_, 560), (l_, 118), (l_ - 58, 50)], [(l_, 470), (l_ + 176, 650), (l_ + 236, 590), (l_ + 236, 86), (l_ + 272, 50)], [(l_ + 236, 470), (l_ + 412, 650), (l_ + 472, 590), (l_ + 472, 102), (l_ + 524, 50)]),
    "N": lambda: write([(l_ - 40, 620), (l_, 580), (l_, 118), (l_ - 58, 50)], [(l_, 440), (r_ - 90, 650), (r_, 560), (r_, 102), (r_ + A, 50)]),
    "O": lambda: write(_o(l_, r_, 0, C, 84)) + hair(M, 200, 500),
    "P": lambda: write([(l_ - H, 650), (l_, 614), (l_, -80)], [(l_, 520), (r_ - 90, 650), (r_, 560), (r_, 390), (l_ + 76, 212), (l_, 288)]),
    "Q": lambda: write(_o(l_, r_, 0, C, 84), [(M - 10, 150), (r_ + 46, -64)]) + hair(M, 220, 500),
    "R": lambda: write([(l_ - H, 650), (l_, 614), (l_, 102), (l_ + 36, 50)], [(l_, 530), (r_ - 104, 650), (r_ - 24, 570), (r_ - 24, 452), (l_ + 40, 300)], [(l_ + 90, 352), (r_, 170), (r_, 102), (r_ + A, 50)]),
    "S": lambda: write([(r_ - 6, 572), (r_ - 84, 650), (l_ + 4, 510), (r_ - 6, 234), (l_ + 78, 50), (l_ - 16, 144)]) + hair(M + 4, 440, 580),
    "T": lambda: write([(l_ - 44, 540), (l_ + 50, 634), (r_ + 34, 560)], [(M + 10, 600), (l_ + 10, 440), (l_ + 10, 126), (l_ + 86, 50), (r_ + 20, 200)]) + hair(M + 40, 200, 560),
    "U": lambda: write([(l_ - 40, 650), (l_, 610), (l_, 126), (l_ + 76, 50), (r_, 220)], [(r_ - 60, 650), (r_, 590), (r_, 102), (r_ + A, 50)]) + hair(M + 6, 210, 590),
    "V": lambda: write([(l_ - 40, 650), (l_, 610), (l_, 150), (l_ + 100, 50), (r_, 250), (r_, 570), (r_ - 80, 650)]) + hair(M + 6, 210, 590),
    "W": lambda: write([(l_ - 40, 650), (l_, 610), (l_, 126), (l_ + 76, 50), (l_ + 250, 206)],
                       [(l_ + 210, 650), (l_ + 250, 610), (l_ + 250, 150), (l_ + 350, 50), (l_ + 510, 206), (l_ + 510, 570), (l_ + 430, 650)]),
    "X": lambda: write([(l_ - 30, 650), (r_ + 34, 50)], ([(r_ + 10, 640), (l_ - 10, 60)], NIB * .74, 60)) + bar(l_ + 50, r_ - 46, 350, 46),
    "Y": lambda: write([(l_ - 40, 650), (l_, 610), (l_, 330), (l_ + 84, 246), (r_, 360)], [(r_ - 60, 650), (r_, 590), (r_, 110), (l_ + 60, -90)]),
    "Z": lambda: write([(l_ - 30, 570), (l_ + 50, 650)], ([(r_ + 4, 620), (l_ + 4, 80)], NIB * .70, 66), [(r_ - 40, 50), (r_ + 40, 130)]) + bar(l_ + 14, r_ - 6, 636, 82) + bar(l_ + 4, r_ + 2, 64, 82) + bar(l_ + 44, r_ - 40, 350, 44),
}

FIGURE = {
    "0": lambda: write(_o(l_, r_ - 60, 0, C, 70)),
    "1": lambda: write([(l_ - 30, 540), (l_ + 80, 650), (l_ + 80, 86), (l_ + 44, 50)], [(l_ + 80, 86), (l_ + 116, 50)]),
    "2": lambda: write([(l_ - 10, 560), (l_ + 80, 650)], [(l_ + 80, 650), (r_ - 60, 530), (r_ - 60, 440), (l_ - 4, 80)], [(r_ - 70, 50), (r_ - 6, 114)]) + bar(l_, r_ - 50, 64, 82),
    "3": lambda: write([(l_ - 10, 560), (l_ + 80, 650), (r_ - 74, 560), (r_ - 74, 470), (l_ + 80, 350)], [(l_ + 120, 378), (r_ - 50, 290), (r_ - 50, 206), (l_ + 76, 50), (l_ - 20, 146)]),
    "4": lambda: write([(l_ + 150, 650), (l_ - 10, 250)], [(l_ + 214, 470), (l_ + 214, 50)]) + bar(l_ - 20, r_ + 10, 214, 84),
    "5": lambda: write([(l_ + 6, 620), (l_ + 6, 396)], [(l_ + 6, 396), (l_ + 90, 440), (r_ - 60, 330), (r_ - 60, 206), (l_ + 76, 50), (l_ - 20, 146)]) + bar(l_, r_ - 40, 636, 82),
    "6": lambda: write([(r_ - 60, 590), (r_ - 116, 650), (l_, 470), (l_, 126), (l_ + 70, 50), (r_ - 60, 206), (r_ - 60, 330), (r_ - 140, 410), (l_, 300)]),
    "7": lambda: write([(l_ - 24, 560), (l_ + 50, 634)], [(r_ - 40, 610), (l_ + 90, 330), (l_ + 90, 50)]) + bar(l_, r_ - 40, 636, 82),
    "8": lambda: write([(l_ + 30, 470), (l_ + 30, 540), (l_ + 120, 650), (r_ - 84, 560), (r_ - 84, 490), (l_ + 6, 250), (l_ + 6, 120), (l_ + 76, 50), (r_ - 54, 176), (r_ - 54, 270), (l_ + 30, 470)]),
    "9": lambda: write([(l_ + 4, 120), (l_ + 70, 50), (r_ - 60, 220), (r_ - 60, 570), (r_ - 134, 650), (l_, 490), (l_, 370), (l_ + 76, 294), (r_ - 60, 400)]),
}

SIGN = {
    ".": lambda: diamond(L, 52, .82),
    ",": lambda: diamond(L, 52, .82) + write(([(L + 16, 34), (L - 34, -70)], NIB * .3, EDGE)),
    "!": lambda: write([(L - 26, 650), (L, 624), (L, 236)]) + diamond(L, 52, .82),
    "?": lambda: write([(L - 20, 560), (L + 70, 650), (R + 6, 550), (R + 6, 462), (L + 84, 330), (L + 84, 226)]) + diamond(L + 84, 52, .82),
    "-": lambda: bar(L, R + 20, 250, 76),
    "&": lambda: write([(r_ + 30, 50), (l_ + 40, 480), (l_ + 40, 560), (l_ + 120, 650), (r_ - 90, 570), (r_ - 90, 500), (l_, 260), (l_, 126), (l_ + 76, 50), (r_ + 10, 250)]),
}

DRAW = {**SMALL, **LARGE, **FIGURE, **SIGN}


def draw(ch): return tidy(union(DRAW[ch]()))


if __name__ == "__main__":
    import sys
    from proof import sheet
    from typekit import shifted
    rows = []
    for text in ("abcdefghijklm", "nopqrstuvwxyz", "ABCDEFGHIJKLM", "NOPQRSTUVWXYZ", "0123456789.,!?-&"):
        row = []
        for ch in text:
            g = draw(ch)
            x0, _, x1, _ = g.bounds
            row.append((shifted(g, 22 - x0, 0), x1 - x0 + 44))
        rows.append(row)
    print(sheet(rows, sys.argv[1], em=110, lines=(0, X, C), lead=1.12))

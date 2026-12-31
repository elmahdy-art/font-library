"""Hang Tight, a display typeface by Mohamed Elmahdy.

Inspired by the upside down text effect: type normally and every letter comes out on its
head, still in reading order. The idea of the drawing: the letters hang from the line
instead of standing on it, so all the weight is at the ceiling and thins as it drops.

One file, three positions:
  default  hanging, each letter flipped where it stands
  ss01     turned, each letter spun half a turn (for text read with the page turned around)
  ss02     right way up, for a reflection under or over the hanging line
"""
import os

import letters
from fontio import bearings, kerning, name_of, profile, write_font
from letters import CAPS, FIGURES, LOWER, SIGNS
from typekit import Pen, moved, shifted

FAMILY = "Hang Tight"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "fonts", FAMILY)
CEILING = 500          # letters flip around the middle of the small letters
GAP = 122              # the white between two stems


def stem(y): return 204 - .205 * abs(y)


PEN = Pen(stem, lambda y: stem(y) * .73, x=500, cap=700, asc=740, desc=-220, k=.565, hang=True, h_bar=.47, a_bar=.24, mark_dot=.86)

ALSO = {0x00A0: "space", 0x2010: "hyphen", 0x2011: "hyphen", 0x2212: "endash"}


def build(out=OUT):
    drawn, meas = {}, {}
    for ch in CAPS + LOWER + FIGURES + SIGNS:
        path = letters.draw(ch, PEN)
        prof = profile(path)
        lsb, rsb = bearings(path, prof, PEN.x, PEN.cap, GAP)
        x0, _, x1, _ = path.bounds
        path = shifted(path, lsb - x0, 0)
        adv = round(x1 - x0 + lsb + rsb)
        drawn[ch] = (path, adv)
        meas[name_of(ch)] = (profile(path), adv)
    pairs = kerning(meas, PEN.x, PEN.cap, GAP)

    glyphs, cmap = {}, {0x20: "space"}
    for ch, (path, adv) in drawn.items():
        glyphs[name_of(ch)] = (moved(path, d=-1, f=CEILING), adv)
        cmap[ord(ch)] = name_of(ch)
    for ch, (path, adv) in drawn.items():
        glyphs[name_of(ch) + ".ss01"] = (moved(path, a=-1, d=-1, e=adv, f=CEILING), adv)
    for ch, (path, adv) in drawn.items():
        glyphs[name_of(ch) + ".ss02"] = (path, adv)
    cmap.update({u: n for u, n in ALSO.items() if n == "space" or n in glyphs})

    base = [name_of(c) for c in drawn]
    fea = ["languagesystem DFLT dflt;", "languagesystem latn dflt;"]
    for tag, label in (("ss01", "Turned around"), ("ss02", "Right way up")):
        fea.append('feature %s { featureNames { name "%s"; }; sub [%s] by [%s]; } %s;' % (
            tag, label, " ".join(base), " ".join(n + "." + tag for n in base), tag))
    lines = []
    for (a, b), k in sorted(pairs.items()):
        lines.append("pos %s %s %d;" % (a, b, k))
        lines.append("pos %s.ss02 %s.ss02 %d;" % (a, b, k))
        lines.append("pos %s.ss01 %s.ss01 %d;" % (b, a, k))
    fea.append("feature kern { %s } kern;" % "\n".join(lines))
    files = write_font(FAMILY, glyphs, cmap, "\n".join(fea), out, version="0.103", space=236, ascent=790, descent=-300,
                       about="Display letters that hang from the line instead of standing on it. Inspired by the upside down text effect; every letter is an original drawing.",
                       sample="Hang on, the ceiling is down there")
    return files, len(glyphs) + 2, len(pairs)


if __name__ == "__main__":
    files, n, k = build()
    print(n, "glyphs,", k, "kerned pairs,", ", ".join("%s %.1f KB" % (os.path.basename(f), os.path.getsize(f) / 1024) for f in files))

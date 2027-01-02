"""fontio: spacing, kerning and writing the font files."""
import datetime
import os

from fontTools.agl import UV2AGL
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.t2CharStringPen import T2CharStringPen

from proof import flatten
from typekit import polygon, minus, rect

STEP = 20
YEAR = 2026
OWNER = "Mohamed Elmahdy"
SITE = "https://elmahdy.art"
OFL = "https://openfontlicense.org"
TERMS = ("This Font Software is licensed under the SIL Open Font License, Version 1.1. "
         "This license is available with a FAQ at: " + OFL)      # the wording the license asks for inside a font
with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "LICENSE.txt"), encoding="utf-8") as _f:
    LICENSE = _f.read().strip()


def name_of(ch): return UV2AGL.get(ord(ch), "uni%04X" % ord(ch))


# ------------------------------------------------------------------ measuring
def profile(path, y0=-300, y1=860):
    """The left and right edge of a shape at every STEP units of height."""
    left, right = {}, {}
    for poly in flatten(path, 10):
        for a, b in zip(poly, poly[1:] + poly[:1]):
            lo, hi = min(a[1], b[1]), max(a[1], b[1])
            y = int(-(-lo // STEP)) * STEP
            while y <= hi:
                x = a[0] if hi == lo else a[0] + (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1])
                for v in ((x,) if hi != lo else (a[0], b[0])):
                    left[y] = min(left.get(y, 9e9), v)
                    right[y] = max(right.get(y, -9e9), v)
                y += STEP
    return left, right


def _zone(prof, cap):
    ys = [y for y in prof[0] if 0 <= y <= cap]
    return (min(ys), max(ys)) if ys else None


def bearings(path, prof, x, cap, gap, deep=120, least=14, stem=40, share=.92):
    """Side spacing from the shape itself: open and round sides sit closer than stems.
    A side that lands straight on the baseline never comes nearer than `stem`."""
    x0, _, x1, _ = path.bounds
    top = cap if sum(1 for y in prof[0] if x + 20 < y <= cap) * STEP > (cap - x) * .7 else x
    ys = range(0, int(top) + 1, STEP)
    dl = [min(deep, prof[0].get(y, 9e9) - x0) for y in ys]
    dr = [min(deep, x1 - prof[1].get(y, -9e9)) for y in ys]
    out = []
    for d in (dl, dr):
        foot = sum(1 for v in d[:6] if v < 24) / 6
        out.append(max(least + (stem - least) * foot, gap / 2 - sum(d) / len(d) * share))
    return out


def kerning(items, x, cap, gap, reach=215, share=.72, least=26, floor=10):
    """items: name -> (profile, lsb shift already applied, advance). Returns {(a, b): value}."""
    ys_all = list(range(-240, 781, STEP))
    prep = {}
    for n, (prof, adv) in items.items():
        r = {y: adv - v for y, v in prof[1].items()}
        l = dict(prof[0])
        near = lambda d: {y: min((d[y + k] + abs(k) * .45 for k in range(-60, 61, STEP) if y + k in d), default=9e9) for y in ys_all}
        prep[n] = (r, l, near(r), near(l), _zone(prof, cap))
    out = {}
    for a, (ra, _, nra, _, za) in prep.items():
        for b, (_, lb, _, nlb, zb) in prep.items():
            if not za or not zb:
                continue
            lo, hi = max(za[0], zb[0]), min(za[1], zb[1])
            tight = min(nra[y] + min(lb.get(y, 9e9), nlb[y]) for y in ys_all)
            k = 0.0
            if hi - lo >= 40:
                ys = range(lo, hi + 1, STEP)
                mean = sum(min(reach, ra.get(y, 9e9) + lb.get(y, 9e9)) for y in ys) / len(ys)
                k = -(mean - gap) * share
                k = min(0.0, k + 14)          # leave ordinary pairs alone
            k = max(k, least - tight) if tight + k < least else k
            k = max(-150, min(60, k))
            if abs(k) >= floor:
                out[a, b] = int(round(k))
    return out


# ------------------------------------------------------------------ writing
def notdef(cap):
    return minus(rect(60, 0, 440, cap), rect(110, 50, 390, cap - 50))


def write_font(family, glyphs, cmap, features, out_dir, *, style="Regular", version="0.102", about="", ascent=780, descent=-300,
               cap=700, x=500, space=230, weight=400, italic=0, sample=None):
    """glyphs: ordered {name: (path, advance)}. Writes an OTF and a WOFF2 with the license
    inside and next to them, returns the font paths."""
    order = [".notdef", "space"] + list(glyphs)
    chars, metrics = {}, {}
    blank = T2CharStringPen(space, None)
    chars["space"], metrics["space"] = blank.getCharString(), (space, 0)
    allg = {".notdef": (notdef(cap), 500), **glyphs}
    for name, (path, adv) in allg.items():
        adv = int(round(adv))
        pen = T2CharStringPen(adv, None)
        path.draw(pen)
        chars[name] = pen.getCharString()
        bp = BoundsPen(None)
        path.draw(bp)
        metrics[name] = (adv, int(round(bp.bounds[0])) if bp.bounds else 0)

    ps = family.replace(" ", "") + "-" + style
    copyright_ = "Copyright %d %s (%s)" % (YEAR, OWNER, SITE)
    fb = FontBuilder(1000, isTTF=False)
    fb.setupGlyphOrder(order)
    fb.setupCharacterMap(cmap)
    fb.setupCFF(ps, {"FullName": family, "FamilyName": family, "Weight": style, "Notice": copyright_, "version": version}, chars, {})
    fb.setupHorizontalMetrics(metrics)
    fb.setupHorizontalHeader(ascent=ascent, descent=descent, lineGap=0)
    fb.setupNameTable({
        "copyright": copyright_, "familyName": family if style == "Regular" else family + " " + style, "styleName": "Regular",
        **({} if style == "Regular" else {"typographicFamily": family, "typographicSubfamily": style}),
        "uniqueFontIdentifier": "%s;%s;%s" % (version, OWNER, ps), "fullName": family if style == "Regular" else family + " " + style,
        "version": "Version " + version, "psName": ps, "manufacturer": OWNER, "designer": OWNER, "description": about, "vendorURL": SITE,
        "licenseDescription": TERMS, "licenseInfoURL": OFL,
        **({"sampleText": sample} if sample else {}),
    }, mac=False)
    fb.setupOS2(sTypoAscender=ascent, sTypoDescender=descent, sTypoLineGap=0, usWinAscent=ascent + 60, usWinDescent=-descent + 60,
                sCapHeight=cap, sxHeight=x, usWeightClass=weight, fsType=0, fsSelection=(1 << 6) | (1 << 7), achVendID="    ", version=4)
    # fsType 0: no limit on embedding, as the Open Font License needs
    fb.font["OS/2"].panose.bFamilyType = 4      # decorative
    fb.setupPost(underlinePosition=-120, underlineThickness=60)
    fb.font["head"].fontRevision = float(version)
    stamp = int((datetime.datetime(YEAR, 12, 23) - datetime.datetime(1904, 1, 1)).total_seconds())
    fb.font["head"].created = fb.font["head"].modified = stamp      # the same source gives the same file
    fb.font.recalcTimestamp = False
    if features:
        addOpenTypeFeaturesFromString(fb.font, features)
    fb.font["OS/2"].recalcUnicodeRanges(fb.font)
    fb.font["OS/2"].recalcAvgCharWidth(fb.font)
    if 0x0628 in cmap:
        fb.font["OS/2"].ulCodePageRange1 |= 1 | 1 << 6      # Latin 1 and Arabic, so Windows lists the font for Arabic
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "LICENSE.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write(LICENSE + "\n")
    otf = os.path.join(out_dir, ps + ".otf")
    fb.font.save(otf)
    woff = os.path.join(out_dir, ps + ".woff2")
    fb.font.flavor = "woff2"
    fb.font.save(woff)
    return otf, woff


def class_line(name, glyphs): return "@%s = [%s];\n" % (name, " ".join(glyphs))

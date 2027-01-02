"""Checks on the finished files. Exits with an error if anything is wrong.

  python check.py hang       python check.py cops      python check.py page
"""
import base64
import io
import os
import re
import string
import sys
from html import unescape

import pathops
import uharfbuzz as hb
from fontTools.pens.recordingPen import RecordingPen
from fontTools.ttLib import TTFont

import arabic
import no_cops
from typekit import both, grown, moved

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTS = os.path.join(ROOT, "fonts")
UP = os.path.join(FONTS, "Hang Tight", "HangTight-Regular")
CR = os.path.join(FONTS, "No cops", "Nocops-Regular")
PA = os.path.join(FONTS, "No cops", "Nocops-Paper")
bad, done = [], []
with open(os.path.join(ROOT, "LICENSE.txt"), encoding="utf-8") as _f:
    LICENSE = _f.read().strip()


def check(name, ok, detail=""):
    (done if ok else bad).append(name)
    print(("ok    " if ok else "FAIL  ") + name + ("" if ok or not detail else "  -> " + str(detail)[:300]))


def outlines(font, name):
    pen = RecordingPen()
    font.getGlyphSet()[name].draw(pen)
    return pen.value


def pathof(font, name):
    p = pathops.Path()
    gs = font.getGlyphSet()
    gs[name].draw(p.getPen(glyphSet=gs))
    return p


def common(base, label, family, style="Regular"):
    f = TTFont(base + ".otf")
    order = f.getGlyphOrder()
    need = {"CFF ", "GSUB", "OS/2", "cmap", "head", "hhea", "hmtx", "maxp", "name", "post"}
    check(label + ": all tables present", need <= set(f.keys()), need - set(f.keys()))
    cmap = f.getBestCmap()
    keys = [c for c in string.printable if c.isprintable()]
    check(label + ": every key on a US keyboard has a letter", all(ord(c) in cmap for c in keys), [c for c in keys if ord(c) not in cmap])
    empty, small, outside, wrong = [], [], [], []
    top, low = f["OS/2"].usWinAscent, -f["OS/2"].usWinDescent
    for n in order:
        if n == "space":
            continue
        p = pathof(f, n)
        cs = list(p.contours)
        if not cs:
            empty.append(n)
            continue
        if any(abs(c.area) < 15 for c in cs):
            small.append(n)
        x0, y0, x1, y1 = p.bounds
        if y1 > top or y0 < low:
            outside.append((n, y0, y1))
        if max(cs, key=lambda c: abs(c.area)).area <= 0:
            wrong.append(n)
    check(label + ": no empty letters", not empty, empty)
    check(label + ": no leftover slivers", not small, small)
    check(label + ": nothing is cut off at the top or bottom of a line", not outside, outside)
    check(label + ": outlines run the right way round", not wrong, wrong)
    riding = {g for g, c in f["GDEF"].table.GlyphClassDef.classDefs.items() if c == 3} if "GDEF" in f else set()      # vowel signs ride on a letter
    adv = [n for n in order if f["hmtx"][n][0] <= 0 and n not in riding]
    check(label + ": every letter has a width", not adv, adv)
    n = f["name"]
    check(label + ": names, copyright, version and maker are filled in",
          all(n.getDebugName(i) for i in (0, 1, 2, 3, 4, 5, 6, 8, 10)), [i for i in (0, 1, 2, 3, 4, 5, 6, 8, 10) if not n.getDebugName(i)])
    check(label + ": the font menu says %s, %s" % (family, style),
          (n.getDebugName(16) or n.getDebugName(1)) == family and (n.getDebugName(17) or n.getDebugName(2)) == style
          and f["CFF "].cff.topDictIndex[0].FamilyName == family, [n.getDebugName(i) for i in (1, 2, 4, 6, 16, 17)])
    check(label + ": designer, maker and copyright name Mohamed Elmahdy",
          n.getDebugName(9) == n.getDebugName(8) == "Mohamed Elmahdy" and "Mohamed Elmahdy" in n.getDebugName(0), [n.getDebugName(i) for i in (0, 8, 9)])
    old = [r.toUnicode() for r in n.names if any(w in r.toUnicode().lower() for w in ("elmahdy upside", "creepy", "bat c", "batc", "inverso"))]
    check(label + ": no trace of the earlier names", not old, old)
    w = TTFont(base + ".woff2")
    for kind, g in (("desktop", f), ("web", w)):
        m = g["name"]
        check(label + ": the %s file names the Open Font License and where to read it" % kind,
              "SIL Open Font License, Version 1.1" in (m.getDebugName(13) or "") and m.getDebugName(14) == "https://openfontlicense.org", [str(m.getDebugName(i))[:60] for i in (13, 14)])
        check(label + ": the %s file has the copyright line of the license" % kind, m.getDebugName(0) == LICENSE.split("\n")[0], m.getDebugName(0))
        check(label + ": the %s file has no trace of the personal use license" % kind,
              not any(w in r.toUnicode().lower() for r in m.names for w in ("personal use", "permission")))
        check(label + ": the %s file no longer says all rights reserved" % kind,
              not any("all rights reserved" in r.toUnicode().lower() for r in m.names)
              and "all rights reserved" not in (getattr(g["CFF "].cff.topDictIndex[0], "Notice", "") or "").lower())
        check(label + ": the %s file sets no limit on embedding" % kind, g["OS/2"].fsType == 0, g["OS/2"].fsType)
    beside = os.path.join(os.path.dirname(base), "LICENSE.txt")
    check(label + ": the license lies next to the files", os.path.exists(beside) and open(beside, encoding="utf-8").read().strip() == LICENSE)
    diff = [g for g in order if outlines(f, g) != outlines(w, g)]
    check(label + ": web file has the same letters as the desktop file", w.getGlyphOrder() == order and not diff, diff)
    return f


def shaper(path):
    font = hb.Font(hb.Face(hb.Blob.from_file_path(path)))
    names = TTFont(path).getGlyphOrder()

    def run(text, feats=None, where=False):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(font, buf, feats or {})
        if where:
            return [names[i.codepoint] for i in buf.glyph_infos], [(p.x_advance, p.x_offset, p.y_offset) for p in buf.glyph_positions]
        return [names[i.codepoint] for i in buf.glyph_infos], [p.x_advance for p in buf.glyph_positions]
    return run


def hang():
    f = common(UP, "Hang Tight", "Hang Tight")
    base = [n for n in f.getGlyphOrder() if "." not in n and n != "space"]

    def same(n, tag, turn):
        """Every point lands on a point (one unit of rounding allowed) and every contour keeps its area."""
        adv, up = f["hmtx"][n][0], pathof(f, n + ".ss02")
        want = moved(up, a=-1 if turn else 1, d=-1, e=adv if turn else 0, f=500)
        got = pathof(f, n if tag is None else n + tag)
        pts = lambda p: [q for _, ps in p.segments for q in ps]
        a, b = pts(want), pts(got)
        lands = lambda p, qs: any(abs(p[0] - q[0]) <= 1.5 and abs(p[1] - q[1]) <= 1.5 for q in qs)
        x, y = (sorted(k.area for k in p.contours) for p in (want, got))
        return len(a) == len(b) and all(lands(p, b) for p in a) and all(lands(p, a) for p in b) and \
            len(x) == len(y) and all(abs(s - t) < .005 * abs(s) + 30 for s, t in zip(x, y))
    check("Hang Tight: each letter is its upright self, flipped", all(same(n, None, False) for n in base), [n for n in base if not same(n, None, False)])
    check("Hang Tight: the turned set is spun half a turn", all(same(n, ".ss01", True) for n in base), [n for n in base if not same(n, ".ss01", True)])
    check("Hang Tight: all three positions share one width", all(f["hmtx"][n][0] == f["hmtx"][n + ".ss01"][0] == f["hmtx"][n + ".ss02"][0] for n in base))
    run = shaper(UP + ".otf")
    text = "Hang on, AVATAR Typography: Why not? 2026"
    a, wa = run(text)
    b, wb = run(text, {"ss02": True})
    c, wc = run(text[::-1], {"ss01": True})
    check("Hang Tight: hanging and upright lines are the same length", sum(wa) == sum(wb), (sum(wa), sum(wb)))
    check("Hang Tight: turned line typed backwards is the same length", sum(wa) == sum(wc), (sum(wa), sum(wc)))
    check("Hang Tight: kerning is on (AV closer than its widths)", sum(run("AV")[1]) < f["hmtx"]["A"][0] + f["hmtx"]["V"][0])
    check("Hang Tight: the switches reach every letter", all(g.endswith(".ss02") for g in b if g != "space") and all(g.endswith(".ss01") for g in c if g != "space"))


def cops():
    f = common(CR, "No cops", "No cops")
    p = common(PA, "No cops Paper", "No cops", "Paper")
    check("No cops: letters and paper have equal widths", {n: f["hmtx"][n][0] for n in f.getGlyphOrder()} == {n: p["hmtx"][n][0] for n in p.getGlyphOrder()})
    run = shaper(CR + ".otf")
    first = {}
    gs = f.getGlyphOrder()
    for ch in no_cops.LOWER + no_cops.CAPS + no_cops.FIGURES + no_cops.BIG_SIGNS:
        n = f.getBestCmap()[ord(ch)]
        own = outlines(f, n)
        first[n] = next(k for k in range(6) if outlines(f, "%s.s%d" % (n, k + 1)) == own)
    style = lambda g: int(g[-1]) - 1 if g[-3:-1] == ".s" else first.get(g)
    text = ("We have your typewriter. Bring $1,000,000 & come alone! The quick brown fox jumps over the lazy dog? "
            "BUBBLE COFFEE bookkeeper Mississippi balloon committee 1122334455 #1 @ 100% " * 2)
    names, _ = run(text)
    seq = [(g, style(g)) for g in names if style(g) is not None]
    twins = [(a, b) for (a, s), (b, t) in zip(seq, seq[1:]) if s == t]
    darks = [(a, b) for (a, s), (b, t) in zip(seq, seq[1:]) if s in no_cops.DARK and t in no_cops.DARK]
    check("No cops: neighbours never use the same clipping (%d letters)" % len(seq), not twins, twins[:6])
    check("No cops: two dark scraps never touch", not darks, darks[:6])
    count = [sum(1 for _, s in seq if s == k) / len(seq) for k in range(6)]
    check("No cops: all six clippings are used, none above a third", min(count) > .08 and max(count) < .33, ["%.0f%%" % (c * 100) for c in count])
    least = min(len({style(g) for g in run(c * 12)[0]}) for c in no_cops.LOWER)
    check("No cops: a letter typed twelve times shows at least four clippings", least >= 4, least)
    a, wa = run(text)
    b, wb = shaper(PA + ".otf")(text)
    check("No cops: the paper follows the letters exactly", a == b and wa == wb)
    for k in range(6):
        got, _ = run("Ransom note 2026!", {"ss%02d" % (k + 1): True})
        check("No cops: set %d gives only %s" % (k + 1, no_cops.LABELS[k].lower()), all(style(g) == k for g in got if g != "space"), got)
    plain, _ = run("we have your typewriter bring a million dollars and come alone the quick brown fox jumps over the lazy dog", {"calt": False})
    words, seq = " ".join("" if g == "space" else str(style(g)) for g in plain).split("  "), [style(g) for g in plain if style(g) is not None]
    share = [seq.count(k) / len(seq) for k in range(6)]
    check("No cops: with the shuffle off, all six clippings still appear evenly", min(share) > .09 and max(share) < .28, ["%.0f%%" % (x * 100) for x in share])
    pairs = [(a, b) for w in words for a, b in zip(w.split(), w.split()[1:])]
    twins = sum(a == b for a, b in pairs) / len(pairs)
    check("No cops: with the shuffle off, few neighbours match (%.0f%%)" % (twins * 100), twins < .10)
    cops_arabic(f, p, run, shaper(PA + ".otf"))


AR_TEXT = ("\u0622\u0644\u062a\u0643 \u0627\u0644\u0643\u0627\u062a\u0628\u0629 \u0639\u0646\u062f\u0646\u0627\u060c \u0623\u062d\u0636\u0631 \u0627\u0644\u0635\u0645\u063a \u0648\u0627\u0644\u0645\u0642\u0635 \u0648\u062a\u0639\u0627\u0644 \u0648\u062d\u062f\u0643\u061b "
           "\u0644\u0627 \u062a\u0628\u0644\u063a \u0627\u0644\u0634\u0631\u0637\u0629! \u0647\u0644 \u0641\u0647\u0645\u062a\u061f \u0636\u0648\u0621 \u0627\u0644\u0634\u0645\u0633 \u064a\u063a\u0637\u064a \u062d\u0642\u0648\u0644 \u0627\u0644\u0642\u0645\u062d \u0643\u0644\u0647\u0627 "
           "\u0647\u0630\u0647 \u062e\u0637\u0648\u0637 \u062d\u0631\u0629 \u0645\u062c\u0627\u0646\u064a\u0629 \u0644\u0643\u0644 \u0627\u0644\u0646\u0627\u0633 \u0641\u064a \u0627\u0644\u0642\u0627\u0647\u0631\u0629 \u0648\u0627\u0634\u0646\u0637\u0646 \u0645\u062b\u0644\u0627 "
           "\u0638\u0644 \u0627\u0644\u0630\u0626\u0628 \u0627\u0644\u0623\u0632\u0631\u0642 \u0625\u0644\u0649 \u062c\u0648\u0627\u0631 \u0627\u0644\u0628\u0626\u0631 \u0627\u0644\u063a\u0631\u0628\u064a \u062b\u0644\u0627\u062b \u0633\u0627\u0639\u0627\u062a \u0645\u0624\u0644\u0645\u0629 " * 2)


def cops_arabic(f, p, run, paper):
    """The Arabic letters: each takes the shape of its place in the word, lam and alef come as
    one piece, and the shuffle keeps its rules across all of it."""
    cmap, order = f.getBestCmap(), f.getGlyphOrder()
    need = arabic.LETTERS + arabic.TATWEEL + arabic.FIGURES + arabic.MARKS + arabic.COMMA + arabic.SEMICOLON + arabic.QUESTION
    check("No cops: every Arabic letter, figure and sign has a drawing", all(ord(c) in cmap for c in need), [c for c in need if ord(c) not in cmap])
    check("No cops: the Arabic files carry the tables for joining and for marks", {"GDEF", "GPOS"} <= set(f.keys()) and {"GDEF", "GPOS"} <= set(p.keys()))
    first = {}
    for n in order:
        if n + ".s1" in order:
            own = outlines(f, n)
            first[n] = next(k for k in range(6) if outlines(f, "%s.s%d" % (n, k + 1)) == own)
    style = lambda g: int(g[-1]) - 1 if g[-3:-1] == ".s" else first.get(g)
    place = lambda g: ([x for x in g.split(".") if x in ("init", "medi", "fina")] or ["isol"])[0]
    logical = lambda text, feats=None: run(text, feats)[0][::-1]              # the shaper answers from left to right
    beh = "\u0628"
    wrong = []
    for c in arabic.DUAL:
        got = [place(g) for g in logical(c * 3)]
        if got != ["init", "medi", "fina"] or place(logical(c)[0]) != "isol":
            wrong.append((c, got))
    for c in arabic.RIGHT:
        got = [place(g) for g in logical(beh + c + beh)]
        if got != ["init", "fina", "isol"]:
            wrong.append((c, got))
    check("No cops: every Arabic letter takes the shape of its place in the word", not wrong, wrong)
    lig = []
    for a in arabic.ALEFS:
        one, last = logical(arabic.LAM + a), logical(beh + arabic.LAM + a)
        if len(one) != 1 or len(last) != 2 or place(last[1]) != "fina" or not one[0].startswith("uni0644%04X" % ord(a)):
            lig.append((a, one, last))
    check("No cops: lam and alef come as one piece, alone and after a letter", not lig, lig)
    names, _ = run(AR_TEXT)
    seq = [(g, style(g)) for g in names[::-1] if style(g) is not None]
    twins = [(a, b) for (a, s), (b, t) in zip(seq, seq[1:]) if s == t]
    darks = [(a, b) for (a, s), (b, t) in zip(seq, seq[1:]) if s in no_cops.DARK and t in no_cops.DARK]
    check("No cops: Arabic neighbours never use the same clipping (%d letters)" % len(seq), not twins, twins[:6])
    check("No cops: two dark Arabic scraps never touch", not darks, darks[:6])
    count = [sum(1 for _, s in seq if s == k) / len(seq) for k in range(6)]
    check("No cops: all six clippings are used in Arabic, none above a third", min(count) > .08 and max(count) < .33, ["%.0f%%" % (c * 100) for c in count])
    least = min(len({style(g) for g in run(c * 12)[0]}) for c in arabic.DUAL)
    check("No cops: an Arabic letter typed twelve times shows at least four clippings", least >= 4, least)
    a, wa = run(AR_TEXT, where=True)
    b, wb = paper(AR_TEXT, where=True)
    check("No cops: the paper follows the Arabic letters exactly", a == b and wa == wb)
    for k in range(6):
        got, _ = run(AR_TEXT[:60], {"ss%02d" % (k + 1): True})
        check("No cops: set %d gives only %s in Arabic" % (k + 1, no_cops.LABELS[k].lower()), all(style(g) == k for g in got if style(g) is not None or ".s" in g), [g for g in got if style(g) != k][:8])
    plain, _ = run(AR_TEXT, {"calt": False})
    seq = [style(g) for g in plain if style(g) is not None]
    share = [seq.count(k) / len(seq) for k in range(6)]
    check("No cops: with the shuffle off, all six clippings still appear in Arabic", min(share) > .07 and max(share) < .32, ["%.0f%%" % (x * 100) for x in share])
    pairs = [(x, y) for w in AR_TEXT.split() for w in [[style(g) for g in run(w, {"calt": False})[0]]] for x, y in zip(w, w[1:]) if x is not None and y is not None]
    twins = sum(x == y for x, y in pairs) / len(pairs)
    check("No cops: with the shuffle off, few Arabic neighbours match (%.0f%%)" % (twins * 100), twins < .14)
    # vowel signs: they ride clear of the letter's paper, and the shuffle does not notice them
    marked = ("\u0634\u064f\u0643\u0652\u0631\u064b\u0627 \u062c\u064e\u0632\u0650\u064a\u0644\u064b\u0627 \u0645\u064f\u062d\u064e\u0645\u0651\u064e\u062f \u0644\u0650\u0623\u064e\u0646\u0651\u064e "
              "\u0628\u0650\u0633\u0652\u0645\u064d \u0643\u0650\u062a\u064e\u0627\u0628\u064c \u0622\u0645\u064e\u0646\u064e \u0647\u0670\u0630\u064e\u0627")
    riding, under = {cmap[ord(c)] for c in arabic.MARKS}, {cmap[ord(c)] for c in arabic.BELOW}

    def loose(feats=None):
        """The vowel signs of the line that touch their letter's paper or drift off it."""
        names, pos = run(marked, feats, where=True)
        out, x, places = [], 0, []
        for g, (adv, dx, dy) in zip(names, pos):                  # where each glyph lands, from the left
            places.append((g, x + dx, dy))
            x += adv
        base = None
        for g, gx, gy in places[::-1]:                            # in reading order a sign follows its letter
            if g not in riding:
                base = (g, gx) if g != "space" else base
                continue
            sheet = pathof(p, base[0])
            mx0, my0, mx1, my1 = pathof(f, g).bounds
            mid = gx + (mx0 + mx1) / 2 - base[1]
            low, high = no_cops.span_at(sheet, mid)
            clear = my1 + gy <= low if g in under else my0 + gy >= high
            if not clear or not sheet.bounds[0] <= mid <= sheet.bounds[2]:
                out.append((base[0], g))
        return names, out
    names, bad = loose()
    check("No cops: every vowel sign rides clear of its letter (%d signs)" % sum(g in riding for g in names), not bad, bad[:6])
    check("No cops: without the font's placing the signs would collide, so the check above can fail", len(loose({"mark": False, "mkmk": False})[1]) > 3)
    apart = []
    for a in arabic.ALEFS:                                            # lam and alef in one piece: a sign on each lands over its own half
        got, pos = run(arabic.LAM + "\u064e" + a + "\u0652", where=True)
        at, x = {}, 0
        for g, (adv, dx, dy) in zip(got, pos):
            at[g] = x + dx
            x += adv
        fatha, sukun = at.get(cmap[0x64E]), at.get(cmap[0x652])
        if len(got) != 3 or fatha is None or sukun is None or fatha - sukun < 80:
            apart.append((a, got, fatha, sukun))
    check("No cops: on lam and alef in one piece, each letter keeps its own vowel sign", not apart, apart)
    bare = [g.split(".s")[0] for g in run(marked.translate({ord(c): None for c in arabic.MARKS}))[0]]
    under_marks = [g.split(".s")[0] for g in names if g not in riding]
    check("No cops: vowel signs do not change the shapes under them", bare == under_marks, (bare[:8], under_marks[:8]))
    seq = [[style(g) for g in w if g not in riding and style(g) is not None] for w in [run(w)[0][::-1] for w in marked.split()]]
    check("No cops: the shuffle runs on through vowel signs", not [1 for w in seq for a, b in zip(w, w[1:]) if a == b], seq)
    # what the eye goes by: open eyes, free dots, and a stencil that holds together
    holes = lambda path: [c for c in path.contours if c.clockwise]
    shut, stuck, loose_parts = [], [], []
    for k, pen in enumerate(no_cops.AR_PENS):
        for c in arabic.LETTERS:
            for form in arabic.forms(c):
                d = arabic.draw(c, form, pen)
                eyes = {"\u0645": 1, "\u0647": 2 if form in ("init", "medi") else 1, "\u0639": form in ("medi", "fina"), "\u063a": form in ("medi", "fina")}.get(c, 0)
                big = [h for h in holes(d.body) if h.area > 1800 and min(h.bounds[2] - h.bounds[0], h.bounds[3] - h.bounds[1]) > 24]
                if len(big) < eyes:
                    shut.append((no_cops.STYLES[k], c, form, [round(h.area) for h in holes(d.body)]))
                if c in "\u062c\u062e\u0630\u0632\u0634\u0636\u0638\u063a\u0641\u0642\u0628\u062a\u062b\u0646\u064a\u0629" and len(list(both(grown(d.marks, 9), d.body).contours)):
                    stuck.append((no_cops.STYLES[k], c, form))
                if no_cops.STYLES[k] == "stencil" and holes(no_cops.bridged(d.body, pen, c)):
                    loose_parts.append((c, form))
    check("No cops: the eyes of meem, heh, ain and ghain stay open in all six styles", not shut, (len(shut), shut[:6]))
    check("No cops: every dot stands free of its letter", not stuck, (len(stuck), stuck[:12]))
    check("No cops: no middle falls out of an Arabic stencil letter", not loose_parts, (len(loose_parts), loose_parts[:8]))


def page():
    """The page: its fonts are the finished ones, and both licenses travel with it."""
    with open(os.path.join(ROOT, "page", "font-library.html"), encoding="utf-8") as fh:
        html = fh.read()
    with open(os.path.join(ROOT, "page", "OFL.txt"), encoding="utf-8") as fh:
        ofl = fh.read()
    for base in (UP, CR, PA):
        for ext in (".otf", ".woff2"):
            with open(base + ext, "rb") as fh:
                check("Page: holds the finished " + os.path.basename(base) + ext, base64.b64encode(fh.read()).decode("ascii") in html)
    text = lambda s: " ".join(re.sub(r"<[^>]+>|^-{5,}$", " ", re.sub(r"</?a\b[^>]*>", "", s), flags=re.M).split())      # the dashed lines are drawn as rules
    check("Page: no trace of the name Inverso", "inverso" not in re.sub(r"base64,[A-Za-z0-9+/=]+", "", html).lower())
    check("Page: no trace of the personal use license", "personal use" not in html and "ask for permission" not in html)
    box = re.search(r'<div class="terms">(.*?)</div>', html, re.S)
    check("Page: shows the license word for word", bool(box) and text(unescape(box.group(1))) == text(LICENSE), box and text(box.group(1))[:200])
    ui = re.search(r'"Schibsted Grotesk";[^}]*?base64,([^"]+)"', html)
    n = TTFont(io.BytesIO(base64.b64decode(ui.group(1))))["name"]
    check("Page: the text font inside still names its makers and its license",
          "Schibsted-Grotesk Project Authors" in (n.getDebugName(0) or "") and n.getDebugName(14) == "https://scripts.sil.org/OFL", [n.getDebugName(i) for i in (0, 14)])
    check("Page: the Open Font License lies next to it, for the right font", n.getDebugName(0) in ofl and "SIL OPEN FONT LICENSE Version 1.1" in ofl)


if __name__ == "__main__":
    {"hang": hang, "cops": cops, "page": page}[sys.argv[1]]()
    print("%d passed, %d failed" % (len(done), len(bad)))
    sys.exit(1 if bad else 0)

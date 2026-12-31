"""proof: draw shapes or a finished font to a PNG so the letters can be looked at.

  python proof.py font.otf out.png --size 90 "First line" "Second line"
"""
import argparse

from PIL import Image, ImageDraw

INK, PAPER, FAINT = (23, 24, 28), (250, 248, 243), (214, 208, 196)


def flatten(path, n=14):
    """Closed polygons from a pathops path."""
    out, cur = [], []
    last = None
    for verb, pts in path.segments:
        if verb == "moveTo":
            cur = [pts[0]]
            last = pts[0]
        elif verb == "lineTo":
            cur.append(pts[0])
            last = pts[0]
        elif verb == "curveTo":
            a, b, c, d = last, pts[0], pts[1], pts[2]
            for i in range(1, n + 1):
                t = i / n
                m = 1 - t
                cur.append((m**3 * a[0] + 3 * m * m * t * b[0] + 3 * m * t * t * c[0] + t**3 * d[0],
                            m**3 * a[1] + 3 * m * m * t * b[1] + 3 * m * t * t * c[1] + t**3 * d[1]))
            last = d
        elif verb == "qCurveTo":
            qs = list(pts)
            while qs:
                c = qs.pop(0)
                if len(qs) > 1:
                    d = ((c[0] + qs[0][0]) / 2, (c[1] + qs[0][1]) / 2)
                else:
                    d = qs.pop(0)
                a = last
                for i in range(1, n // 2 + 1):
                    t = i / (n // 2)
                    m = 1 - t
                    cur.append((m * m * a[0] + 2 * m * t * c[0] + t * t * d[0], m * m * a[1] + 2 * m * t * c[1] + t * t * d[1]))
                last = d
        elif verb in ("closePath", "endPath"):
            if len(cur) > 2:
                out.append(cur)
            cur = []
    return out


def area(poly):
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(poly, poly[1:] + poly[:1])) / 2


def paint(d, polys, sx, sy, ox, oy, ink=INK, paper=PAPER):
    """Nested contours, biggest first: outer shapes in ink, holes in paper."""
    for q in sorted(polys, key=lambda q: -abs(area(q))):
        d.polygon([(ox + x * sx, oy - y * sy) for x, y in q], fill=ink if area(q) > 0 else paper)


def sheet(rows, out, em=120, pad=26, ss=3, lines=(0,), width=None, lead=1.18, top=.86, ink=INK, paper=PAPER):
    """rows: lists of (path, advance) in a 1000 unit em. Painted at `em` pixels per em."""
    k = em / 1000 * ss
    W = width or int(max(sum(a for _, a in r) for r in rows) * em / 1000 + pad * 2)
    H = int(pad * 2 + em * lead * len(rows))
    im = Image.new("RGB", (W * ss, H * ss), paper)
    d = ImageDraw.Draw(im)
    y = (pad + em * top) * ss
    for r in rows:
        for ly in lines:
            d.line([(0, y - ly * k), (W * ss, y - ly * k)], fill=FAINT, width=ss)
        x = pad * ss
        for path, adv in r:
            paint(d, flatten(path), k, k, x, y, ink, paper)
            x += adv * k
        y += em * lead * ss
    im = im.resize((W, H), Image.LANCZOS)
    im.save(out)
    return im.size


def shape_text(font_path, text, features=None):
    """Glyph paths and advances for a line, laid out by HarfBuzz the way apps do it."""
    import pathops
    import uharfbuzz as hb
    from fontTools.ttLib import TTFont
    f = TTFont(font_path)
    gs, order = f.getGlyphSet(), f.getGlyphOrder()
    font = hb.Font(hb.Face(hb.Blob.from_file_path(font_path)))
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf, features or {})
    row = []
    for i, p in zip(buf.glyph_infos, buf.glyph_positions):
        path = pathops.Path()
        gs[order[i.codepoint]].draw(path.getPen(glyphSet=gs))
        row.append((path, p.x_advance))
    return row, [order[i.codepoint] for i in buf.glyph_infos]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("font")
    ap.add_argument("out")
    ap.add_argument("text", nargs="+")
    ap.add_argument("--size", type=int, default=90)
    ap.add_argument("--feat", default="")
    ap.add_argument("--lead", type=float, default=1.18)
    a = ap.parse_args()
    feats = {f.lstrip("-"): not f.startswith("-") for f in a.feat.split(",") if f}
    print(sheet([shape_text(a.font, t, feats)[0] for t in a.text], a.out, a.size, lead=a.lead))

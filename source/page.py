"""page: put the finished fonts into the try and copy page, as one file that opens anywhere.

The interface text is Schibsted Grotesk (SIL Open Font License, page/OFL.txt), cut down to the
characters the page uses.
"""
import base64
import html as markup
import io
import json
import os
import re
import sys

from fontTools import subset
from fontTools.ttLib import TTFont

import no_cops
from fontio import LICENSE

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTS = os.path.join(ROOT, "fonts")
PAGE = os.path.join(ROOT, "page")
UI = os.path.join(PAGE, "SchibstedGrotesk-latin.woff2")


def b64(path):
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode("ascii")


def small_ui(text):
    f = TTFont(UI)
    o = subset.Options()
    o.layout_features = ["kern", "liga", "ccmp", "locl", "mark"]
    o.name_IDs = ["*"]          # keep the copyright and license fields
    s = subset.Subsetter(o)
    s.populate(text="".join(sorted(set(text) | set(map(chr, range(32, 127))) | set("©’“”"))))
    s.subset(f)
    f.flavor = "woff2"
    buf = io.BytesIO()
    f.save(buf)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def terms():
    """LICENSE.txt as HTML: a dashed line is a rule, a first line in capitals is a heading, the rest runs on."""
    link = lambda t: re.sub(r"https?://[\w./]*\w", lambda m: '<a href="%s">%s</a>' % (m[0], m[0]), markup.escape(t, quote=False))
    out = []
    for block in LICENSE.split("\n\n"):
        lines = [t.strip() for t in block.strip().split("\n") if not re.fullmatch(r"-{5,}", t.strip())]
        if re.fullmatch(r"[A-Z &]+|SIL OPEN FONT LICENSE .*", lines[0]):
            out.append("<h4>%s</h4>" % link(lines.pop(0)))
        if lines:
            out.append("<p>%s</p>" % link(" ".join(lines)))
    return "\n".join(out)


def build():
    with open(os.path.join(PAGE, "template.html"), encoding="utf-8") as f:
        html = f.read()
    seen = re.sub(r"<script>.*?</script>|<style>.*?</style>|<[^>]+>", " ", html, flags=re.S)
    parts = {
        "UP_WOFF2": b64(os.path.join(FONTS, "Hang Tight", "HangTight-Regular.woff2")),
        "UP_OTF": b64(os.path.join(FONTS, "Hang Tight", "HangTight-Regular.otf")),
        "CR_WOFF2": b64(os.path.join(FONTS, "No cops", "Nocops-Regular.woff2")),
        "CR_OTF": b64(os.path.join(FONTS, "No cops", "Nocops-Regular.otf")),
        "PA_WOFF2": b64(os.path.join(FONTS, "No cops", "Nocops-Paper.woff2")),
        "PA_OTF": b64(os.path.join(FONTS, "No cops", "Nocops-Paper.otf")),
        "UI_WOFF2": small_ui(seen),
        "CUTS": json.dumps(no_cops.LABELS),
        "TERMS": terms(),
    }
    for k, v in parts.items():
        html = html.replace("{{%s}}" % k, v)
    left = re.findall(r"\{\{[A-Z_0-9]+\}\}", html)
    if left:
        sys.exit("unfilled: %s" % left)
    out = os.path.join(PAGE, "font-library.html")
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write(html)
    return out


if __name__ == "__main__":
    p = build()
    print("%s  %.0f KB" % (p, os.path.getsize(p) / 1024))

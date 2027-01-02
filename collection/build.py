"""Builds the font page from collection.json and the real font files.

Run:  python build.py      (needs fontTools and brotli)
Writes index.html, fonts/ (web files), downloads/ (one ZIP per released family)
and font-collection.html (a self contained page, also bundled in try-the-fonts.zip).
The source fonts are only read, never changed.
"""
import base64, glob, html, io, json, os, re, shutil, unicodedata, zipfile
from fontTools.ttLib import TTFont

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)
E = html.escape
data = json.load(open("collection.json", encoding="utf-8"))
WEIGHT = {100: "Thin", 300: "Light", 350: "Book", 400: "Regular", 500: "Medium", 600: "SemiBold", 700: "Bold", 800: "ExtraBold", 900: "Black"}
kept = {n: open("downloads/" + n, "rb").read() for n in os.listdir("downloads")} if os.path.isdir("downloads") else {}
for d in ("fonts", "downloads"):
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)

def unchanged(blob, items):
    """Does a ZIP from an earlier run hold exactly these files? Then it stays as it is: the same files zipped
    on another machine come out as different bytes, and a family that has not changed should not."""
    try:
        z = zipfile.ZipFile(io.BytesIO(blob))
        return z.namelist() == [n for n, _ in items] and all(z.read(n) == b for n, b in items)
    except zipfile.BadZipFile:
        return False

faces = []

def web(path, css):
    """One source font to one woff2 with the same letters. Returns what the page needs to know about it."""
    t = TTFont(path, recalcTimestamp=False)      # the same source gives the same file
    out = "fonts/" + os.path.splitext(os.path.basename(path))[0] + ".woff2"
    italic = bool(t["OS/2"].fsSelection & 1)
    weight = t["OS/2"].usWeightClass
    cps = sorted(t.getBestCmap())
    version = re.search(r"[\d.]+", t["name"].getDebugName(5)).group()
    t.flavor = "woff2"
    t.save(out)
    faces.append(f'@font-face{{font-family:"{css}";font-weight:{weight};font-style:{"italic" if italic else "normal"};font-display:swap;src:url("{out}") format("woff2")}}')
    return dict(weight=weight, italic=italic, cps=cps, version=version, path=path)

def width(path, text):
    t = TTFont(path); m = t.getBestCmap(); h = t["hmtx"]
    return sum(h[m[ord(c)]][0] for c in text)

def ranges(cps):
    out = []
    for c in cps:
        if unicodedata.category(chr(c))[0] in "ZC":
            continue
        if out and out[-1][1] == c - 1: out[-1][1] = c
        else: out.append([c, c])
    return out

def tick(id_, label, feature):
    return f'<label class="tick" for="{id_}"><input type="checkbox" id="{id_}" data-feature="{feature}"> {E(label)}</label>'

bands, sections, total = [], [], 0
for f in data["fonts"]:
    files = sorted(glob.glob(os.path.join(f["source"], f["match"])))
    assert files, f"no files for {f['name']}"
    styles = sorted((web(p, f["css"]) for p in files), key=lambda s: (s["weight"], s["italic"]))
    packed = list(files)
    if f.get("under"):
        under = glob.glob(os.path.join(f["source"], f["under"]["match"]))
        web(under[0], f["under"]["css"]); packed += under
    count = len(packed); total += count
    f["count"] = count
    weights = sorted({s["weight"] for s in styles})
    has_italic = any(s["italic"] for s in styles)
    versions = {s["version"] for s in styles}
    assert len(versions) == 1, f"mixed versions in {f['name']}"
    n = len(set().union(*(s["cps"] for s in styles)))
    arabic = 0x628 in styles[0]["cps"]
    fid, name = f["id"], E(f["name"])
    cats = " and ".join(f["categories"])
    under_cls = " under" if f.get("under") else ""
    look = f'--ground:{f["ground"]};--ink:{f["ink"]};--face:"{f["css"]}";--w:{f["weight"]}'
    many = f"{count} styles" if count > 1 else "1 style"
    beside = f'<span class="beside f" lang="ar" dir="rtl" data-t="{E(f["beside"])}">{f["beside"]}</span>' if f.get("beside") else ""

    bands.append(f'''<li data-cats="{E("|".join(f["categories"]))}"><a class="band{under_cls}" href="#{fid}" style='{look}' data-id="{fid}" data-arabic="{int(arabic)}" data-weights="{",".join(map(str, weights))}">
<span class="tag"><b>{name}</b><span>{E(cats)}</span></span>
<span class="word f" data-own="{name}" data-t="{name}">{name}</span>{beside}
<span class="many">{many}</span></a></li>''')

    if f["released"]:
        zname = f"downloads/{fid}-{styles[0]['version']}.zip"
        items = [(os.path.basename(p), open(p, "rb").read()) for p in packed] + [("OFL.txt", open(f["license_file"], "rb").read().replace(b"\r\n", b"\n"))]
        if unchanged(kept.get(os.path.basename(zname), b""), items):
            open(zname, "wb").write(kept[os.path.basename(zname)])
        else:
            with zipfile.ZipFile(zname, "w", zipfile.ZIP_DEFLATED) as z:
                for name_in, body in items:
                    item = zipfile.ZipInfo(name_in, (2026, 1, 1, 0, 0, 0))      # a fixed date, so an unchanged family gives the same ZIP
                    item.compress_type = zipfile.ZIP_DEFLATED
                    z.writestr(item, body)
        kb = os.path.getsize(zname) / 1024
        get = f'<a class="get" href="{zname}" download>Download the family <span>ZIP, {kb:.0f} KB</span></a>' if count > 1 else f'<a class="get" href="{zname}" download>Download the font <span>ZIP, {kb:.0f} KB</span></a>'
    else:
        get = '<p class="soon">In progress, not out yet.</p>'
    lic = f'<dt>License</dt><dd>{E(f["license"])}. {E(f["license_note"])}</dd>'
    credit = f'<dt>Credit</dt><dd>{E(f["credit"])}</dd>' if f.get("credit") else ""

    ctl = []
    if len(weights) > 1:
        ctl.append(f'<label class="slide" for="{fid}-w">Weight <input type="range" id="{fid}-w" data-weight min="0" max="{len(weights)-1}" step="1" value="{weights.index(f["weight"])}"><output for="{fid}-w">{WEIGHT[f["weight"]]}</output></label>')
    ctl.append(f'<label class="slide" for="{fid}-s">Size <input type="range" id="{fid}-s" data-size min="18" max="{f["max"]}" value="96"></label>')
    if has_italic:
        ctl.append(f'<label class="tick" for="{fid}-i"><input type="checkbox" id="{fid}-i" data-italic> Italic</label>')
    ctl += [tick(f"{fid}-{t[1]}", *t) for t in f.get("toggles", [])]
    if f.get("under"):
        ctl.append(f'<label class="tick" for="{fid}-p"><input type="checkbox" id="{fid}-p" data-paper checked> White paper behind the letters</label>')
    pick = ""
    if f.get("choices"):
        c = f["choices"]
        pick = f'<fieldset class="picks"><legend>{E(c["label"])}</legend>' + "".join(
            f'<label class="pick"><input type="radio" name="{fid}-c" id="{fid}-c{i}" value="{v}"{"" if i else " checked"}><span>{E(l)}</span></label>' for i, (l, v) in enumerate(c["options"])) + "</fieldset>"

    slist = ""
    if len(styles) > 1:
        slist = f'<ul class="styles{" two" if has_italic else ""}">' + "".join(
            '<li><button type="button" class="f" data-w="{w}" data-i="{i}" style="font-weight:{w};font-style:{s}">{l}{a}</button></li>'.format(
                w=s["weight"], i=int(s["italic"]), s="italic" if s["italic"] else "normal",
                l=(WEIGHT[s["weight"]] + (" Italic" if s["italic"] else "")).replace("Regular Italic", "Italic"),
                a=f'<span lang="ar" dir="rtl">{f["beside"]}</span>' if f.get("beside") else "") for s in styles) + "</ul>"
    part = ""
    if f.get("part"):
        part = open("parts/" + f["part"], encoding="utf-8").read()
        if "{{SAVED}}" in part:
            wide = "../fonts/Elmahdy Sans/ElmahdySans-Bold.ttf"; slim = glob.glob(os.path.join(f["source"], "ElmahdySansCond-Bold.ttf"))[0]
            words = "Same words, same size"
            part = part.replace("{{SAVED}}", str(round(100 - 100 * width(slim, words) / width(wide, words))))
    alpha = '<div class="alpha">' + "".join(
        f'<p class="f{under_cls}" data-t="{E(a)}"{" lang=ar dir=rtl" if ord(a[0]) > 0x600 else ""}>{E(a)}</p>' for a in f["alphabet"]) + "</div>"

    sections.append(f'''<section class="font{under_cls}{" hangs" if fid == "hang-tight" else ""}" id="{fid}" data-cats="{E("|".join(f["categories"]))}" data-weights="{",".join(map(str, weights))}" style='{look}'>
<div class="try f" contenteditable="plaintext-only" role="textbox" aria-multiline="true" aria-label="Try {name} with your own words" spellcheck="false" data-max="{f["max"]}" data-t="{E(f["sample"])}">{E(f["sample"])}</div>
<div class="tools">{"".join(ctl)}</div>{pick}
<div class="about"><div><h2>{name}</h2><p>{E(f["about"])}</p>{get}</div>
<dl><dt>Category</dt><dd>{E(cats)}</dd><dt>Styles</dt><dd>{count}</dd><dt>Scripts</dt><dd>{E(f["scripts"])}</dd><dt>Characters</dt><dd>{n}</dd><dt>Version</dt><dd>{styles[0]["version"]}</dd>{lic}{credit}</dl></div>
{part}{slist}{alpha}
<details data-ranges="{json.dumps(ranges(sorted(set().union(*(s["cps"] for s in styles)))), separators=(",", ":"))}"><summary>See every character</summary><div class="grid f"></div></details>
</section>''')

cats = "".join(f'<label class="pick"><input type="radio" name="cat" id="cat-{i}" value="{E(c)}"{"" if i else " checked"}><span>{E(c or "All")}</span></label>' for i, c in enumerate([""] + data["categories"]))
words = ["No", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine", "Ten", "Eleven", "Twelve"]
fams = len(data["fonts"])
page = open("template.html", encoding="utf-8").read()
for k, v in {"FACES": "\n".join(faces), "CATS": cats, "BANDS": "\n".join(bands), "SECTIONS": "\n".join(sections),
             "FAMILIES": words[fams] if fams < len(words) else str(fams), "STYLES": str(total), "N": str(fams)}.items():
    page = page.replace("{{" + k + "}}", v)
assert "{{" not in page
open("index.html", "w", encoding="utf-8", newline="\n").write(page)

kind = {".woff2": "font/woff2", ".zip": "application/zip"}
def inline(m):
    p = m.group(2)
    return f'{m.group(1)}data:{kind[os.path.splitext(p)[1]]};base64,{base64.b64encode(open(p, "rb").read()).decode()}"' + (f' download="{os.path.basename(p)}"' if p.endswith(".zip") else "")
one = re.sub(r'(url\("|href=")((?:fonts|downloads)/[^"]+)"(?: download)?', inline, page)
open("font-collection.html", "w", encoding="utf-8", newline="\n").write(one)
# A reader can use the specimen and all six downloads without a web server.
with zipfile.ZipFile("try-the-fonts.zip", "w") as kit:
    def add_file(name, body):
        item = zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0))
        kit.writestr(item, body, compress_type=zipfile.ZIP_DEFLATED)
    add_file("Fonts by Mohamed Elmahdy.html", one.encode("utf-8"))
    with open("../LICENSE-CODE", "rb") as notice:
        add_file("Licenses/Tester code.txt", notice.read().replace(b"\r\n", b"\n"))
    for family in data["fonts"]:
        with open(family["license_file"], "rb") as license_text:
            add_file("Licenses/" + family["id"] + ".txt", license_text.read().replace(b"\r\n", b"\n"))
print(f"{fams} families, {total} styles; index.html {len(page)//1024} KB, one file {len(one)/1048576:.1f} MB")
for z in sorted(os.listdir("downloads")): print(" ", z, os.path.getsize("downloads/" + z)//1024, "KB")

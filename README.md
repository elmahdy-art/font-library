# Fonts by Mohamed Elmahdy

![Cairo and Washington in Elmahdy Display in Arabic and Latin, followed by Naht نحت in a heavy Kufi style.](proofs/two-scripts.png)

Six typefaces in 37 styles. In Elmahdy Display, the same square shapes and angled cuts run through the Arabic and Latin letters. In Naht, the spaces between strokes narrow to slits. No cops cuts its ransom note in both scripts.

**[Download the offline tester](collection/try-the-fonts.zip)** · [Choose a family](#download-a-family) · [Font license](LICENSE.txt) · [My design work](https://elmahdy.art)

On GitHub, open the ZIP link and choose **Download raw file**. Extract it and open **Fonts by Mohamed Elmahdy.html** in your browser. Type in Arabic or Latin, adjust the weight and download a family. The tester works offline without installing fonts.

## A closer look

![Elmahdy Sans and Condensed set the same line at the same size. Hang Tight hangs from the line. No cops mixes six kinds of lettering.](proofs/letterforms.png)

The round **a** in Elmahdy Sans has a second version with a hook. The tail of the **Q** starts inside the circle and ends on the baseline. In the line above, the condensed cut takes 18% less space at the same size.

Elmahdy Sans and Elmahdy Sans Condensed build on [Jost](https://github.com/indestructible-type/Jost) by Owen Earl (indestructible type). The condensed width is new. Hang Tight and No cops grew out of two text effects, upside down letters and a ransom note. Their letterforms are drawn in code.

![No cops sets an Arabic line and a Latin line in mixed clippings, then one Arabic word in each of its six styles.](proofs/no-cops-arabic.png)

No cops cuts its note in Arabic as well as Latin. An Arabic letter changes shape with its place in the word, so each one is clipped in that shape and keeps a stump of the strokes that joined it to its neighbours.

## Download a family

Each family ZIP includes desktop fonts and its own license. All six families are free for personal and commercial work. [Browse the download folder](collection/downloads) or [see the font files](fonts).

| Font | Category | Styles | Version | Files |
|---|---|---|---|---|
| Elmahdy Display | Arabic and Latin | 5 | 0.531 | [ZIP](collection/downloads/elmahdy-display-0.531.zip) |
| Naht نحت | Arabic | 1 | 0.141 | [ZIP](collection/downloads/naht-0.141.zip) |
| Elmahdy Sans | Sans serif | 14 | 1.000 | [ZIP](collection/downloads/elmahdy-sans-1.000.zip) |
| Elmahdy Sans Condensed | Sans serif | 14 | 1.000 | [ZIP](collection/downloads/elmahdy-sans-condensed-1.000.zip) |
| Hang Tight | Experimental | 1 | 0.103 | [ZIP](collection/downloads/hang-tight-0.103.zip) |
| No cops | Experimental, Latin and Arabic | 2, Regular and Paper | 0.200 | [ZIP](collection/downloads/no-cops-0.200.zip) |

If you downloaded the whole repository, open [the collection](collection/index.html) in your browser. [The experimental page](page/font-library.html) lets you copy and paste text effects from Hang Tight and No cops. Both HTML pages run after download.

## Use them in design apps

Double click an OTF or TTF file and choose Install.

**Hang Tight** hangs by default. Stylistic set 1 turns each letter around, set 2 puts it the right way up. For text that reads when the page is turned, use set 1 and type the line backwards. The page does that for you.

**No cops** shuffles its clippings through contextual alternates. Illustrator and InDesign have that on by default, Word has it off (Font, Advanced, Use Contextual Alternates). Stylistic sets 1 to 6 hold one kind of clipping each: headline, fat face, typewriter, stencil, blackletter, outline.

Arabic is in the same two files. Type it and the letters take their joined shapes, lam and alef come as one piece, and vowel signs ride on top. In Arabic the fat face is written with a slanted reed pen, and the blackletter with the same broad nib as the Latin one, so every curve breaks into facets.

**No cops Paper** is the filled scrap behind each letter. Set the same words in it, give it a color, and place it directly underneath.

## License

**Every font here is free for any use, paid work included, under the SIL Open Font License 1.1.** Anyone may use, share and change them. They may not be sold on their own, and a changed version keeps the same license. Each font folder has its own `LICENSE.txt`, and every font file names the license. The two Elmahdy Sans families keep the copyright line of Jost.

The [MIT License](LICENSE-CODE) covers this project's code, including the scripts that build the fonts and the tester. It excludes fonts, letterform artwork, specimen images and other artwork, including anything embedded in a page or script. The font files and their designs retain their own font licenses. The experimental page also uses [Schibsted Grotesk](page/OFL.txt).

## Add a font to the page

1. Put the files and a `LICENSE.txt` in a new folder under `fonts/`.
2. Copy one entry in `collection/collection.json` and change it. `"released": false` shows "In progress, not out yet" and makes no download.
3. Run `python collection/build.py` (needs fontTools and brotli). It counts the styles, reads the version and the characters from the files, and makes the web fonts, the family ZIPs, the page and the offline tester. Update the table links if a version changes.

## Change Hang Tight and No cops

Their letters live in `source/`:

| File | What it holds |
|---|---|
| `letters.py` | one skeleton per character |
| `arabic.py` | one skeleton per Arabic letter and place in the word, and the reed pen and broad nib that draw them |
| `blackletter.py` | the broad nib alphabet, a complete A to Z that could become a font of its own |
| `typekit.py` | the pen: turns skeletons into outlines |
| `fontio.py` | spacing, kerning, names, writing the files |
| `hang_tight.py`, `no_cops.py` | one per font |
| `page.py` | builds the page from `page/template.html` |
| `check.py` | the checks |

Run them in `source/` with a Python that has fontTools and skia-pathops:

```
python hang_tight.py
python no_cops.py
python page.py
python check.py hang
python check.py cops
python check.py page
```

The drawings of the other four families are not in this repo yet, only the finished fonts.

## About the collection

I'm [Mohamed Elmahdy](https://elmahdy.art), a graphic designer in Washington, DC. I choose the letterforms and review the proofs in both scripts, with AI as a tool for producing the font files and the tester. [Get in touch](https://elmahdy.art/contact) if you use the fonts or spot a letter that needs work.

#!/usr/bin/env python3
"""重建 assets/fonts/ 里的 Latin 字体子集（维护者工具，日常出图用不到）。

需要 fontTools 与 brotli：
  uv run --with fonttools --with brotli python assets/fonts/build_fonts.py <src_dir>

<src_dir> 里放上游字体（都来自 github.com/google/fonts 的 ofl/ 目录，SIL OFL 1.1）：
  GoogleSansFlex[...].ttf  → 重命名为 flex.ttf      （googlefonts/googlesans-flex）
  GoogleSansCode[wght].ttf → 重命名为 code.ttf      （googlefonts/googlesans-code）
  STIXTwoText[wght].ttf    → 重命名为 stix.ttf
  STIXTwoText-Italic[wght].ttf → 重命名为 stix-it.ttf

产物（name 表改成中性名，删除命名实例，避免沿用原字体名）：
  da-sans.woff2         DA Sans 正体：wght 300–800、opsz 9–96（浏览器按字号自动选光学尺寸），wdth 100 / ROND 0
  da-sans-italic.woff2  DA Sans 真斜体：slnt -10、opsz 32、wght 300–600（只给副标题这类大号斜体用）
  da-mono.woff2         DA Mono：wght 300–800
  da-serif.woff2        DA Serif 正体：wght 400–700（Times 风格学术衬线）
  da-serif-italic.woff2 DA Serif 斜体：wght 400–700
"""
import io
import pathlib
import sys

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

LATIN = ("U+0020-007E,U+00A0-00FF,U+0131,U+0152-0153,U+02C6,U+02DA,U+02DC,U+2000-206F,"
         "U+2070-209F,U+20AC,U+2122,U+2190-2199,U+21C4-21C6,U+21D2,U+21D4,U+2212,U+2215,"
         "U+221A,U+221E,U+2248,U+2260,U+2264-2265,U+2713,U+2717,U+25CF,U+25CB,U+2022")
GREEK_MATH = "U+0391-03A9,U+03B1-03C9,U+03D1,U+03D5,U+03F5,U+2200-22FF"


def codepoints(spec):
    out = set()
    for part in spec.split(","):
        a = part.strip()[2:]
        if "-" in a:
            x, y = a.split("-")
            out.update(range(int(x, 16), int(y, 16) + 1))
        else:
            out.add(int(a, 16))
    return out


def neutral_names(font, family, style):
    name = font["name"]
    for nid in (1, 2, 3, 4, 6, 16, 17, 21, 22, 25):
        name.removeNames(nameID=nid)
    ps = family.replace(" ", "") + "-" + style
    for nid, value in {1: family, 2: style, 3: ps + ";subset", 4: f"{family} {style}", 6: ps,
                       16: family, 17: style}.items():
        name.setName(value, nid, 3, 1, 0x409)
    if "fvar" in font:
        font["fvar"].instances = []
    if "STAT" in font:
        del font["STAT"]


def build(src, out, family, style, limits=None, extra=""):
    font = TTFont(src)
    if limits:
        font = instancer.instantiateVariableFont(font, limits, updateFontNames=False)
        buf = io.BytesIO()
        font.save(buf)
        buf.seek(0)
        font = TTFont(buf)
    opts = subset.Options()
    opts.flavor = "woff2"
    opts.layout_features = ["*"]
    opts.name_IDs = ["*"]
    opts.hinting = False
    opts.notdef_outline = True
    sub = subset.Subsetter(opts)
    sub.populate(unicodes=codepoints(LATIN + ("," + extra if extra else "")))
    sub.subset(font)
    neutral_names(font, family, style)
    font.flavor = "woff2"
    font.save(out)
    print(f"{out.name:24s} {out.stat().st_size / 1024:6.1f} KB")


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    src = pathlib.Path(sys.argv[1])
    dst = pathlib.Path(__file__).resolve().parent
    flex = {"wdth": 100, "ROND": 0}
    build(src / "flex.ttf", dst / "da-sans.woff2", "DA Sans", "Regular",
          {**flex, "wght": (300, 800), "opsz": (9, 96), "slnt": 0}, GREEK_MATH)
    build(src / "flex.ttf", dst / "da-sans-italic.woff2", "DA Sans", "Italic",
          {**flex, "wght": (300, 600), "opsz": 32, "slnt": -10})
    build(src / "code.ttf", dst / "da-mono.woff2", "DA Mono", "Regular")
    build(src / "stix.ttf", dst / "da-serif.woff2", "DA Serif", "Regular", None, GREEK_MATH)
    build(src / "stix-it.ttf", dst / "da-serif-italic.woff2", "DA Serif", "Italic", None, GREEK_MATH)


if __name__ == "__main__":
    main()

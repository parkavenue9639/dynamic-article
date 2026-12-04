#!/usr/bin/env python3
"""按页面实际用到的汉字，从 Noto Sans SC 可变字体里切出 woff2 子集（由 embed_fonts.py 调用）。

需要 fontTools 与 brotli；embed_fonts.py 会在缺依赖时改用 `uv run --with fonttools --with brotli` 调起本脚本。

用法：cjk_font.py <NotoSansSC[wght].ttf> <chars.txt> <out.woff2>
产物：family "DA Sans SC"，保留 wght 300–800，name 表改成中性名（Noto 的 OFL 保留字体名是 "Source"）。
"""
import io
import sys

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer


def main():
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    src, chars_file, out = sys.argv[1:]
    chars = {ord(c) for c in open(chars_file, encoding="utf-8").read()}
    font = TTFont(src)
    font = instancer.instantiateVariableFont(font, {"wght": (300, 800)}, updateFontNames=False)
    buf = io.BytesIO()
    font.save(buf)
    buf.seek(0)
    font = TTFont(buf)
    opts = subset.Options()
    opts.flavor = "woff2"
    opts.hinting = False
    opts.layout_features = ["*"]
    opts.name_IDs = ["*"]
    sub = subset.Subsetter(opts)
    sub.populate(unicodes=chars)
    sub.subset(font)
    name = font["name"]
    for nid in (1, 2, 3, 4, 6, 16, 17, 21, 22, 25):
        name.removeNames(nameID=nid)
    for nid, value in {1: "DA Sans SC", 2: "Regular", 3: "DASansSC-Regular;subset", 4: "DA Sans SC",
                       6: "DASansSC-Regular", 16: "DA Sans SC", 17: "Regular"}.items():
        name.setName(value, nid, 3, 1, 0x409)
    font["fvar"].instances = []
    if "STAT" in font:
        del font["STAT"]
    font.flavor = "woff2"
    font.save(out)


if __name__ == "__main__":
    main()

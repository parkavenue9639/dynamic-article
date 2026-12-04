#!/usr/bin/env python3
"""把 skill 自带的字体以 data URI 内嵌进文章，页面仍然自包含。

用法：
  python3 -I scripts/embed_fonts.py article.html            # 内嵌页面用到的 DA 字体；有 "DA Sans SC" 时按页切中文子集
  python3 -I scripts/embed_fonts.py article.html --no-cjk   # 只内嵌 Latin 字体，中文走系统字体

文章 <style> 里要有占位注释 /*@fonts*/（三个模板都已带）。重复运行是幂等的：已嵌入的块会被整体替换。
只内嵌 CSS 里实际引用到的字体家族（在占位块以外出现 "DA Sans" / "DA Mono" / "DA Serif" / "DA Sans SC" 即算引用；
其他 data-style 预设块里的引用不算）。

Latin 字体（assets/fonts/，SIL OFL 1.1，许可原文在同目录，构建方法见 build_fonts.py）：
  DA Sans   ← Google Sans Flex：正体 wght 300–800、opsz 9–96（按字号自动切光学尺寸）；另有 slnt -10 的真斜体
  DA Mono   ← Google Sans Code：wght 300–800
  DA Serif  ← STIX Two Text：正体 + 斜体，wght 400–700（Times 风格学术衬线，preprint 用）
中文（可选）：
  DA Sans SC ← Noto Sans SC 可变字体，只切本页用到的汉字（通常 60–100 KB），保留 wght 300–800。
  需要 fontTools + brotli：本进程能 import 就直接用，否则有 uv 时自动 `uv run --with fonttools --with brotli`；
  源字体缓存在 ~/.cache/dynamic-article/（首次运行从 github.com/google/fonts 下载约 17 MB），也可用环境变量
  DA_CJK_FONT 指向本地的 NotoSansSC[wght].ttf。两者都不满足时跳过中文、页面退回系统字体，并打印原因。
CSS 里一律用中性名字，不沿用原字体名。
"""
import base64
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent
FONTS = HERE.parent / "assets" / "fonts"
# (family, file, weight, style)
FACES = [
    ("DA Sans", "da-sans.woff2", "300 800", "normal"),
    ("DA Sans", "da-sans-italic.woff2", "300 600", "italic"),
    ("DA Mono", "da-mono.woff2", "300 800", "normal"),
    ("DA Serif", "da-serif.woff2", "400 700", "normal"),
    ("DA Serif", "da-serif-italic.woff2", "400 700", "italic"),
]
CJK_FAMILY = "DA Sans SC"
CJK_URL = "https://raw.githubusercontent.com/google/fonts/main/ofl/notosanssc/NotoSansSC%5Bwght%5D.ttf"
CJK_CACHE = pathlib.Path.home() / ".cache" / "dynamic-article" / "NotoSansSC[wght].ttf"
PLACEHOLDER = "/*@fonts*/"
BLOCK_RE = re.compile(r"/\*@fonts:begin\*/.*?/\*@fonts:end\*/", re.S)


def face(family, data, weight, style):
    return (f'@font-face{{font-family:"{family}";src:url(data:font/woff2;base64,{base64.b64encode(data).decode()}) '
            f'format("woff2");font-weight:{weight};font-style:{style};font-display:block;}}')


def used(text, family):
    return re.search(r'["\']' + re.escape(family) + r'["\']', text) is not None


def cjk_chars(text):
    body = BLOCK_RE.sub("", text)
    return "".join(sorted({c for c in body if ord(c) >= 0x2E80 and not 0xFE00 <= ord(c) <= 0xFE0F}))


def cjk_source():
    env = os.environ.get("DA_CJK_FONT")
    if env:
        return pathlib.Path(env)
    if not CJK_CACHE.exists():
        CJK_CACHE.parent.mkdir(parents=True, exist_ok=True)
        print(f"首次使用：下载 Noto Sans SC 可变字体（约 17 MB）→ {CJK_CACHE}")
        tmp = CJK_CACHE.with_suffix(".part")
        urllib.request.urlretrieve(CJK_URL, tmp)
        tmp.rename(CJK_CACHE)
    return CJK_CACHE


def build_cjk(chars):
    """返回 (woff2 bytes, None) 或 (None, 跳过原因)。"""
    try:
        import fontTools  # noqa: F401
        runner = [sys.executable]
    except ImportError:
        uv = shutil.which("uv")
        if not uv:
            return None, "缺 fontTools 且找不到 uv（pip install fonttools brotli 后重跑，或加 --no-cjk）"
        runner = [uv, "run", "--quiet", "--no-project", "--with", "fonttools", "--with", "brotli", "python"]
    try:
        src = cjk_source()
    except Exception as exc:  # 网络或磁盘问题
        return None, f"取不到 Noto Sans SC 源字体：{exc}（可设 DA_CJK_FONT 指向本地文件）"
    with tempfile.TemporaryDirectory(prefix="da-cjk-") as tmp:
        cf = pathlib.Path(tmp) / "chars.txt"
        out = pathlib.Path(tmp) / "cjk.woff2"
        cf.write_text(chars, encoding="utf-8")
        proc = subprocess.run(runner + [str(HERE / "cjk_font.py"), str(src), str(cf), str(out)],
                              capture_output=True, text=True)
        if proc.returncode != 0 or not out.exists():
            return None, "中文子集失败：" + (proc.stderr.strip().splitlines() or ["未知错误"])[-1]
        return out.read_bytes(), None


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    flags = {a for a in sys.argv[1:] if a.startswith("--")}
    if len(args) != 1 or flags - {"--no-cjk"}:
        sys.exit(__doc__)
    path = pathlib.Path(args[0])
    text = path.read_text(encoding="utf-8")
    probe = BLOCK_RE.sub("", text)
    # base.html 这类多预设页面：只看当前 data-style，其他预设块里引用的字体不算
    m = re.search(r'<div[^>]*\bid="page"[^>]*>', text)
    style = re.search(r'data-style="([^"]+)"', m.group(0)) if m else None
    if style:
        probe = re.sub(r'#page\[data-style="(?!' + re.escape(style.group(1)) + r'")[^"]*"\][^{]*\{[^}]*\}', "", probe)

    rules, report = [], []
    for family, file, weight, style in FACES:
        if used(probe, family):
            data = (FONTS / file).read_bytes()
            rules.append(face(family, data, weight, style))
            report.append(f"{family}{' 斜体' if style == 'italic' else ''} {len(data) / 1024:.0f}KB")
    if used(probe, CJK_FAMILY):
        if "--no-cjk" in flags:
            report.append(f"{CJK_FAMILY} 跳过（--no-cjk）")
        else:
            chars = cjk_chars(text)
            data, why = build_cjk(chars) if chars else (None, "页面没有汉字")
            if data:
                rules.append(face(CJK_FAMILY, data, "300 800", "normal"))
                rules.append(f"/*@cjk-chars:{chars.replace('*/', '')}*/")  # 审计据此发现改字后没重跑
                report.append(f"{CJK_FAMILY} {len(chars)} 字 {len(data) / 1024:.0f}KB")
            else:
                report.append(f"{CJK_FAMILY} 跳过：{why}")
    if not rules:
        sys.exit(f"{path} 没有引用任何 DA 字体（\"DA Sans\" / \"DA Mono\" / \"DA Serif\"），无需内嵌")
    block = "/*@fonts:begin*/\n" + "\n".join(rules) + "\n/*@fonts:end*/"

    # 只在 <style> 里找占位，避免误替换注释或正文里提到的同名字符串
    for m in re.finditer(r"<style[^>]*>(.*?)</style>", text, re.S):
        body = m.group(1)
        if BLOCK_RE.search(body):
            body = BLOCK_RE.sub(lambda _: block, body, count=1)
        elif PLACEHOLDER in body:
            body = body.replace(PLACEHOLDER, block, 1)
        else:
            continue
        text = text[:m.start(1)] + body + text[m.end(1):]
        break
    else:
        sys.exit(f"{path} 的 <style> 里没有 {PLACEHOLDER} 占位：在 <style> 开头加一行 {PLACEHOLDER} 再运行")
    path.write_text(text, encoding="utf-8")
    print("已内嵌：" + "，".join(report) + f" → {path}")


if __name__ == "__main__":
    main()

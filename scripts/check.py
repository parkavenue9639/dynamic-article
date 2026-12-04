#!/usr/bin/env python3
"""动态文章验收：版面审计 + 按时刻截图 + 对照拼图。只用标准库和本机 Chrome/Chromium。

用法：
  python3 -I scripts/check.py path/to/article.html [--out DIR] [--times 0,4,10,16,22]
                              [--no-shots] [--no-reference] [--window 1080x1504] [--scale 1]

产出（默认在 <html 同目录>/_check/）：
  audit.json        审计结果（errors / warnings / info）
  t00_0.png ...     各时刻截图（?t=秒&chrome=0，纸面 1:1）
  player.png        带播放条的整窗截图
  sheet.png         参考帧 frame-04 + 各时刻截图拼在一张图里，用来一眼核对神似
退出码：有 error 时为 1，否则 0。
"""
import argparse
import html
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
SKILL = HERE.parent
STYLE_REFERENCES = {
    "preprint": SKILL / "assets" / "reference" / "frame-04.jpg",
    "material": SKILL / "assets" / "reference" / "other-templates" / "material-loop.jpg",
    "reading-notes": SKILL / "assets" / "reference" / "other-templates" / "reading-notes.jpg",
    "playbook": SKILL / "assets" / "reference" / "other-templates" / "harness-notes.jpg",
    "system-sheet": SKILL / "assets" / "reference" / "other-templates" / "grokbot-obsidian.jpg",
}

CHROME_CANDIDATES = [
    os.environ.get("CHROME", ""),
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
]


def find_chrome():
    for c in CHROME_CANDIDATES:
        if not c:
            continue
        p = c if os.path.isabs(c) else shutil.which(c)
        if p and os.path.exists(p):
            return p
    sys.exit("找不到 Chrome/Chromium：设置环境变量 CHROME=/path/to/chrome 后重试")


def chrome(binary, args, timeout=90):
    base = [binary, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run",
            "--no-default-browser-check", "--mute-audio", "--allow-file-access-from-files"]
    if sys.platform.startswith("linux"):
        base.append("--no-sandbox")
    with tempfile.TemporaryDirectory(prefix="da-chrome-") as prof:
        r = subprocess.run(base + [f"--user-data-dir={prof}"] + args,
                           capture_output=True, timeout=timeout)
    return r.stdout.decode("utf-8", "replace")


def run_audit(binary, src, out, window):
    text = src.read_text(encoding="utf-8")
    inj = "<script>\n" + (HERE / "audit.js").read_text(encoding="utf-8") + "\n</script>\n"
    if "</body>" in text:
        i = text.rfind("</body>")
        text = text[:i] + inj + text[i:]
    else:
        text += inj
    tmp = out / ".audit-page.html"
    tmp.write_text(text, encoding="utf-8")
    w, h = window
    dom = chrome(binary, [f"--window-size={w},{h}", "--force-device-scale-factor=1",
                          "--virtual-time-budget=8000", "--run-all-compositor-stages-before-draw",
                          "--dump-dom", tmp.as_uri()])
    tmp.unlink(missing_ok=True)
    found = re.findall(r'<pre id="__audit">(.*?)</pre>', dom, re.S)
    if not found:
        return {"errors": ["审计没有产出结果：页面脚本可能报错，或 window.seek 未定义"], "warnings": [], "info": {}}
    return json.loads(html.unescape(found[-1]))


def shoot(binary, src, out, times, scale):
    shots = []
    for t in times:
        name = f"t{float(t):04.1f}".replace(".", "_") + ".png"
        path = out / name
        url = src.as_uri() + f"?t={t}&chrome=0"
        chrome(binary, ["--window-size=1080,1440", f"--force-device-scale-factor={scale}",
                        "--virtual-time-budget=3000", f"--screenshot={path}", url])
        if path.exists():
            shots.append((t, path))
        else:
            print(f"  ! 截图失败：t={t}", file=sys.stderr)
    # 带播放条的整窗截图：核对控制条不压纸面
    chrome(binary, ["--window-size=1080,1504", "--force-device-scale-factor=1", "--virtual-time-budget=3000",
                    f"--screenshot={out / 'player.png'}", src.as_uri() + f"?t={times[0] if times else 0}"])
    return shots


def resolve_reference(ref_arg, detected_style):
    if ref_arg:
        p = STYLE_REFERENCES.get(ref_arg.lower())
        if p is None:
            p = pathlib.Path(ref_arg).expanduser().resolve()
        return (ref_arg, p) if p.exists() else (None, None)
    style = (detected_style or "preprint").lower()
    p = STYLE_REFERENCES.get(style)
    if p and p.exists():
        return style, p
    return None, None


def contact_sheet(binary, out, shots, ref_info):
    tiles = []
    ref_label, ref_path = ref_info
    if ref_path and ref_path.exists():
        tiles.append((f"参考（{ref_label}）", ref_path.as_uri()))
    tiles += [(f"t = {t}s", p.as_uri()) for t, p in shots]
    if not tiles:
        return None
    cols = 3 if len(tiles) > 4 else len(tiles)
    rows = (len(tiles) + cols - 1) // cols
    tw, th = 540, 720
    W, H = cols * (tw + 16) + 16, rows * (th + 40) + 16
    cells = "".join(
        f'<figure><figcaption>{html.escape(lbl)}</figcaption><img src="{src}"></figure>' for lbl, src in tiles)
    doc = f"""<!DOCTYPE html><meta charset="utf-8"><style>
    body{{margin:0;background:#1c1b19;font:600 15px -apple-system,PingFang SC,sans-serif;color:#eee}}
    main{{display:grid;grid-template-columns:repeat({cols},{tw}px);gap:16px;padding:16px}}
    figure{{margin:0}} figcaption{{height:24px}} img{{width:{tw}px;height:{th}px;object-fit:contain;background:#fff;display:block}}
    </style><main>{cells}</main>"""
    sheet_html = out / ".sheet.html"
    sheet_html.write_text(doc, encoding="utf-8")
    sheet = out / "sheet.png"
    chrome(binary, [f"--window-size={W},{H}", "--force-device-scale-factor=1",
                    "--virtual-time-budget=3000", f"--screenshot={sheet}", sheet_html.as_uri()])
    sheet_html.unlink(missing_ok=True)
    return sheet if sheet.exists() else None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("html")
    ap.add_argument("--out")
    ap.add_argument("--times", default="0,4,10,16,22")
    ap.add_argument("--window", default="1080x1504", help="审计用窗口尺寸（含底部控制条）")
    ap.add_argument("--scale", default="1", help="截图像素比，核对细节可用 2")
    ap.add_argument("--no-shots", action="store_true")
    ap.add_argument("--reference", help="指定对照参考图（预设风格名如 playbook，或图片路径）")
    ap.add_argument("--no-reference", action="store_true", help="拼图里不放参考帧")
    a = ap.parse_args()

    src = pathlib.Path(a.html).resolve()
    if not src.exists():
        sys.exit(f"文件不存在：{src}")
    out = pathlib.Path(a.out).resolve() if a.out else src.parent / "_check"
    out.mkdir(parents=True, exist_ok=True)
    binary = find_chrome()
    window = tuple(int(v) for v in a.window.lower().split("x"))

    rep = run_audit(binary, src, out, window)
    (out / "audit.json").write_text(json.dumps(rep, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"== 审计 {src.name}")
    for e in rep["errors"]:
        print("  ERROR  " + e)
    for w in rep["warnings"]:
        print("  WARN   " + w)
    if rep.get("info"):
        print("  INFO   " + json.dumps(rep["info"], ensure_ascii=False))
    if not rep["errors"] and not rep["warnings"]:
        print("  OK     无问题")

    if not a.no_shots:
        times = [x.strip() for x in a.times.split(",") if x.strip()]
        shots = shoot(binary, src, out, times, a.scale)
        ref_info = (None, None) if a.no_reference else resolve_reference(a.reference, rep.get("info", {}).get("style"))
        sheet = contact_sheet(binary, out, shots, ref_info)
        print(f"== 截图 {len(shots)} 张 → {out}")
        if sheet:
            print(f"== 对照拼图 → {sheet}（用 Read 打开逐项对照）")
    sys.exit(1 if rep["errors"] else 0)


if __name__ == "__main__":
    main()

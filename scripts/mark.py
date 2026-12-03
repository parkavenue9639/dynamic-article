#!/usr/bin/env python3
"""页眉左上作者图标：识别当前 agent harness，并把预置图标以 data URI 嵌入文章。只用标准库。

用法：
  python3 -I scripts/mark.py detect                          # 打印识别结果与依据
  python3 -I scripts/mark.py apply ARTICLE.html              # 自动识别并嵌入
  python3 -I scripts/mark.py apply ARTICLE.html --harness codex [--label "Codex 预印本笔记"]
  python3 -I scripts/mark.py apply ARTICLE.html --file my-logo.png   # 用户另给的图标
  python3 -I scripts/mark.py list

识别顺序：① 进程树里最近的已知 harness 进程；② 每次工具调用才注入的环境变量
（Codex 沙箱禁用 ps 时靠它）；③ PATH 最前面的 harness 目录；④ 会话级环境变量
（嵌套启动时会被继承，只作兜底）。规则在 assets/marks/marks.json。识别不出时退出码 2：不要猜，用 --harness 指定，
或保留模板里的中性印章并在交付说明里写明。
"""
import argparse
import base64
import html
import json
import os
import pathlib
import re
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
MARKS = HERE.parent / "assets" / "marks"
MANIFEST = json.loads((MARKS / "marks.json").read_text(encoding="utf-8"))["marks"]
INTERPRETERS = {"node", "bun", "deno", "python", "python3", "ruby"}


def find(id_or_alias):
    key = id_or_alias.strip().lower()
    for m in MANIFEST:
        if key == m["id"] or key in m["aliases"]:
            return m
    return None


def proc_chain(limit=40):
    """[(pid, exe, argv1)]，从父进程开始向上。"""
    chain, pid = [], os.getppid()
    for _ in range(limit):
        if pid <= 1:
            break
        try:
            out = subprocess.run(["ps", "-o", "ppid=", "-o", "comm=", "-p", str(pid)],
                                 capture_output=True, text=True, timeout=5).stdout.strip()
            args = subprocess.run(["ps", "-o", "args=", "-p", str(pid)],
                                  capture_output=True, text=True, timeout=5).stdout.strip()
        except Exception:
            break
        if not out:
            break
        ppid_s, _, comm = out.partition(" ")
        comm = comm.strip()
        toks = args.split()
        argv1 = ""
        base = os.path.basename(comm).lower()
        if base in INTERPRETERS or re.match(r"python\d", base) or re.match(r"\d+\.\d+\.\d+$", base):
            argv1 = next((t for t in toks[1:] if not t.startswith("-")), "")
        chain.append((pid, comm, argv1))
        try:
            pid = int(ppid_s.strip())
        except ValueError:
            break
    return chain


def detect():
    # ① 进程树：最近的已知 harness 进程（沙箱里 ps 可能被禁止，此时为空）
    for pid, exe, argv1 in proc_chain():
        for cand in (exe, argv1):
            if not cand:
                continue
            low = cand.lower()
            for m in MANIFEST:
                for pat in m["process"]:
                    if re.search(pat, low):
                        return m, f"进程 {pid}：{cand}（规则 {pat}）"
    # ② 调用级环境变量：只有当前这次工具调用的 harness 会注入
    hits = [(m, v) for m in MANIFEST for v in m.get("call_env", []) if os.environ.get(v)]
    if len(hits) == 1 or len({m["id"] for m, _ in hits}) == 1:
        return hits[0][0], f"调用级环境变量 {hits[0][1]}"
    # ③ PATH 最前面的 harness 目录（多个调用级变量并存时也用它裁决）
    for entry in os.environ.get("PATH", "").split(os.pathsep):
        low = entry.lower()
        for m in MANIFEST:
            if any(re.search(pat, low) for pat in m.get("path", [])):
                if not hits or m["id"] in {h[0]["id"] for h in hits}:
                    return m, f"PATH 前部目录 {entry}"
    if hits:
        return hits[0][0], f"调用级环境变量 {hits[0][1]}（多个 harness 并存，取第一个）"
    # ④ 会话级环境变量：可能被嵌套启动继承，只作兜底
    for m in MANIFEST:
        for var in m["env"]:
            if os.environ.get(var):
                return m, f"会话环境变量 {var}（兜底，可能是外层 harness 继承下来的；不确定时用 --harness 指定）"
    return None, "进程树、调用级变量、PATH、会话变量都没有匹配"


def data_uri(path):
    p = pathlib.Path(path)
    mime = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".svg": "image/svg+xml", ".webp": "image/webp"}.get(p.suffix.lower())
    if not mime:
        sys.exit(f"不支持的图标格式：{p.suffix}（用 png/jpg/svg/webp）")
    return f"data:{mime};base64," + base64.b64encode(p.read_bytes()).decode()


MARK_RE = re.compile(r'<div class="mark"[^>]*>.*?</div>', re.S)
LABEL_RE = re.compile(r'(<div class="brand-name">)(.*?)(</div>)', re.S)


def apply(article, mark, file=None, label=None):
    path = pathlib.Path(article)
    text = path.read_text(encoding="utf-8")
    if not MARK_RE.search(text):
        sys.exit('文章里找不到 <div class="mark">…</div>：先从模板复制页眉')
    if file:
        uri, name, hid = data_uri(file), "作者图标", "custom"
    else:
        uri, name, hid = data_uri(MARKS / mark["file"]), mark["name"], mark["id"]
    new = (f'<div class="mark" data-harness="{hid}" title="{html.escape(name)}">'
           f'<img src="{uri}" alt="{html.escape(name)}" width="30" height="30"/></div>')
    text = MARK_RE.sub(lambda _: new, text, count=1)
    if label:
        text = LABEL_RE.sub(lambda m: m.group(1) + html.escape(label) + m.group(3), text, count=1)
    path.write_text(text, encoding="utf-8")
    return name


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("detect")
    sub.add_parser("list")
    a = sub.add_parser("apply")
    a.add_argument("article")
    a.add_argument("--harness", default="auto", help="claude-code / codex / omp / agy / grok，或 auto")
    a.add_argument("--file", help="用户提供的图标文件，优先于 --harness")
    a.add_argument("--label", help="同时改写页眉字标（默认保留「预印本笔记」）")
    args = ap.parse_args()

    if args.cmd == "list":
        for m in MANIFEST:
            print(f"{m['id']:12} {m['name']:12} 别名：{', '.join(m['aliases'])}")
        return
    if args.cmd == "detect":
        m, why = detect()
        print(f"{m['id'] if m else 'unknown'}\t{m['name'] if m else '-'}\t{why}")
        sys.exit(0 if m else 2)
    # apply
    if args.file:
        name = apply(args.article, None, file=args.file, label=args.label)
        print(f"已嵌入用户图标 → {args.article}")
        return
    if args.harness == "auto":
        m, why = detect()
        if not m:
            print(f"识别不出当前 harness（{why}）：用 --harness 指定，或保留中性印章并在交付说明里写明", file=sys.stderr)
            sys.exit(2)
    else:
        m, why = find(args.harness), "手动指定"
        if not m:
            sys.exit(f"未知 harness：{args.harness}（可选：{', '.join(x['id'] for x in MANIFEST)}）")
    name = apply(args.article, m, label=args.label)
    print(f"已嵌入 {name} 图标（{why}）→ {args.article}")


if __name__ == "__main__":
    main()

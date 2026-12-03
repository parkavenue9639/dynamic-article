---
name: dynamic-article
description: >-
  把论文、技术讲义或专题调研做成「动态文章」：一个可直接打开的自包含 HTML（1080×1440 固定纸面），
  先调研提炼一手证据，再根据内容本质选定或自创视觉风格并组装版面，正文高亮与图示/代码等视觉载体按
  「讲解步」同步联动，24 秒无声循环，支持 ?t= 确定性定格截图。用于论文动态解读、技术笔记一页纸、
  系统架构动图、专题调研一页纸。不用于普通纯文摘要、PPT、口播/配音视频或文生视频。
---

# 动态文章（dynamic-article）

一张信息密、镜头固定的「动态一页纸」：动的只是正在讲的那句话、对应的图示或代码部件，加上几路并行的局部动效。

**不是** PPT、营销海报、口播视频或文生视频。用户没要视频或配音时，只交付 HTML，不生成 MP4/TTS。

## 核心不变量与自由度

- **必须守住的不变量**：自包含单 HTML（无外链）、`1080×1440` 固定纸面与固定镜头、`window.seek(t)` 确定性驱动（无 CSS `transition/animation`）、每步讲解步同时点亮正文与视觉载体、`≥ 3` 路并行动效、专家级信息厚度（6–10 个实质信息单元、正文 `10.5–12.2px`）、不编造数据。
- **充分开放的自由度**：**不固定死风格，也不强套固定栏位**。`references/visual-spec.md` 提供的 5 套预设（`preprint` / `reading-notes` / `playbook` / `system-sheet` / `blueprint`）只是**快捷起点与学习样板**，你可以直接选用、混搭微调，或设为 `data-style="custom"` 自创风格；版面结构完全由内容提炼卡决定，**有真实内容才放对应组件，绝不硬凑**。

## 交付物

- 自包含 HTML（CSS、SVG、JS、图标 data URI 全在一个文件内，无任何外链）。
- 纸面 `1080×1440`（3:4），默认循环播放，底部保留带放播放条（◀ 暂停 ▶、可拖动进度、当前讲解步）。
- `?t=秒` 定格到该帧，`&chrome=0` 隐藏播放条；`scripts/check.py` 跑过且 0 ERROR，WARN 已处理或在交付说明中写明原因。

## 流程

1. **调研与提炼**（读 `references/research-distill.md`）：
   - 单篇论文/讲义走「精读模式」，多源主题/系统对比走「拆角并行 + 一手来源优先」调研模式；
   - 动手画版面前先写出 **6 项内容提炼卡**（核心命题、问题缺口、机制主线、一手证据账本、局限边界、出处元数据），显式区分定量与定性、事实与推论。
2. **定风格与内容布局**（读 `references/visual-spec.md`）：
   - 先决定视觉载体：真实多组数值 → 数据图；无真实数值时**禁止硬画示意柱图**，改用机制图/对比表/指标卡；有算法或 Prompt → `.algo` / `.code-block`；有流水线/分步方法 → 通栏图或宫格；
   - 选择预设风格（或 `custom` 自创），从通用区段（导语区、视觉主区、双栏/非对称/堆叠主体区）自由拼装布局。
3. **写讲解步表**（读 `references/motion-spec.md`）：
   - 5–7 步（每步约 4s），每步写明四列：讲什么、正文目标、视觉目标（SVG 图元或带 `data-visual` 的代码/日志/表格/指标卡）、标签；
   - **每步必须正文与视觉载体同时亮**。
4. **基于底座构建**：
   - 复制 `assets/template/base.html` 起步（若明确做学术预印本，也可参考 `assets/template/article.html`）；
   - 设置 `#page[data-style]` 与区段内容，标注 `data-step` / `data-seq` / `data-ride` / `data-hit` / `data-visual`，重写 `TIMELINE`（`ENGINE` 段不要改）；
   - 运行 `scripts/mark.py apply` 嵌入当前 agent 的作者图标（见硬性规则）。
5. **验收**：
   ```bash
   python3 -I <skill>/scripts/check.py <article.html> --no-shots  # 迭代期先秒级清零 ERROR
   python3 -I <skill>/scripts/check.py <article.html>             # 最终审计 + 5 帧截图 + 对照拼图
   ```
   读终端里的 ERROR/WARN，并用 Read 打开 `_check/sheet.png` 逐帧核对排版与联动；需要核对小字时加 `--scale 2`。`check.py` 会按 `data-style` 自动匹配参考样板（也可用 `--reference` 指定或 `--no-reference` 跳过）。
6. **交付**：给出 HTML 路径与拼图路径，简要说明：选用的风格与布局思路、讲解步节奏、哪些数据为定量/定性、作者图标来源。

## 硬性规则

- **不编造**：源文没有的数字、结论、作者、机构一律不写；定性对比不硬画数值柱状图。
- **不放他人商标**：标题不加公司前缀，页眉不放第三方 logo。机构名仅作为作者署名纯文本出现。
- **作者图标**（页眉左上 `.mark`）是**做这一页的 agent 自己的图标**，预置图标在 `assets/marks/`，用脚本嵌入，不要手抄 base64：
  ```bash
  python3 -I <skill>/scripts/mark.py apply <article.html>          # 沿进程树自动识别
  python3 -I <skill>/scripts/mark.py apply <article.html> --harness codex   # 识别失败（退出码 2）或指定时
  ```
  识别不出时保留中性几何印章并在交付说明写明；用户另给图标用 `--file logo.png`。
- SVG `<text>` 里不用 HTML `<sub>`/`<sup>`，改用 `<tspan baseline-shift="sub">`。
- 镜头固定：不推近、不平移、不全页淡入淡出、不翻页。

## 质量验收清单

- 纸面 `1080×1440` 无越界、无溢出、正文绝不压页脚、无底部大块空洞，播放条不压页脚。
- 专家级信息厚度：6–10 个实质信息单元、正文 `10.5–12.2px`、优先复合多栏而非全页单栏大横条堆叠、每张图高信息密度不画装饰空图。
- 配色与字体服从所选（或自创）风格的统一视觉语言，高数据墨水比，无 PPT 式大留白或营销卡片重阴影。
- 图内无文字重叠、无压线、无超出 `viewBox`；t=0 首帧即完整可读。
- 任意时刻至少 3 路动效并行；每个讲解步都是正文与视觉载体（SVG 或 `data-visual`）同时点亮。
- 焦点对比清晰、视觉节奏交替：单步局部聚焦不整图全亮，图/微图与文字/代码交替出现，在 `sheet.png` 缩略图上能一眼看出每步焦点移动。

## 资源索引

| 路径 | 什么时候读 |
|---|---|
| `references/research-distill.md` | 第 1 步：单篇精读与多源并行调研、6 项内容提炼卡、内容到视觉载体的映射 |
| `references/visual-spec.md` | 第 2 步：通用视觉纪律、5 套预设风格参考、自创风格指南、通用区段拼装 |
| `references/motion-spec.md` | 第 3–4 步：讲解步写法、`data-*` / `data-visual` 声明、TIMELINE 参数 |
| `references/reference-assets.md` | 需要对照官方样板图时查看各参考图的对应关系 |
| `assets/template/base.html` | 第 4 步：干净、风格解耦的通用最小底座（推荐起点） |
| `assets/template/article.html` | `preprint` 风格的完整实操范例（Harness²） |
| `scripts/check.py` / `scripts/audit.js` | 第 5 步：自动化排版与动效审计、截图与拼图 |
| `scripts/mark.py` + `assets/marks/` | 第 4 步：自动识别 harness 并嵌入页眉作者图标 |

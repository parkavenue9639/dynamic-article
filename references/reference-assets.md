# 对照素材说明

素材来源：公开 X 视频 https://x.com/savvy_luvvvv/status/2128176116443861428 （作者 @savvy_luvvvv），内容是对论文 Harness²（arXiv:2610.14224）做的中文一页纸重排。

这些素材只用来核对排版和动效。不要把视频里的文字或第三方商标搬进新页面。所有路径相对于技能根目录。

**这些文件不随开源仓库分发**：它们是原作者的作品，`assets/reference/` 已被 `.gitignore` 排除。目录不存在时照常工作：数值以 `visual-spec.md` 和模板为准，`check.py` 会自动略去拼图里的参考帧。想逐帧对照，可以从原帖自行获取，按下表的文件名放进 `assets/reference/`。

## 主模板（预印本一页纸）

| 文件 | 内容 |
|---|---|
| `assets/reference/original-loop.mp4` | 原始循环视频：24.04s，720×960（3:4），60fps，镜头固定 |
| `assets/reference/frame-04.jpg` | 最清晰的完整对照帧（约 4s）。下笔和验收以它为准，`check.py` 拼图的第一格就是它 |
| `assets/reference/frame-01.jpg` | t≈1s 的完整页，看静态底图应有的密度 |
| `assets/reference/crops/header.jpg` | 页眉：圆角图标 + 字标，右侧两行提要，顶部两段蓝线 |
| `assets/reference/crops/title.jpg` | 居中超粗宋体两行标题 |
| `assets/reference/crops/abs-points.jpg` | 宋体摘要（含扫过高亮）+ 浅底要点面板（激活条目为浅蓝底） |
| `assets/reference/crops/fig-row.jpg` | 上排三图：循环图、候选版本、带边框的任务卡面板 |
| `assets/reference/crops/fig1a.jpg` / `fig1b.jpg` / `fig2.jpg` | 三张图各自的细节 |
| `assets/reference/crops/fig3.jpg` | 并行（H → 候选 → Compose → H*）对比串行（H → P-P-C → H1 → …） |
| `assets/reference/crops/algo.jpg` | 算法框：上下粗线、蓝色 ▶ 行游标、蓝色注释 |
| `assets/reference/crops/chart.jpg` | 常驻柱状图，激活组有虚线趋势和顶点圆点 |
| `assets/reference/crops/footer.jpg` / `left-margin.jpg` | 页脚斜体作品名与页码，左侧竖排出处 |
| `assets/reference/crops/diff-01-vs-04.jpg` | frame-01 与 frame-04 的差值图：亮的地方才是运动区域，说明原片没有全页推近或淡出 |

要看某一时刻的原片，可以抽帧（需要 ffmpeg）：

```bash
ffmpeg -v error -ss 10 -i assets/reference/original-loop.mp4 -frames:v 1 /tmp/ref-t10.png
```

后半段抽出的帧会发虚，这是视频压缩造成的，不是原片在淡出。核对清晰度用 frame-01 和 frame-04。

## 同一家族的其他预设学习样板

它们也是密排中文一页纸，只是风格和版面结构不同。可以在 `base.html` 中直接选择对应 `data-style`，或作为自创风格的参考（`check.py --reference <风格名>` 可将其拼入对照图）：

| 文件 | 对应预设 | 特点 |
|---|---|---|
| `assets/reference/other-templates/reading-notes.jpg` | `reading-notes` | 「读书笔记」顶栏 + 反白黑标题块 + 首字下沉 + 黑白高对比图与粗框结论，适合深度拆解与观点长文 |
| `assets/reference/other-templates/harness-notes.jpg` | `playbook` | 「Harness 笔记」顶栏 + 2×3 六宫格分步图解 + 左循环图右 20 行代码/提示词清单，适合工程方法卡 |
| `assets/reference/other-templates/grokbot-obsidian.jpg` | `system-sheet` | 大号无衬线标题 + 通栏知识图谱/流水线 + 暗色日志块 + 时间表与成本大字，适合系统说明与工具链页 |

## material 风格的对照帧

| 文件 | 内容 |
|---|---|
| `assets/reference/other-templates/material-loop.jpg` | 谷歌系框架图（t≈12s 帧）：四色线、Google Sans 标题、三张模型卡一次只亮一张、循环轨道 + 中心表盘、底部 OUTPUT / TOOLS / RULES 三联面板。`check.py` 对 `data-style="material"` 自动拼入 |

来源：@noisyb0y1 在 X 上发布的一段 25s 循环视频（经 https://x.com/heli8866/status/2128370554411585905 转发），画面自注为「community concept」。只取视觉语言：**内容是概念设定，不能当事实引用**；画面里的 Google logo 和 Gemini 四角星不要搬进新页面。同样不随开源仓库分发。

## 反例

`assets/reference/not-this-template.jpg` 是静态翻译、接近原文首页的样子，不是这套「动态文章」的版式，不要模仿。

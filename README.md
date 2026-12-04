<div align="center">

# dynamic-article · 动态文章

一个 agent skill：把论文、技术讲义或系统文档做成**一页会动的中文一页纸**，并自动判断该用「明文详解」还是「纯框架」来讲。

![License: MIT](https://img.shields.io/badge/license-MIT-3e5688)
![Python 3.8+](https://img.shields.io/badge/python-3.8%2B-3e5688)
![Dependencies: none](https://img.shields.io/badge/dependencies-none-3e5688)
![Agent skill](https://img.shields.io/badge/format-agent%20skill-2c3f66)

<table><tr>
<td align="center"><img src="docs/demo.gif" width="400" alt="明文详解形态：白底双栏中文预印本一页纸，正文高亮与图中部件按讲解步同步点亮"><br><sub><b>prose</b> · 明文详解（preprint 风格）</sub></td>
<td align="center"><img src="docs/demo-schematic.gif" width="400" alt="纯框架形态：谷歌系框架图，实体卡逐个点亮，循环轨道逐段着色，中心表盘计步"><br><sub><b>schematic</b> · 纯框架（material 风格）</sub></td>
</tr></table>

</div>

产物是一个自包含 HTML：1080×1440 的一页纸，24 秒无声循环。先调研提炼一手证据，再判定形态、选风格与版面结构，镜头固定，动的只有「正在讲的那句话」和对应的图示/代码部件，外加几路并行的局部动效。不依赖网络和外部资源，浏览器直接打开就能播放；URL 加 `?t=10&chrome=0` 可以定格任意时刻，用来截图或发帖。

*An agent skill that turns a paper into a self-contained, looping, one-page animated preprint (Chinese typesetting). The text being "narrated" and the matching figure parts light up together; every frame is reproducible via `?t=`.*

## 两种形态，自动判定

写完内容提炼卡后，agent 先判断读者要带走的是什么（规则见 `references/mode-routing.md`）：

| 形态 | 读者要带走 | 典型输入 | 默认风格 |
|---|---|---|---|
| `prose` 明文详解 | 为什么成立、证据是什么 | 论文、实验报告、论证型长文 | `preprint`：宋体密排、单一蓝色系、学术图注 |
| `schematic` 纯框架 | 有哪些部件、怎么连起来 | 架构文档、控制循环、Agent/工具链、协议 | `material`：谷歌系字形、四色线、每个实体一种语义色、一次只亮一个实体 |
| `hybrid` 混合 | 结构和论证都要讲 | Raft 这类既有状态机又有安全性论证的论文、事故复盘 | 框架主图在上，明文窄栏在下 |

审计也按形态分别检查：prose 查宋体、栏底留白、字数；schematic 查最小字号、长段落、视觉区占比，以及「一个实体一种颜色、一种颜色一个实体」。

## 它和「会动的海报」有什么不同

- **讲解步**：动手写 HTML 之前，agent 先列一张 5–7 步的讲解步表。每一步都让正文的一句话和图里对应的部件**同时**点亮，顺序跟论文的叙事走。
- **确定性渲染**：所有动效由 `window.seek(t)` 计算，不用 CSS transition，也不靠 `setTimeout`，所以同一个 `t` 总是渲染出同一帧。
- **自带验收**：`scripts/check.py` 用本机 Chrome 打开页面，审计排版和动效，截取 5 个时刻拼成一张对照图。agent 按报告修改，直到没有错误。

审计内容包括：栏底留白、图内文字重叠或越界、每一步是否同时有正文和图被点亮、任意时刻并行的动效路数、算法游标是否一次只亮一行、正文是否为宋体及字号、字数、外部资源、作者图标等。

## 安装

```bash
git clone https://github.com/parkavenue9639/dynamic-article ~/.agents/skills/dynamic-article
```

| Agent | 是否需要额外配置 | 已实测版本 |
|---|---|---|
| Codex | 不需要，自动读取 `~/.agents/skills` | codex-cli 0.172.0 |
| Grok | 不需要，自动读取 `~/.agents/skills` | grok 1.0.77 |
| OMP / lcp | 不需要，自动读取 `~/.agents/skills` | lcp 19.4.0 |
| Claude Code | `ln -s ~/.agents/skills/dynamic-article ~/.claude/skills/dynamic-article` | 2.1.335 |
| Antigravity（agy） | `ln -s ~/.agents/skills/dynamic-article ~/.gemini/antigravity/skills/dynamic-article` | agy 1.5.22 |
| WorkBuddy | `ln -s ~/.agents/skills/dynamic-article ~/.workbuddy/skills/dynamic-article` | 已配置 |
| Cursor | `ln -s ~/.agents/skills/dynamic-article ~/.cursor/skills/dynamic-article` | 已配置 |

「已实测」指在该版本里确认 agent 能发现这个 skill。完整生成流程只在 lcp 上跑通过。

运行依赖：Python 3.8+（只用标准库），以及用于验收的 Chrome 或 Chromium。路径不在默认位置时，用环境变量 `CHROME` 指定。

## 用法

直接对 agent 说就行，例如：

> 把这篇论文做成动态文章：https://arxiv.org/abs/1706.03762

> 用 paper.pdf 做一页会动的论文解读图，要能发到 X 上

> 把 Kubernetes 的控制循环做成一页动态框架图

agent 会依次调研提炼、判定形态、写讲解步表、从对应模板构建、内嵌字体和作者图标、跑验收，最后交付 HTML、对照拼图和一句形态判定理由。

也可以手动跑验收：

```bash
python3 -I scripts/check.py article.html                      # 审计 + 5 帧截图 + 拼图，输出到 _check/
python3 -I scripts/check.py article.html --reference playbook # 指定对照预设样板（或图片路径）
python3 -I scripts/check.py article.html --scale 2            # 高清截图，用来核对小字
```

## 作者图标

页眉左上角放的是**做这一页的 agent 自己的图标**。仓库预置了 Claude Code、Codex、OMP、Antigravity、Grok、WorkBuddy 六个：

<img src="docs/marks.png" width="280" alt="六个预置作者图标的页眉效果">

```bash
python3 -I scripts/mark.py detect                              # 只识别，打印依据
python3 -I scripts/mark.py apply article.html                  # 自动识别并嵌入
python3 -I scripts/mark.py apply article.html --harness codex  # 手动指定
python3 -I scripts/mark.py apply article.html --file logo.png  # 使用自己的图标
```

识别不靠模型自报。同一个 harness 里可能跑着别家的模型，比如 lcp 里跑 GPT，模型自报就容易说成 Codex。脚本按以下顺序判断：

1. 父进程链上最近的已知 harness 进程。
2. 只在当前这次工具调用里注入的环境变量。Codex 沙箱禁止 `ps`，第 1 步拿不到结果，靠的就是这一层。
3. `PATH` 最前面的 harness 目录。
4. 会话级环境变量。它们会被嵌套启动的子进程继承，所以只作兜底。

四层都认不出时，脚本以退出码 2 结束，页面保留中性印章。新增 harness 只需要往 `assets/marks/` 放一张图，再在 `marks.json` 里加一条规则。

## 目录结构

```
SKILL.md                    agent 读的主说明：流程、核心不变量与自由度、硬性规则
references/
  research-distill.md       单篇精读与多源调研提炼法、内容提炼卡、载体映射
  mode-routing.md           prose / schematic / hybrid 判定信号、判例、各形态硬指标
  style-preprint.md         prose 主风格的精确校准（颜色、字体、骨架、组件、字数预算）
  style-material.md         schematic 主风格：谷歌系设计变量、语义色规则、框架动效语法
  visual-spec.md            备选：通用视觉纪律、其他预设、自创指南与通用区段拼装
  motion-spec.md            讲解步写法、data-* / data-visual 动效声明、TIMELINE 参数
  reference-assets.md       对照素材说明（素材本身不在仓库里，见下）
assets/
  template/article.html     prose 起点：preprint 完整示例（Harness²）
  template/schematic.html   schematic / hybrid 起点：material 完整示例（Kubernetes 控制循环）
  template/base.html        备选预设与自创风格的最小底座
  fonts/                    DA Sans / DA Mono / DA Serif 字体子集、OFL 许可原文、build_fonts.py（重建子集）
  marks/                    预置作者图标 + marks.json 识别规则
scripts/
  check.py                  审计 + 截图 + 拼图（支持 --reference 按风格对照）
  audit.js                  注入页面执行的审计脚本
  mark.py                   识别 harness 并嵌入作者图标
  embed_fonts.py            把字体子集以 data URI 内嵌进页面，并按页切中文子集
  cjk_font.py               embed_fonts.py 调用的中文子集工具（需要 fontTools，缺时走 uv）
```

## 对照素材

`preprint` 版式参照的是 [@savvy_luvvvv 在 X 上发布的一段论文解读视频](https://x.com/savvy_luvvvv/status/2128176116443861428)；`material` 版式参照的是 @noisyb0y1 的一段概念框架图视频（[转发帖](https://x.com/heli8866/status/2128370554411585905)，画面自注为 community concept）。原视频、从中截取的参考帧和局部裁切都是原作者的作品，**不收录在本仓库**；只借鉴视觉语言，不搬运内容、logo 或图标。

skill 在没有这些素材时也能完整使用：规格文档和模板已经包含全部数值，`check.py` 找不到参考帧时会自动跳过这一格。如果想要逐帧对照，可以自行从原帖获取素材，放进 `assets/reference/`，文件命名见 `references/reference-assets.md`。这个目录已被 `.gitignore` 排除。

## 商标声明

`assets/marks/` 中的图标分别是 Anthropic（Claude Code）、OpenAI（Codex）、oh-my-pi（OMP）、Google（Antigravity）、xAI（Grok）、Tencent（WorkBuddy）的商标或产品图标，权利归各自所有者。这里只用来标明「这一页是哪个 agent 做的」，不表示与这些公司存在任何关联或获得其认可。这些图标**不在 MIT 许可范围内**。各图标的来源记录在 `marks.json` 中。

## 字体

页面只用 SIL Open Font License 1.1 字体的子集，以 data URI 内嵌，页面里一律用中性名字引用（字体内部的 name 表也已改名），不使用原字体的名称：

| 页面里的名字 | 来源 | 子集 | 许可 |
|---|---|---|---|
| `DA Sans`（正体 + 斜体） | [Google Sans Flex](https://github.com/googlefonts/googlesans-flex) | Latin、常用标点、希腊字母；保留字重与光学尺寸轴，斜体固定 slnt -10 | [OFL](assets/fonts/OFL-GoogleSansFlex.txt) |
| `DA Mono` | [Google Sans Code](https://github.com/googlefonts/googlesans-code) | Latin 与常用标点，保留字重轴 | [OFL](assets/fonts/OFL-GoogleSansCode.txt) |
| `DA Serif`（正体 + 斜体） | [STIX Two Text](https://github.com/stipub/stixfonts) | Latin、希腊字母、数学运算符，保留字重轴 | [OFL](assets/fonts/OFL-STIXTwo.txt) |
| `DA Sans SC` | [Noto Sans SC](https://github.com/notofonts/noto-cjk) | 出图时按页只切用到的汉字（不随仓库分发；源字体首次使用时从 google/fonts 下载并缓存） | OFL |

子集化与改名属于 OFL 允许的修改；Noto Sans SC 的保留字体名「Source」、STIX 的保留字体名均未使用。重建子集见 `assets/fonts/build_fonts.py`。「Google」「Google Sans」等是 Google LLC 的商标，「STIX」是 IEEE 的商标，本项目与它们无关联。

## 许可

除上述商标图标和字体（各自许可）外，代码与文档以 [MIT](LICENSE) 许可发布。

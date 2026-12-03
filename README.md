<div align="center">

# dynamic-article · 动态文章

一个 agent skill：把一篇论文或技术讲义做成**一页会动的中文预印本**。

![License: MIT](https://img.shields.io/badge/license-MIT-3e5688)
![Python 3.8+](https://img.shields.io/badge/python-3.8%2B-3e5688)
![Dependencies: none](https://img.shields.io/badge/dependencies-none-3e5688)
![Agent skill](https://img.shields.io/badge/format-agent%20skill-2c3f66)

<img src="docs/demo.gif" width="720" alt="动态文章示例：白底双栏中文预印本一页纸，正文高亮与图中部件按讲解步同步点亮，24 秒循环">

</div>

产物是一个自包含 HTML：1080×1440 的一页纸，24 秒无声循环。先调研提炼一手证据，再根据内容选择或自创风格与版面结构（不再局限于单一预印本模板），镜头固定，动的只有「正在讲的那句话」和对应的图示/代码部件，外加几路并行的局部动效。不依赖网络和外部资源，浏览器直接打开就能播放；URL 加 `?t=10&chrome=0` 可以定格任意时刻，用来截图或发帖。

*An agent skill that turns a paper into a self-contained, looping, one-page animated preprint (Chinese typesetting). The text being "narrated" and the matching figure parts light up together; every frame is reproducible via `?t=`.*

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

agent 会依次读论文、压成一页的固定栏位、写讲解步表、套用模板、嵌入作者图标、跑验收，最后交付 HTML 和一张对照拼图。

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
  visual-spec.md            通用视觉纪律、5 套预设风格、自创指南与通用区段拼装
  motion-spec.md            讲解步写法、data-* / data-visual 动效声明、TIMELINE 参数
  reference-assets.md       对照素材说明（素材本身不在仓库里，见下）
assets/
  template/base.html        风格解耦的通用最小底座（推荐起点）
  template/article.html     preprint 风格完整示例（Harness²）
  marks/                    预置作者图标 + marks.json 识别规则
scripts/
  check.py                  审计 + 截图 + 拼图（支持 --reference 按风格对照）
  audit.js                  注入页面执行的审计脚本
  mark.py                   识别 harness 并嵌入作者图标
```

## 对照素材

这套版式参照的是 [@savvy_luvvvv 在 X 上发布的一段论文解读视频](https://x.com/savvy_luvvvv/status/2128176116443861428)。原视频、从中截取的参考帧和局部裁切都是原作者的作品，**不收录在本仓库**。

skill 在没有这些素材时也能完整使用：规格文档和模板已经包含全部数值，`check.py` 找不到参考帧时会自动跳过这一格。如果想要逐帧对照，可以自行从原帖获取素材，放进 `assets/reference/`，文件命名见 `references/reference-assets.md`。这个目录已被 `.gitignore` 排除。

## 商标声明

`assets/marks/` 中的图标分别是 Anthropic（Claude Code）、OpenAI（Codex）、oh-my-pi（OMP）、Google（Antigravity）、xAI（Grok）、Tencent（WorkBuddy）的商标或产品图标，权利归各自所有者。这里只用来标明「这一页是哪个 agent 做的」，不表示与这些公司存在任何关联或获得其认可。这些图标**不在 MIT 许可范围内**。各图标的来源记录在 `marks.json` 中。

## 许可

除上述商标图标外，代码与文档以 [MIT](LICENSE) 许可发布。

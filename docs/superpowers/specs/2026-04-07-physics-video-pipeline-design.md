# 中国高中物理人教版解题范式视频系列 — 系统设计文档

**日期：** 2026-04-07  
**项目：** 中国高中物理人教版解题范式视频系列  
**作者：** AI 辅助设计（Claude Code）

---

## 1. 项目概述

制作中国高中物理（人教版）习题讲解系列短视频，成为教育视频博主。通过 Claude Code 驱动的全自动流水线实现高质量批量生产，每个阶段解耦、独立可重跑、人工可干预。

**目标平台：** B站（主）、抖音、小红书、YouTube  
**视频格式：** 短视频 3-8 分钟，每集讲解一道题  
**课程范围：** 人教版必修1起，按教材章节顺序推进  
**配音：** AI TTS 全自动（edge-tts，zh-CN-XiaoxiaoNeural）  
**动画：** Manim（Python），物理类动画  

---

## 2. 系统架构

### 核心原则

- **每阶段独立：** 每个 Pipeline 步骤是独立的 CLI 命令，可单独执行和重跑
- **文件即状态：** 所有中间产物保存为文件，人工随时可查看、编辑、重跑
- **人工干预点：** 每个阶段完成后暂停，等待确认后才进入下一阶段
- **全自动批量模式：** 支持 `--auto-approve` 标志跳过干预点实现全自动

### Pipeline 流水线（10 阶段）

```
资料抓取 → 习题评选 → 题库录入 → 文案生成 → 文案编辑 → Manim代码生成 → 动画渲染 → TTS配音 → 视频合成 → 多平台发布
  (1)         (2)         (3)         (4)         (5)           (6)             (7)        (8)       (9)          (10)
```

| 阶段 | 命令 | 输入 | 输出文件 | 人工干预点 | 状态 |
|------|------|------|----------|-----------|------|
| 1. 资料抓取 | `physics scrape` | 来源配置（URL/PDF路径） | `raw/`下的原始题目文件 | 配置抓取来源 | ✅ 已完成 |
| 2. 习题评选 | `physics curate` | `raw/` 原始题目 | `candidates.yaml`（候选列表+评分+理由） | 审核 Claude 评选结果，决定入库哪些 | ✅ 已完成 |
| 3. 题库录入 | `physics new-problem` | `candidates.yaml` 选中项 | `problem.yaml` | 确认元数据、补充解题步骤 | ✅ 已完成 |
| 4. 文案生成 | `physics gen-script` | `problem.yaml` | `script.md` | 审核初稿 | 🔲 Plan 3 |
| 5. 文案编辑 | `physics edit-script` | `script.md` | `script.md`（更新） | Claude 终端输出 before/after diff，确认后覆盖 | 🔲 Plan 3 |
| 6. Manim代码生成 | `physics gen-manim` | `script.md` | `animation.py` | 审核/调整动画逻辑 | 🔲 Plan 3 |
| 7. 动画渲染 | `physics render` | `animation.py` | `animation.mp4` | 预览画面效果 | 🔲 Plan 3 |
| 8. TTS配音 | `physics gen-voice` | `script.md` | `voice.mp3` + `voice.srt` | 试听音频 | 🔲 Plan 3 |
| 9. 视频合成 | `physics compose` | `animation.mp4` + `voice.mp3` | `final.mp4` | 最终预览 | 🔲 Plan 3 |
| 10. 多平台发布 | `physics publish` | `final.mp4` + metadata | `publish_log.yaml` | 确认发布 | 🔲 Plan 4 |

**全流程批量命令：**
```bash
physics pipeline --batch 必修1/第一章-运动学 [--auto-approve]
```

---

## 3. 目录结构

```
中国高中物理人教版解题范式/
├── .claude/
│   ├── settings.json          # Claude Code hooks 配置
│   ├── skills/
│   │   └── math-to-manim/     # 安装自 mcp.directory 的现成 Skill
│   └── CLAUDE.md              # 项目记忆：物理知识库、解题范式、风格规范
├── resources/                 # 原始参考资料（PDF教材、本地题目）
│   ├── 人教版必修1.pdf
│   └── exercises/             # 手动整理的补充题目
├── raw/                       # 抓取的原始题目（JSON，不进Git内容）
│   └── 第一章-运动学/
│       └── 0023.json
├── candidates/                # Claude评选候选列表（版本控制）
│   └── 必修1-第一章-candidates.yaml
├── sources.yaml               # 抓取来源配置
├── problems/                  # 题库（YAML，版本控制）
│   └── 必修1/
│       ├── 第一章-运动学/
│       │   ├── 001-匀加速直线运动.yaml
│       │   └── 002-自由落体.yaml
│       └── 第二章-力学基础/
├── output/                    # 生产产物（MP4/MP3 不进 Git）
│   └── 001/
│       ├── script.md          # 解说文稿
│       ├── animation.py       # Manim 动画代码
│       ├── animation.mp4      # 渲染后动画
│       ├── voice.mp3          # TTS 配音
│       ├── voice.srt          # 字幕文件
│       └── final.mp4          # 最终成品
├── templates/
│   ├── problem.yaml.template  # 题目 YAML 模板
│   ├── script.md.template     # 文案结构模板
│   └── manim_base.py          # Manim 场景基类（统一风格）
├── scripts/                   # CLI 入口脚本（physics 命令，基于 Typer 框架）
├── docs/
│   └── superpowers/specs/     # 设计文档
├── .gitignore
└── README.md
```

---

## 4. 资料抓取与习题评选

### 抓取来源配置（sources.yaml）

```yaml
sources:
  - id: renjiaoban_pdf
    type: pdf
    path: "resources/人教版必修1.pdf"
    chapters: ["第一章", "第二章"]

  - id: gaokao_web
    type: web
    url: "https://www.jyeoo.com/physics"   # 示例，实现时按实际可用源配置
    selectors:
      problem: ".question-content"
      answer: ".answer-content"
    chapter_filter: "运动学"

  - id: local_exercises
    type: directory
    path: "resources/exercises/"
    format: markdown   # 手动整理的题目文件
```

### 原始题目格式（raw/章节/题目编号.json）

```json
{
  "source_id": "renjiaoban_pdf",
  "source_ref": "P23",
  "raw_text": "一辆汽车从静止开始以2m/s²的加速度...",
  "chapter": "第一章 运动学",
  "scraped_at": "2026-04-07T10:00:00"
}
```

### 候选评选结果（candidates.yaml）

```yaml
# 由 physics curate 生成，人工审核后勾选 selected: true 入库
candidates:
  - raw_ref: "raw/第一章/0023.json"
    topic: "匀加速直线运动追及问题"
    paradigm_value: high        # Claude 评分：high/medium/low
    reason: "经典追及模型，覆盖位移相等条件，高考高频考点，解题步骤典型"
    difficulty: 3
    selected: false             # 人工审核后改为 true
    notes: ""

  - raw_ref: "raw/第一章/0031.json"
    topic: "自由落体计算"
    paradigm_value: medium
    reason: "公式直接代入，缺乏解题范式展示价值，建议与其他题合并"
    difficulty: 2
    selected: false
    notes: ""
```

### Claude 评选标准（注入 CLAUDE.md）

评选时 Claude 按以下维度打分：
1. **范式价值**：题目是否体现典型解题套路，可迁移到同类题
2. **知识覆盖**：是否覆盖该章节核心公式和概念
3. **难度适中**：3-4星难度最适合讲解（太简单无价值，太难观众流失）
4. **视觉潜力**：能否用 Manim 做出有吸引力的动画（有过程、有对比、有变化）
5. **去重**：与已入库题目是否重复

### 抓取工具

| 来源类型 | 工具 | 说明 |
|---------|------|------|
| PDF 教材 | `pdfplumber` | 提取中文文本，保留公式位置 |
| 扫描版 PDF | `PaddleOCR` | OCR 识别，支持数学公式 |
| 网页题库 | `playwright` + `BeautifulSoup` | 动态页面抓取 |
| 本地 Markdown | 内置解析 | 手动整理的题目直接读取 |

---

## 5. 数据模型

### problem.yaml 题目文件

```yaml
id: "必修1-001"
chapter: "第一章 运动学"
topic: "匀加速直线运动 — 追及问题"
difficulty: 3          # 1-5 星
textbook_ref: "人教版必修1 P23 例题3"
problem_text: |
  一辆汽车从静止开始以 2 m/s² 的加速度加速...
solution_steps:
  - step: "设未知量"
    content: "设追及时间为 t..."
  - step: "建立方程"
    content: "位移相等：s₁ = s₂..."
  - step: "求解"
    content: "t = 10s，此时位移 s = 100m"
key_formula: ["s = v₀t + ½at²", "v = v₀ + at"]
key_points: ["追及问题", "位移相等条件"]
status: pending        # pending/scripted/edited/animated/rendered/voiced/composed/published
created_at: "2026-04-07"
published_at: null
bilibili_bvid: null
```

### script.md 文案结构

```markdown
---
problem_id: 必修1-001
tts_speed: 1.0
---

## 开场（0-10s）
[停顿0.5s]今天我们来看一道经典的追及问题。[停顿0.3s]

## 审题（10-60s）
题目是这样的：[停顿0.5s]...

## 解题过程（60-300s）
### 第一步：设未知量
...

## 总结（300-360s）
[停顿0.5s]记住这道题的核心：[强调]追及问题的关键是位移相等[/强调]。
```

---

## 5. 工具栈

| 阶段 | 工具 | 版本/说明 | 安装 |
|------|------|-----------|------|
| PDF文本提取 | pdfplumber | 最新版 | `pip install pdfplumber` |
| 扫描PDF OCR | PaddleOCR | 最新版 | `pip install paddleocr` |
| 网页抓取 | playwright + BeautifulSoup | 最新版 | `pip install playwright bs4` |
| 文案生成/编辑 | Claude Code + CLAUDE.md | — | 内置 |
| Manim代码生成 | math-to-manim Skill | mcp.directory | `.claude/skills/` |
| 动画渲染 | Manim Community | v0.18+ | `pip install manim` |
| 物理模拟 | manim-physics | 最新版 | `pip install manim-physics` |
| TTS配音 | edge-tts | 最新版 | `pip install edge-tts` |
| TTS声音 | zh-CN-XiaoxiaoNeural | 微软神经网络，免费 | edge-tts 内置 |
| 视频合成 | ffmpeg | 7.x | `winget install ffmpeg` |
| CLI 框架 | Typer | 最新版 | `pip install typer` |
| 多平台发布 | social-auto-upload | 最新版 | `pip install playwright` |
| B站备用 | biliup | 1.1.27+ | `pip install biliup` |
| 版本控制 | Git + GitHub | SSH 认证 | 已配置 |

---

## 6. Claude Code 配置

### CLAUDE.md 内容规划

```markdown
# 项目上下文

## 物理知识体系
- 当前阶段：人教版必修1
- 章节：第一章 运动学 > 第二章 力学基础 > ...

## 解题范式
每道题的文案必须包含：
1. 开场（抓住观众注意力，10s内）
2. 审题（读题、圈关键词）
3. 解题（分步骤，每步说清楚为什么）
4. 验算/总结（强调解题套路）

## Manim 风格规范
- 背景色：深蓝 #1a1a2e
- 主色：白色文字 + 金色公式高亮
- 动画时序必须与 script.md 中的停顿标记对齐
- 所有公式用 LaTeX 渲染

## TTS 标记规范
- [停顿Xs]：在此插入 X 秒静音
- [强调]...[/强调]：对应 Manim 高亮动画
- [停顿0.3s] 用于逗号节奏，[停顿0.5s] 用于句子边界
```

### settings.json Hooks

```json
{
  "hooks": {
    "PostToolUse": [
      {
        "matcher": "Write",
        "hooks": [{
          "type": "command",
          "command": "python scripts/update_status.py"
        }]
      }
    ],
    "PreToolUse": [
      {
        "matcher": "Bash",
        "hooks": [{
          "type": "command",
          "command": "python scripts/pre_render_check.py"
        }]
      }
    ]
  }
}
```

---

## 7. Git 策略

- **远端：** GitHub（SSH，账号 xhzyh23333@gmail.com）
- **追踪：** `problems/`（YAML）、`scripts/`（CLI）、`templates/`、`.claude/`、`output/*/script.md`、`output/*/animation.py`
- **忽略：** `output/*/*.mp4`、`output/*/*.mp3`（大文件）、`raw/`（抓取中间产物）、`.superpowers/`
- **额外追踪：** `output/*/*.srt`（字幕纯文本）、`candidates/`（评选结果）、`sources.yaml`
- **提交规范：** `feat(001): 添加匀加速直线运动追及题` / `render(001): 完成动画渲染`

---

## 8. 内容规划（必修1 第一章）

| 编号 | 题型 | 关键知识点 |
|------|------|-----------|
| 001 | 匀速直线运动图像分析 | v-t图、s-t图 |
| 002 | 匀加速直线运动求解 | 基本公式 |
| 003 | 自由落体 | g=10m/s² |
| 004 | 追及问题 | 位移相等条件 |
| 005 | 刹车问题 | 速度为零后不再运动 |

---

## 9. 成功标准

- [ ] 一道题从录入到成品视频 < 30 分钟（含人工审核时间）
- [ ] 每个阶段可单独重跑，不影响其他阶段产物
- [ ] Manim 动画与 TTS 音频时序对齐误差 < 0.5s
- [ ] 视频发布后 B站质量评分 > 80
- [ ] 必修1第一章 10 集视频完整生产

---

*本文档由 Claude Code 辅助生成，经用户审核确认后作为实现计划的输入。*

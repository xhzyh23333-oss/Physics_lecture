# 中国高中物理人教版解题范式视频系列

通过 Claude Code 驱动的全自动流水线，制作高中物理（人教版）习题讲解短视频（3-8分钟/集）。每集讲解一道经典题目，从题库录入到成品视频全程自动化。

**目标平台：** B站、抖音、小红书、YouTube

## 安装

```bash
python -m venv .venv
.venv/Scripts/activate          # Windows
pip install -r requirements.txt
pip install edge-tts            # TTS 配音
# 可选：pip install manim       # Manim 动画渲染
# 可选：winget install ffmpeg   # 视频合成
```

## 快速开始：生产一集视频

```bash
# 1. 抓取习题（从 resources/exercises/ 目录）
python scripts/physics.py scrape

# 2. Claude 评选候选题（需要 ANTHROPIC_API_KEY）
python scripts/physics.py curate --chapter "第一章 运动学"

# 3. 审核 candidates/ 目录，将 selected: true 的题目录入题库
python scripts/physics.py new-problem --id 必修1-001 --from-candidate candidates/第一章-运动学-candidates.yaml

# 4-9. 生产阶段（一键执行 4→9 全阶段）
python scripts/physics.py pipeline --problem-id 必修1-001 --api-key $ANTHROPIC_API_KEY

# 或逐步执行：
python scripts/physics.py gen-script --id 必修1-001 --api-key $ANTHROPIC_API_KEY
python scripts/physics.py edit-script --id 必修1-001 --api-key $ANTHROPIC_API_KEY
python scripts/physics.py gen-manim --id 必修1-001 --api-key $ANTHROPIC_API_KEY
python scripts/physics.py render --id 必修1-001
python scripts/physics.py gen-voice --id 必修1-001
python scripts/physics.py compose --id 必修1-001
```

## Pipeline 流水线

| # | 命令 | 输入 | 输出 | 状态 |
|---|------|------|------|------|
| 1 | `physics scrape` | sources.yaml 配置 | `raw/*.json` | ✅ |
| 2 | `physics curate` | `raw/` 原始题目 | `candidates.yaml` | ✅ |
| 3 | `physics new-problem` | `candidates.yaml` | `problems/**/*.yaml` | ✅ |
| 4 | `physics gen-script` | `problem.yaml` | `output/<id>/script.md` | ✅ |
| 5 | `physics edit-script` | `script.md` | `script.md`（润色） | ✅ |
| 6 | `physics gen-manim` | `script.md` | `output/<id>/animation.py` | ✅ |
| 7 | `physics render` | `animation.py` | `output/<id>/animation.mp4` | ✅ |
| 8 | `physics gen-voice` | `script.md` | `output/<id>/voice.mp3 + .srt` | ✅ |
| 9 | `physics compose` | `animation.mp4` + `voice.mp3` | `output/<id>/final.mp4` | ✅ |
| 10 | `physics publish` | `final.mp4` + metadata | 发布日志 | 🔲 |

## 目录结构

```
├── problems/          # 题库 YAML（版本控制）
├── output/<id>/       # 生产产物（MP4/MP3 不进 Git）
│   ├── script.md      # 解说文稿
│   ├── animation.py   # Manim 动画代码
│   ├── voice.mp3      # TTS 配音
│   ├── voice.srt      # 字幕
│   └── final.mp4      # 成品视频
├── candidates/        # Claude 评选结果（版本控制）
├── raw/               # 抓取原始数据（不进 Git）
├── resources/         # 参考资料（PDF 教材等）
├── scripts/
│   ├── physics.py     # CLI 入口
│   ├── commands/      # 各阶段命令实现
│   └── lib/           # 核心库模块
└── sources.yaml       # 抓取来源配置
```

## 配置

**ANTHROPIC_API_KEY：** 阶段 2、4、5、6 需要 Claude API。

```bash
export ANTHROPIC_API_KEY=sk-ant-...   # Linux/Mac
set ANTHROPIC_API_KEY=sk-ant-...      # Windows CMD
```

**sources.yaml：** 配置抓取来源。目前支持本地 Markdown 目录、PDF 教材、网页题库（需开启）。

## 开发

```bash
# 运行测试
.venv/Scripts/python.exe -m pytest tests/ -v

# 当前测试数：67 个，全部通过
```

## 设计文档

- [系统设计](docs/superpowers/specs/2026-04-07-physics-video-pipeline-design.md)
- [Plan 1：项目基础](docs/superpowers/plans/2026-04-07-plan1-foundation.md)
- [Plan 2：抓取评选录入](docs/superpowers/plans/2026-04-09-plan2-scrape-curate.md)（✅ 已完成）
- [Plan 3：文案生成到视频合成](docs/superpowers/plans/2026-04-11-plan3-content-production.md)（✅ 已完成）

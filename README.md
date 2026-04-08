# 中国高中物理人教版解题范式视频系列

通过 Claude Code 驱动的全自动流水线，制作高中物理（人教版）习题讲解短视频。

## 快速开始

```bash
# 安装依赖
python -m venv .venv && .venv/Scripts/activate
pip install -r requirements.txt

# 查看所有命令
python scripts/physics.py --help
```

## Pipeline 阶段

| # | 命令 | 说明 |
|---|------|------|
| 1 | `physics scrape` | 从来源抓取习题到 raw/ |
| 2 | `physics curate` | Claude 评选候选题目 |
| 3 | `physics new-problem` | 正式录入题库 |
| 4 | `physics gen-script` | 生成解说文稿 |
| 5 | `physics edit-script` | Claude 润色文稿 |
| 6 | `physics gen-manim` | 生成 Manim 动画代码 |
| 7 | `physics render` | 渲染动画 |
| 8 | `physics gen-voice` | TTS 配音 |
| 9 | `physics compose` | 合成最终视频 |
| 10 | `physics publish` | 发布到平台 |

## 全流程批量执行

```bash
python scripts/physics.py pipeline --batch 必修1/第一章-运动学
```

## 设计文档

- [系统设计](docs/superpowers/specs/2026-04-07-physics-video-pipeline-design.md)
- [实现计划 Plan 1](docs/superpowers/plans/2026-04-07-plan1-foundation.md)

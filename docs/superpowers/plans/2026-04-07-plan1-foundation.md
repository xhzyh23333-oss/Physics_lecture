# 项目架构基础 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 搭建中国高中物理视频系列生产系统的完整骨架：Git仓库、目录结构、Python CLI框架（10个命令存根）、CLAUDE.md物理知识库、Hooks配置、Manim基础模板、题目模板。

**Architecture:** 基于 Typer 的 Python CLI 工具 `physics`，每个 Pipeline 阶段对应一个子命令。所有配置文件（CLAUDE.md、settings.json、sources.yaml）在本阶段写入完整内容，作为后续 Plan 2/3 的基础。

**Tech Stack:** Python 3.11+, Typer, PyYAML, Git/GitHub (SSH), Manim Community, edge-tts, ffmpeg

---

## 文件结构

```
中国高中物理人教版解题范式/
├── .claude/
│   ├── CLAUDE.md                          # 物理知识库 + 风格规范（本计划写入）
│   ├── settings.json                      # Hooks 配置（本计划写入）
│   └── skills/
│       └── math-to-manim/                 # 从 mcp.directory 安装（本计划）
├── scripts/
│   ├── physics.py                         # CLI 主入口（Typer）（本计划）
│   ├── commands/
│   │   ├── __init__.py
│   │   ├── scrape.py                      # physics scrape 存根
│   │   ├── curate.py                      # physics curate 存根
│   │   ├── new_problem.py                 # physics new-problem 存根
│   │   ├── gen_script.py                  # physics gen-script 存根
│   │   ├── edit_script.py                 # physics edit-script 存根
│   │   ├── gen_manim.py                   # physics gen-manim 存根
│   │   ├── render.py                      # physics render 存根
│   │   ├── gen_voice.py                   # physics gen-voice 存根
│   │   ├── compose.py                     # physics compose 存根
│   │   └── publish.py                     # physics publish 存根
│   ├── hooks/
│   │   ├── update_status.py               # PostToolUse hook（本计划）
│   │   └── pre_render_check.py            # PreToolUse hook（本计划）
│   └── pipeline.py                        # physics pipeline 批量编排（本计划）
├── templates/
│   ├── problem.yaml.template              # 题目 YAML 模板（本计划）
│   ├── script.md.template                 # 文案结构模板（本计划）
│   └── manim_base.py                      # Manim 场景基类（本计划）
├── problems/                              # 题库（空目录 + .gitkeep）
│   └── 必修1/第一章-运动学/.gitkeep
├── output/                                # 生产产物（空目录 + .gitkeep）
│   └── .gitkeep
├── raw/                                   # 抓取中间产物（空目录 + .gitkeep，不进Git内容）
│   └── .gitkeep
├── candidates/                            # 评选候选列表（版本控制）
│   └── .gitkeep
├── resources/                             # 原始参考资料
│   └── .gitkeep
├── tests/
│   └── test_cli.py                        # CLI 命令测试（本计划）
├── sources.yaml                           # 抓取来源配置（本计划）
├── pyproject.toml                         # Python 项目配置（本计划）
├── requirements.txt                       # 依赖清单（本计划）
├── .gitignore                             # Git 忽略规则（本计划）
└── README.md                              # 项目说明（本计划）
```

---

## Task 1: Git 初始化与 GitHub 远端配置

**Files:**
- Create: `.gitignore`

- [ ] **Step 1: 初始化 Git 仓库**

```bash
cd "d:/中国高中物理人教版解题范式"
git init
git config user.email "xhzyh23333@gmail.com"
git config user.name "xhzyh23333"
```

Expected: `Initialized empty Git repository in .../中国高中物理人教版解题范式/.git/`

- [ ] **Step 2: 创建 .gitignore**

创建文件 `.gitignore`：

```gitignore
# 大文件（视频/音频）
output/**/*.mp4
output/**/*.mp3

# 抓取中间产物
raw/

# Python
__pycache__/
*.py[cod]
.venv/
*.egg-info/
dist/

# 工具缓存
.superpowers/
.manim_cache/
media/

# 环境变量
.env
*.local

# 系统文件
.DS_Store
Thumbs.db
```

- [ ] **Step 3: 在 GitHub 创建远端仓库**

去 https://github.com/new 创建名为 `chinese-physics-video-pipeline` 的仓库（Public 或 Private 均可），不要勾选 "Initialize with README"。

- [ ] **Step 4: 配置 SSH 远端并推送**

```bash
git remote add origin git@github.com:xhzyh23333/chinese-physics-video-pipeline.git
```

（将 `xhzyh23333` 替换为你的 GitHub 用户名，仓库名与第3步一致）

- [ ] **Step 5: 初始提交**

```bash
git add .gitignore
git commit -m "chore: init repository with gitignore"
git branch -M main
git push -u origin main
```

Expected: `Branch 'main' set up to track remote branch 'main' from 'origin'.`

---

## Task 2: Python 项目配置

**Files:**
- Create: `pyproject.toml`
- Create: `requirements.txt`

- [ ] **Step 1: 创建 pyproject.toml**

```toml
[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.backends.legacy:build"

[project]
name = "physics-video-pipeline"
version = "0.1.0"
description = "中国高中物理人教版解题范式视频生产流水线"
requires-python = ">=3.11"
dependencies = [
    "typer>=0.12",
    "pyyaml>=6.0",
    "rich>=13.0",
    "pdfplumber>=0.11",
    "playwright>=1.44",
    "beautifulsoup4>=4.12",
    "edge-tts>=6.1",
    "manim>=0.18",
    "manim-physics>=0.4",
    "pytest>=8.0",
]

[project.scripts]
physics = "scripts.physics:app"

[tool.pytest.ini_options]
testpaths = ["tests"]
```

- [ ] **Step 2: 创建 requirements.txt**

```
typer>=0.12
pyyaml>=6.0
rich>=13.0
pdfplumber>=0.11
playwright>=1.44
beautifulsoup4>=4.12
edge-tts>=6.1
manim>=0.18
manim-physics>=0.4
pytest>=8.0
paddleocr>=2.8
```

- [ ] **Step 3: 创建虚拟环境并安装基础依赖**

```bash
cd "d:/中国高中物理人教版解题范式"
python -m venv .venv
.venv/Scripts/activate
pip install typer pyyaml rich pytest
```

Expected: `Successfully installed typer-x.x.x ...`

- [ ] **Step 4: 提交**

```bash
git add pyproject.toml requirements.txt
git commit -m "chore: add Python project configuration"
```

---

## Task 3: 目录结构与占位文件

**Files:**
- Create: 多个 `.gitkeep` 文件

- [ ] **Step 1: 创建所有目录和占位文件**

```bash
cd "d:/中国高中物理人教版解题范式"

mkdir -p scripts/commands scripts/hooks
mkdir -p templates
mkdir -p "problems/必修1/第一章-运动学"
mkdir -p output raw candidates resources tests
mkdir -p .claude/skills

# 创建 .gitkeep（让空目录进入 Git）
echo "" > "problems/必修1/第一章-运动学/.gitkeep"
echo "" > output/.gitkeep
echo "" > candidates/.gitkeep
echo "" > resources/.gitkeep
```

- [ ] **Step 2: 提交**

```bash
git add problems/ output/.gitkeep candidates/.gitkeep resources/.gitkeep
git commit -m "chore: scaffold directory structure"
```

---

## Task 4: CLI 主入口与命令存根

**Files:**
- Create: `scripts/__init__.py`
- Create: `scripts/physics.py`
- Create: `scripts/commands/__init__.py`
- Create: `scripts/commands/scrape.py`
- Create: `scripts/commands/curate.py`
- Create: `scripts/commands/new_problem.py`
- Create: `scripts/commands/gen_script.py`
- Create: `scripts/commands/edit_script.py`
- Create: `scripts/commands/gen_manim.py`
- Create: `scripts/commands/render.py`
- Create: `scripts/commands/gen_voice.py`
- Create: `scripts/commands/compose.py`
- Create: `scripts/commands/publish.py`
- Create: `scripts/pipeline.py`
- Test: `tests/test_cli.py`

- [ ] **Step 1: 写测试（先失败）**

创建 `tests/__init__.py`（空文件），然后创建 `tests/test_cli.py`：

```python
from typer.testing import CliRunner
from scripts.physics import app

runner = CliRunner()


def test_cli_help():
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "physics" in result.output


def test_scrape_stub():
    result = runner.invoke(app, ["scrape", "--help"])
    assert result.exit_code == 0


def test_curate_stub():
    result = runner.invoke(app, ["curate", "--help"])
    assert result.exit_code == 0


def test_new_problem_stub():
    result = runner.invoke(app, ["new-problem", "--help"])
    assert result.exit_code == 0


def test_gen_script_stub():
    result = runner.invoke(app, ["gen-script", "--help"])
    assert result.exit_code == 0


def test_edit_script_stub():
    result = runner.invoke(app, ["edit-script", "--help"])
    assert result.exit_code == 0


def test_gen_manim_stub():
    result = runner.invoke(app, ["gen-manim", "--help"])
    assert result.exit_code == 0


def test_render_stub():
    result = runner.invoke(app, ["render", "--help"])
    assert result.exit_code == 0


def test_gen_voice_stub():
    result = runner.invoke(app, ["gen-voice", "--help"])
    assert result.exit_code == 0


def test_compose_stub():
    result = runner.invoke(app, ["compose", "--help"])
    assert result.exit_code == 0


def test_publish_stub():
    result = runner.invoke(app, ["publish", "--help"])
    assert result.exit_code == 0


def test_pipeline_stub():
    result = runner.invoke(app, ["pipeline", "--help"])
    assert result.exit_code == 0
```

- [ ] **Step 2: 运行测试，确认失败**

```bash
cd "d:/中国高中物理人教版解题范式"
.venv/Scripts/activate
pytest tests/test_cli.py -v
```

Expected: `ModuleNotFoundError: No module named 'scripts'`

- [ ] **Step 3: 创建 scripts/__init__.py**

空文件：`scripts/__init__.py`

- [ ] **Step 4: 创建每个命令存根**

创建 `scripts/commands/__init__.py`（空文件）。

创建 `scripts/commands/scrape.py`：
```python
import typer

app = typer.Typer()


@app.command()
def scrape(
    chapter: str = typer.Option("", help="章节，如 '必修1/第一章-运动学'"),
    source: str = typer.Option("all", help="抓取来源 ID，或 'all'"),
):
    """从配置的来源抓取物理习题到 raw/ 目录。"""
    typer.echo(f"[scrape] 暂未实现 — chapter={chapter}, source={source}")
    raise typer.Exit(code=0)
```

创建 `scripts/commands/curate.py`：
```python
import typer

app = typer.Typer()


@app.command()
def curate(
    chapter: str = typer.Argument(..., help="章节，如 '必修1/第一章-运动学'"),
    auto_approve: bool = typer.Option(False, "--auto-approve", help="跳过人工确认"),
):
    """Claude 评选 raw/ 中的习题，输出 candidates.yaml。"""
    typer.echo(f"[curate] 暂未实现 — chapter={chapter}")
    raise typer.Exit(code=0)
```

创建 `scripts/commands/new_problem.py`：
```python
import typer

app = typer.Typer()


@app.command()
def new_problem(
    problem_id: str = typer.Argument(..., help="题目 ID，如 '必修1-001'"),
    from_candidate: str = typer.Option("", help="从 candidates.yaml 的条目导入"),
):
    """将题目正式录入题库，生成 problem.yaml。"""
    typer.echo(f"[new-problem] 暂未实现 — id={problem_id}")
    raise typer.Exit(code=0)
```

创建 `scripts/commands/gen_script.py`：
```python
import typer

app = typer.Typer()


@app.command()
def gen_script(
    problem_id: str = typer.Argument(..., help="题目 ID，如 '必修1-001'"),
    auto_approve: bool = typer.Option(False, "--auto-approve"),
):
    """根据 problem.yaml 生成解说文稿 script.md。"""
    typer.echo(f"[gen-script] 暂未实现 — id={problem_id}")
    raise typer.Exit(code=0)
```

创建 `scripts/commands/edit_script.py`：
```python
import typer

app = typer.Typer()


@app.command()
def edit_script(
    problem_id: str = typer.Argument(..., help="题目 ID"),
    auto_approve: bool = typer.Option(False, "--auto-approve"),
):
    """Claude 润色文稿，输出 before/after diff 供人工确认。"""
    typer.echo(f"[edit-script] 暂未实现 — id={problem_id}")
    raise typer.Exit(code=0)
```

创建 `scripts/commands/gen_manim.py`：
```python
import typer

app = typer.Typer()


@app.command()
def gen_manim(
    problem_id: str = typer.Argument(..., help="题目 ID"),
    auto_approve: bool = typer.Option(False, "--auto-approve"),
):
    """根据 script.md 生成 Manim 动画代码 animation.py。"""
    typer.echo(f"[gen-manim] 暂未实现 — id={problem_id}")
    raise typer.Exit(code=0)
```

创建 `scripts/commands/render.py`：
```python
import typer

app = typer.Typer()


@app.command()
def render(
    problem_id: str = typer.Argument(..., help="题目 ID"),
    quality: str = typer.Option("h", "--quality", "-q", help="l/m/h (480p/720p/1080p)"),
):
    """运行 Manim 渲染 animation.py → animation.mp4。"""
    typer.echo(f"[render] 暂未实现 — id={problem_id}, quality={quality}")
    raise typer.Exit(code=0)
```

创建 `scripts/commands/gen_voice.py`：
```python
import typer

app = typer.Typer()


@app.command()
def gen_voice(
    problem_id: str = typer.Argument(..., help="题目 ID"),
    voice: str = typer.Option("zh-CN-XiaoxiaoNeural", help="edge-tts 声音名称"),
    rate: str = typer.Option("+0%", help="语速，如 '+10%' 或 '-5%'"),
):
    """用 edge-tts 生成配音 voice.mp3 和字幕 voice.srt。"""
    typer.echo(f"[gen-voice] 暂未实现 — id={problem_id}, voice={voice}")
    raise typer.Exit(code=0)
```

创建 `scripts/commands/compose.py`：
```python
import typer

app = typer.Typer()


@app.command()
def compose(
    problem_id: str = typer.Argument(..., help="题目 ID"),
    auto_approve: bool = typer.Option(False, "--auto-approve"),
):
    """用 ffmpeg 合并 animation.mp4 + voice.mp3 → final.mp4。"""
    typer.echo(f"[compose] 暂未实现 — id={problem_id}")
    raise typer.Exit(code=0)
```

创建 `scripts/commands/publish.py`：
```python
import typer

app = typer.Typer()


@app.command()
def publish(
    problem_id: str = typer.Argument(..., help="题目 ID"),
    platform: str = typer.Option("all", help="bilibili/douyin/all"),
    dry_run: bool = typer.Option(False, "--dry-run", help="演习模式，不真实发布"),
):
    """将 final.mp4 发布到目标平台。"""
    typer.echo(f"[publish] 暂未实现 — id={problem_id}, platform={platform}")
    raise typer.Exit(code=0)
```

- [ ] **Step 5: 创建 scripts/pipeline.py**

```python
import typer
from typing import Optional

app = typer.Typer()


@app.command()
def pipeline(
    batch: str = typer.Option("", "--batch", help="批量处理章节路径，如 '必修1/第一章-运动学'"),
    problem_id: str = typer.Option("", "--problem-id", help="单题处理"),
    auto_approve: bool = typer.Option(False, "--auto-approve", help="跳过所有人工干预点"),
    from_stage: int = typer.Option(1, "--from-stage", help="从第几阶段开始（1-10）"),
    to_stage: int = typer.Option(10, "--to-stage", help="到第几阶段结束（1-10）"),
):
    """运行完整 Pipeline 或其中的连续阶段。

    阶段编号：
      1=scrape  2=curate  3=new-problem  4=gen-script  5=edit-script
      6=gen-manim  7=render  8=gen-voice  9=compose  10=publish
    """
    typer.echo(f"[pipeline] 暂未实现 — batch={batch}, from={from_stage}, to={to_stage}")
    raise typer.Exit(code=0)
```

- [ ] **Step 6: 创建 CLI 主入口 scripts/physics.py**

```python
import typer
from scripts.commands.scrape import app as scrape_app
from scripts.commands.curate import app as curate_app
from scripts.commands.new_problem import app as new_problem_app
from scripts.commands.gen_script import app as gen_script_app
from scripts.commands.edit_script import app as edit_script_app
from scripts.commands.gen_manim import app as gen_manim_app
from scripts.commands.render import app as render_app
from scripts.commands.gen_voice import app as gen_voice_app
from scripts.commands.compose import app as compose_app
from scripts.commands.publish import app as publish_app
from scripts.pipeline import app as pipeline_app

app = typer.Typer(
    name="physics",
    help="中国高中物理人教版解题范式视频生产流水线",
    no_args_is_help=True,
)

app.add_typer(scrape_app, name="scrape")
app.add_typer(curate_app, name="curate")
app.add_typer(new_problem_app, name="new-problem")
app.add_typer(gen_script_app, name="gen-script")
app.add_typer(edit_script_app, name="edit-script")
app.add_typer(gen_manim_app, name="gen-manim")
app.add_typer(render_app, name="render")
app.add_typer(gen_voice_app, name="gen-voice")
app.add_typer(compose_app, name="compose")
app.add_typer(publish_app, name="publish")
app.add_typer(pipeline_app, name="pipeline")

if __name__ == "__main__":
    app()
```

- [ ] **Step 7: 运行测试，确认全部通过**

```bash
pytest tests/test_cli.py -v
```

Expected:
```
tests/test_cli.py::test_cli_help PASSED
tests/test_cli.py::test_scrape_stub PASSED
tests/test_cli.py::test_curate_stub PASSED
...
tests/test_cli.py::test_pipeline_stub PASSED
12 passed in X.XXs
```

- [ ] **Step 8: 提交**

```bash
git add scripts/ tests/
git commit -m "feat: add Typer CLI skeleton with 10 command stubs, all tests pass"
```

---

## Task 5: CLAUDE.md 项目知识库

**Files:**
- Create: `.claude/CLAUDE.md`

- [ ] **Step 1: 创建 .claude/CLAUDE.md**

```markdown
# 中国高中物理人教版解题范式视频项目

## 项目概述
制作高中物理（人教版）习题讲解系列短视频（3-8分钟/集），每集讲解一道经典题目。
当前阶段：必修1，按章节顺序推进。

## CLI 工具
所有操作通过 `physics` 命令执行（`python scripts/physics.py`）。
题目数据在 `problems/`，生产产物在 `output/<problem_id>/`。

---

## 物理知识体系（必修1）

### 第一章 运动学
- 匀速直线运动：s = vt，v-t图斜率=加速度，s-t图斜率=速度
- 匀加速直线运动：v = v₀ + at，s = v₀t + ½at²，v² = v₀² + 2as
- 自由落体：v₀=0，a=g=10m/s²（高考取值）
- 追及问题：两物体位移相等时追上，速度相等时速度差最大/距离最大
- 刹车问题：注意速度为零后不再运动（a不能继续为负）

### 第二章 力学基础
- 合力分解：平行四边形定则
- 牛顿三定律

---

## 解题范式（文案结构）

每集视频的文案必须严格遵循以下结构：

### 开场（0-15s）
用一句话抓住注意力，点明这道题的"坑"或"套路"。
例："这道追及题，90%的同学会在这一步犯错——"

### 审题（15-60s）
- 朗读题目（语速稍慢）
- 圈出关键词：已知量、求解量、隐含条件
- 画示意图说明（对应 Manim 动画）

### 解题过程（60-300s）
- 分步骤，每步说明"为什么这样做"，不只是"怎么做"
- 每写一个公式，用语言解释物理含义
- 关键步骤用"注意！"或"这里是重点"引导

### 总结（300-360s）
- 提炼解题套路（1-2句话）
- 给出同类题的判断口诀
- 例："记住：追及问题，先判断能否追上，再用位移相等求时间"

---

## Manim 风格规范

```python
# 标准配色
BACKGROUND_COLOR = "#1a1a2e"   # 深蓝背景
TEXT_COLOR = WHITE              # 白色文字
FORMULA_COLOR = "#ffd700"       # 金色公式高亮
HIGHLIGHT_COLOR = "#e94560"     # 红色强调

# 字体
CHINESE_FONT = "Microsoft YaHei"  # 微软雅黑（Windows）

# 布局原则
# 1. 题目文字放左侧，动画放右侧
# 2. 公式用 MathTex，文字用 Text(font=CHINESE_FONT)
# 3. 每个步骤动画完成后暂停0.5s再进入下一步
# 4. 动画时序必须与 script.md 的 [停顿Xs] 标记对齐
```

---

## TTS 文案标记规范

在 script.md 中使用以下标记控制 TTS 节奏：

| 标记 | 含义 | 使用场景 |
|------|------|---------|
| `[停顿0.3s]` | 短停顿 | 逗号处、列举项之间 |
| `[停顿0.5s]` | 中停顿 | 句子结束、段落衔接 |
| `[停顿1s]` | 长停顿 | 重要结论前、让观众思考 |
| `[强调]...[/强调]` | 语气加重 | 关键公式、易错点 |

生成配音时，`edge-tts` 会将 `[停顿Xs]` 转换为对应时长的静音插入。

---

## 习题评选标准（physics curate 使用）

当对原始题目进行评选时，按以下5个维度评分（1-5分）：

1. **范式价值**：是否体现典型解题套路，能迁移到同类题
2. **知识覆盖**：是否覆盖该章节核心公式和概念
3. **难度适中**：目标3-4星（太简单无价值，太难流失观众）
4. **视觉潜力**：能否用 Manim 做出有吸引力的动画（有过程、有对比）
5. **去重**：与已入库题目不重复

**输出格式**：每道题给出5维评分 + 一句推荐/不推荐理由 + `paradigm_value: high/medium/low`

---

## 重要约束

- 所有 physics 命令在项目根目录执行
- output/<id>/ 目录中，MP4 和 MP3 不提交 Git，SRT 和 PY 和 MD 提交
- 每个阶段完成后更新 problem.yaml 的 status 字段
- 不要在没有确认的情况下直接执行 physics publish
```

- [ ] **Step 2: 提交**

```bash
git add .claude/CLAUDE.md
git commit -m "docs: add CLAUDE.md with physics knowledge base and style guides"
```

---

## Task 6: Hooks 配置

**Files:**
- Create: `.claude/settings.json`
- Create: `scripts/hooks/update_status.py`
- Create: `scripts/hooks/pre_render_check.py`
- Create: `scripts/hooks/__init__.py`

- [ ] **Step 1: 创建 scripts/hooks/__init__.py**（空文件）

- [ ] **Step 2: 创建 scripts/hooks/update_status.py**

```python
#!/usr/bin/env python3
"""
PostToolUse Hook: 当 Write 工具写入 output/ 目录下的文件时，
自动更新对应 problem.yaml 的 status 字段。
"""
import json
import re
import sys
from pathlib import Path

import yaml

# Status 状态机：文件扩展名 → 下一个状态
FILE_STATUS_MAP = {
    "script.md": "scripted",
    "animation.py": "animated",
    "animation.mp4": "rendered",
    "voice.mp3": "voiced",
    "final.mp4": "composed",
    "publish_log.yaml": "published",
}


def main():
    try:
        hook_input = json.loads(sys.stdin.read())
    except Exception:
        sys.exit(0)

    tool_name = hook_input.get("tool_name", "")
    tool_input = hook_input.get("tool_input", {})

    if tool_name != "Write":
        sys.exit(0)

    file_path = Path(tool_input.get("file_path", ""))

    # 只处理 output/ 目录下的文件
    parts = file_path.parts
    if "output" not in parts:
        sys.exit(0)

    output_idx = list(parts).index("output")
    if len(parts) <= output_idx + 2:
        sys.exit(0)

    problem_id = parts[output_idx + 1]
    filename = parts[-1]

    new_status = FILE_STATUS_MAP.get(filename)
    if not new_status:
        sys.exit(0)

    # 查找并更新 problem.yaml
    problems_dir = Path("problems")
    yaml_files = list(problems_dir.rglob(f"*{problem_id}*.yaml"))
    if not yaml_files:
        sys.exit(0)

    yaml_path = yaml_files[0]
    with open(yaml_path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)

    if data.get("status") != new_status:
        data["status"] = new_status
        with open(yaml_path, "w", encoding="utf-8") as f:
            yaml.dump(data, f, allow_unicode=True, default_flow_style=False)
        print(f"[hook] Updated {yaml_path.name}: status → {new_status}", file=sys.stderr)

    sys.exit(0)


if __name__ == "__main__":
    main()
```

- [ ] **Step 3: 创建 scripts/hooks/pre_render_check.py**

```python
#!/usr/bin/env python3
"""
PreToolUse Hook: 在执行 Bash 命令前，检查 manim 渲染命令
是否使用了正确的场景类名和输出路径。
"""
import json
import re
import sys


def main():
    try:
        hook_input = json.loads(sys.stdin.read())
    except Exception:
        sys.exit(0)

    tool_name = hook_input.get("tool_name", "")
    tool_input = hook_input.get("tool_input", {})

    if tool_name != "Bash":
        sys.exit(0)

    command = tool_input.get("command", "")

    if "manim" not in command:
        sys.exit(0)

    # 检查必须指定输出目录
    if "--media_dir" not in command and "-o" not in command:
        print(
            json.dumps({
                "decision": "block",
                "reason": (
                    "Manim 渲染命令必须指定输出目录。"
                    "请使用: manim --media_dir output/<id>/ animation.py <SceneName>"
                )
            })
        )
        sys.exit(0)

    sys.exit(0)


if __name__ == "__main__":
    main()
```

- [ ] **Step 4: 创建 .claude/settings.json**

```json
{
  "hooks": {
    "PostToolUse": [
      {
        "matcher": "Write",
        "hooks": [
          {
            "type": "command",
            "command": "python scripts/hooks/update_status.py"
          }
        ]
      }
    ],
    "PreToolUse": [
      {
        "matcher": "Bash",
        "hooks": [
          {
            "type": "command",
            "command": "python scripts/hooks/pre_render_check.py"
          }
        ]
      }
    ]
  }
}
```

- [ ] **Step 5: 提交**

```bash
git add .claude/settings.json scripts/hooks/
git commit -m "feat: add Claude Code hooks for status tracking and render validation"
```

---

## Task 7: 模板文件

**Files:**
- Create: `templates/problem.yaml.template`
- Create: `templates/script.md.template`
- Create: `templates/manim_base.py`

- [ ] **Step 1: 创建 templates/problem.yaml.template**

```yaml
id: "CHAPTER-NNN"                    # 例: 必修1-001
chapter: "第X章 XXX"
topic: "知识点 — 题型"
difficulty: 3                        # 1-5 星
textbook_ref: "人教版必修X P__ 例题__"
problem_text: |
  （在此粘贴题目原文）
solution_steps:
  - step: "审题：圈出关键信息"
    content: |
      已知：
      求：
  - step: "建立物理模型"
    content: ""
  - step: "列方程求解"
    content: ""
  - step: "验算"
    content: ""
key_formula: []                      # 例: ["v = v₀ + at"]
key_points: []                       # 例: ["追及问题", "位移相等条件"]
status: pending                      # pending/scripted/edited/animated/rendered/voiced/composed/published
created_at: "YYYY-MM-DD"
published_at: null
bilibili_bvid: null
douyin_vid: null
```

- [ ] **Step 2: 创建 templates/script.md.template**

```markdown
---
problem_id: CHAPTER-NNN
tts_voice: zh-CN-XiaoxiaoNeural
tts_rate: "+0%"
estimated_duration: "5min"
---

## 开场（0-15s）

[停顿0.5s]同学们好，[停顿0.3s]今天我们来看一道【题型】题。[停顿0.5s]

（用一句话点出这道题的核心难点或易错点）

[停顿1s]

## 审题（15-60s）

题目是这样的：[停顿0.5s]

（朗读题目，在关键词处适当停顿）

[停顿0.5s]

我们来圈出关键信息：[停顿0.3s]
已知[强调]（已知量）[/强调]，[停顿0.3s]
求[强调]（求解量）[/强调]。[停顿0.5s]

## 解题过程（60-300s）

### 第一步：（步骤名称）

[停顿0.3s]（解释为什么这样做）[停顿0.5s]

（公式或计算）[停顿0.5s]

### 第二步：（步骤名称）

[停顿0.3s]（解释）[停顿0.5s]

（公式或计算）[停顿0.5s]

### 第三步：求解

代入数据：[停顿0.3s]（计算过程）[停顿0.5s]

所以答案是[强调]（答案）[/强调]。[停顿1s]

## 总结（300-360s）

[停顿0.5s]我们来总结这道题的解题套路：[停顿0.5s]

[强调]（核心套路，1-2句话）[/强调]

[停顿0.5s]遇到同类题，记住：[停顿0.3s]（判断口诀）[停顿1s]

如果这个视频对你有帮助，[停顿0.3s]记得点赞收藏，[停顿0.3s]我们下期再见。[停顿0.5s]
```

- [ ] **Step 3: 创建 templates/manim_base.py**

```python
"""
Manim 场景基类，所有物理动画场景继承此类。
统一配色、字体、布局规范。
"""
from manim import *

# ── 配色规范 ──────────────────────────────────────────────
PHYSICS_BG = "#1a1a2e"        # 深蓝背景
TEXT_COLOR = WHITE            # 白色正文
FORMULA_COLOR = "#ffd700"     # 金色公式
HIGHLIGHT_COLOR = "#e94560"   # 红色强调
STEP_COLOR = "#00b4d8"        # 蓝色步骤标题
CORRECT_COLOR = "#06d6a0"     # 绿色正确答案

# ── 字体规范 ──────────────────────────────────────────────
CN_FONT = "Microsoft YaHei"   # 中文字体（Windows）
EN_FONT = "Consolas"          # 英文/数字字体


class PhysicsScene(Scene):
    """所有物理题动画的基类，统一背景色和工具方法。"""

    def setup(self):
        self.camera.background_color = PHYSICS_BG

    def cn_text(self, text: str, font_size: int = 32, color=TEXT_COLOR) -> Text:
        """创建中文 Text 对象。"""
        return Text(text, font=CN_FONT, font_size=font_size, color=color)

    def formula(self, tex: str, font_size: int = 36, color=FORMULA_COLOR) -> MathTex:
        """创建金色公式。"""
        return MathTex(tex, font_size=font_size, color=color)

    def step_title(self, text: str) -> Text:
        """创建步骤标题（蓝色，左对齐，顶部区域）。"""
        return Text(text, font=CN_FONT, font_size=28, color=STEP_COLOR)

    def pause_for_tts(self, seconds: float = 0.5):
        """插入与 TTS 停顿对应的等待时间。"""
        self.wait(seconds)

    def highlight_formula(self, mob: MathTex):
        """高亮强调一个公式（红色闪烁效果）。"""
        self.play(mob.animate.set_color(HIGHLIGHT_COLOR), run_time=0.3)
        self.wait(0.5)
        self.play(mob.animate.set_color(FORMULA_COLOR), run_time=0.3)
```

- [ ] **Step 4: 提交**

```bash
git add templates/
git commit -m "feat: add problem, script, and manim_base templates"
```

---

## Task 8: 抓取来源配置

**Files:**
- Create: `sources.yaml`

- [ ] **Step 1: 创建 sources.yaml**

```yaml
# 习题抓取来源配置
# physics scrape 读取此文件确定抓取目标

sources:
  - id: local_pdf
    type: pdf
    enabled: true
    description: "人教版必修1教材 PDF（本地文件）"
    path: "resources/人教版必修1.pdf"
    chapters:
      - name: "第一章 运动学"
        pages: [1, 60]
      - name: "第二章 力学基础"
        pages: [61, 120]
    notes: "将教材 PDF 放入 resources/ 目录后启用"

  - id: local_exercises
    type: directory
    enabled: true
    description: "本地手动整理的补充题目（Markdown格式）"
    path: "resources/exercises/"
    format: markdown

  - id: web_jyeoo
    type: web
    enabled: false
    description: "精英教育题库网站（需评估版权风险后再启用）"
    base_url: "https://www.jyeoo.com/physics"
    notes: "启用前请确认版权合规性"

# 抓取输出目录（不进 Git）
output_dir: "raw/"

# Claude 评选输出目录（进 Git）
candidates_dir: "candidates/"
```

- [ ] **Step 2: 提交**

```bash
git add sources.yaml
git commit -m "feat: add sources.yaml scraping configuration"
```

---

## Task 9: math-to-manim Skill 安装

**Files:**
- Modify: `.claude/skills/math-to-manim/`（安装目录）

- [ ] **Step 1: 安装 math-to-manim Skill**

```bash
cd "d:/中国高中物理人教版解题范式"
mkdir -p .claude/skills/math-to-manim
curl -L -o skill.zip "https://mcp.directory/api/skills/download/1906"
unzip -o skill.zip -d .claude/skills/math-to-manim
rm skill.zip
```

如果 curl 不可用，也可以手动下载：访问 https://mcp.directory/skills/math-to-manim 下载 ZIP 并解压到 `.claude/skills/math-to-manim/`。

- [ ] **Step 2: 确认安装成功**

```bash
ls .claude/skills/math-to-manim/
```

Expected: 应看到 `skill.md` 或类似的 Skill 入口文件。

- [ ] **Step 3: 提交**

```bash
git add .claude/skills/math-to-manim/
git commit -m "feat: install math-to-manim Claude Code skill"
```

---

## Task 10: README 与最终验证

**Files:**
- Create: `README.md`

- [ ] **Step 1: 创建 README.md**

```markdown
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
physics pipeline --batch 必修1/第一章-运动学
```

## 设计文档

- [系统设计](docs/superpowers/specs/2026-04-07-physics-video-pipeline-design.md)
- [实现计划 Plan 1](docs/superpowers/plans/2026-04-07-plan1-foundation.md)
```

- [ ] **Step 2: 运行全量测试**

```bash
pytest tests/ -v
```

Expected: 所有测试通过。

- [ ] **Step 3: 验证 CLI 可调用**

```bash
python scripts/physics.py --help
python scripts/physics.py gen-script --help
python scripts/physics.py pipeline --help
```

Expected: 每条命令正确输出帮助信息。

- [ ] **Step 4: 最终提交并推送**

```bash
git add README.md docs/
git commit -m "docs: add README and implementation plans"
git push origin main
```

Expected: 推送成功，GitHub 仓库包含完整骨架。

---

## 自检结果

覆盖 spec 的各项需求：
- [x] 目录结构：Task 3
- [x] Git + GitHub SSH：Task 1
- [x] CLI 10 命令：Task 4
- [x] CLAUDE.md 物理知识库：Task 5
- [x] Hooks 配置：Task 6
- [x] Manim 基类模板：Task 7
- [x] 题目/文案模板：Task 7
- [x] sources.yaml：Task 8
- [x] math-to-manim skill：Task 9
- [x] 全量测试验证：Task 10

**Plan 2（抓取与评选）和 Plan 3（内容生产Pipeline）将在本计划完成后编写。**

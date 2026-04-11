# 文案生成 + TTS配音 + Manim动画 + 视频合成 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 实现视频生产流水线的核心制作阶段（阶段4-9）：`gen-script → edit-script → gen-voice → gen-manim → render → compose`，使一道已录入题库的 problem.yaml 可全流程生成 final.mp4。

**Architecture:** 新增四个 lib 模块各司一职：`problem_loader.py` 按 ID 定位 problem.yaml；`script_generator.py` 调用 Claude API 生成/润色文案；`tts.py` 调用 edge-tts 生成 MP3+SRT；`manim_generator.py` 调用 Claude API 生成自包含 Manim 场景代码。六个现有命令存根全部用 `@app.callback(invoke_without_command=True)` + `--id` Option 实现（沿用 Plan 2 确立的模式）。`render` 调用 manim subprocess，`compose` 调用 ffmpeg subprocess。

**Tech Stack:** anthropic SDK (已安装), edge-tts (新安装), manim Community v0.18+ (新安装，可选), ffmpeg 7.x (系统安装，可选), difflib (stdlib), asyncio (stdlib)

**重要约束：**
- `render` 和 `compose` 依赖外部工具（manim、ffmpeg），找不到时以友好错误退出，不崩溃
- 生成的 animation.py 必须自包含（内嵌 PhysicsScene 基类），不依赖 templates/ 的导入
- 所有文件输出到 `output/<problem_id>/`，该目录由命令自动创建
- problem.yaml 的 `status` 字段在每个阶段完成后更新

---

## 文件结构

```
scripts/lib/
├── problem_loader.py    # Create: 按 ID 查找/加载 problem.yaml，管理 output 目录
├── script_generator.py  # Create: Claude API → script.md 生成与润色
├── tts.py               # Create: edge-tts → voice.mp3 + voice.srt
└── manim_generator.py   # Create: Claude API → 自包含 animation.py
scripts/commands/
├── gen_script.py        # Modify: 实现存根
├── edit_script.py       # Modify: 实现存根
├── gen_voice.py         # Modify: 实现存根
├── gen_manim.py         # Modify: 实现存根
├── render.py            # Modify: 实现存根
└── compose.py           # Modify: 实现存根
tests/
├── test_problem_loader.py      # Create
├── test_script_generator.py    # Create
├── test_tts.py                 # Create
├── test_manim_generator.py     # Create
└── test_e2e_content.py         # Create: 端到端冒烟测试（全 mock）
```

---

## Task 1: 题库加载工具 — problem_loader.py

**Files:**
- Create: `scripts/lib/problem_loader.py`
- Create: `tests/test_problem_loader.py`

- [ ] **Step 1: 写失败测试**

创建 `tests/test_problem_loader.py`：

```python
import yaml
import pytest
from pathlib import Path


def test_find_problem_yaml_returns_path(tmp_path):
    """find_problem_yaml 应在子目录树中找到对应 YAML 文件。"""
    d = tmp_path / "必修1" / "第一章-运动学"
    d.mkdir(parents=True)
    (d / "必修1-001.yaml").write_text("id: 必修1-001\n", encoding="utf-8")

    from scripts.lib.problem_loader import find_problem_yaml
    result = find_problem_yaml("必修1-001", problems_dir=str(tmp_path))

    assert result is not None
    assert result.name == "必修1-001.yaml"


def test_find_problem_yaml_returns_none_if_missing(tmp_path):
    """找不到时返回 None。"""
    from scripts.lib.problem_loader import find_problem_yaml
    assert find_problem_yaml("必修1-999", problems_dir=str(tmp_path)) is None


def test_load_problem_returns_dict(tmp_path):
    """load_problem 应加载并返回 YAML 字典。"""
    d = tmp_path / "必修1" / "第一章-运动学"
    d.mkdir(parents=True)
    problem = {"id": "必修1-001", "chapter": "第一章 运动学", "topic": "追及", "status": "pending"}
    (d / "必修1-001.yaml").write_text(yaml.dump(problem, allow_unicode=True), encoding="utf-8")

    from scripts.lib.problem_loader import load_problem
    result = load_problem("必修1-001", problems_dir=str(tmp_path))

    assert result["id"] == "必修1-001"
    assert result["chapter"] == "第一章 运动学"


def test_load_problem_raises_if_missing(tmp_path):
    """找不到题目时抛出 FileNotFoundError。"""
    from scripts.lib.problem_loader import load_problem
    with pytest.raises(FileNotFoundError, match="必修1-999"):
        load_problem("必修1-999", problems_dir=str(tmp_path))


def test_get_output_dir_returns_path():
    """get_output_dir 返回 output/<id>/ 路径。"""
    from scripts.lib.problem_loader import get_output_dir
    p = get_output_dir("必修1-001", output_base="output")
    assert str(p) == "output/必修1-001"


def test_update_problem_status(tmp_path):
    """update_problem_status 应更新 YAML 文件中的 status 字段。"""
    import yaml
    d = tmp_path / "必修1" / "第一章-运动学"
    d.mkdir(parents=True)
    problem = {"id": "必修1-001", "status": "pending", "chapter": "第一章 运动学"}
    yaml_path = d / "必修1-001.yaml"
    yaml_path.write_text(yaml.dump(problem, allow_unicode=True), encoding="utf-8")

    from scripts.lib.problem_loader import update_problem_status
    update_problem_status("必修1-001", "scripted", problems_dir=str(tmp_path))

    updated = yaml.safe_load(yaml_path.read_text(encoding="utf-8"))
    assert updated["status"] == "scripted"
```

- [ ] **Step 2: 运行测试，确认失败**

```bash
cd "d:/中国高中物理人教版解题范式"
.venv/Scripts/python.exe -m pytest tests/test_problem_loader.py -v
```

Expected: `ImportError: No module named 'scripts.lib.problem_loader'`

- [ ] **Step 3: 创建 scripts/lib/problem_loader.py**

```python
"""在 problems/ 目录中按 ID 查找、加载 problem.yaml，管理 output 目录。"""
from pathlib import Path
from typing import Optional

import yaml


def find_problem_yaml(problem_id: str, problems_dir: str = "problems") -> Optional[Path]:
    """在 problems/ 目录树中查找指定 ID 的 YAML 文件。"""
    for yaml_file in Path(problems_dir).rglob(f"{problem_id}.yaml"):
        return yaml_file
    return None


def load_problem(problem_id: str, problems_dir: str = "problems") -> dict:
    """加载 problem.yaml，找不到时抛出 FileNotFoundError。"""
    path = find_problem_yaml(problem_id, problems_dir)
    if path is None:
        raise FileNotFoundError(f"找不到题目 {problem_id}，请检查 problems/ 目录")
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def get_output_dir(problem_id: str, output_base: str = "output") -> Path:
    """返回题目的输出目录路径（output/<id>/）。"""
    return Path(output_base) / problem_id


def update_problem_status(
    problem_id: str,
    new_status: str,
    problems_dir: str = "problems",
) -> None:
    """更新 problem.yaml 中的 status 字段。"""
    path = find_problem_yaml(problem_id, problems_dir)
    if path is None:
        raise FileNotFoundError(f"找不到题目 {problem_id}")
    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    data["status"] = new_status
    with open(path, "w", encoding="utf-8") as f:
        yaml.dump(data, f, allow_unicode=True, default_flow_style=False, sort_keys=False)
```

- [ ] **Step 4: 运行测试，确认通过**

```bash
.venv/Scripts/python.exe -m pytest tests/test_problem_loader.py -v
```

Expected: `6 passed`

- [ ] **Step 5: 提交**

```bash
git add scripts/lib/problem_loader.py tests/test_problem_loader.py
git commit -m "feat: add problem_loader utility for YAML lookup and status tracking"
```

---

## Task 2: 文案生成器 — script_generator.py

**Files:**
- Create: `scripts/lib/script_generator.py`
- Create: `tests/test_script_generator.py`

- [ ] **Step 1: 写失败测试**

创建 `tests/test_script_generator.py`：

```python
import pytest
from unittest.mock import MagicMock


MOCK_SCRIPT = """---
problem_id: 必修1-001
tts_voice: zh-CN-XiaoxiaoNeural
tts_rate: "+0%"
estimated_duration: "5min"
---

## 开场（0-15s）

[停顿0.5s]这道追及题，90%的同学会在这一步犯错——[停顿1s]

## 审题（15-60s）

题目是这样的：[停顿0.5s]一辆摩托车从静止出发...[停顿0.5s]

## 解题过程（60-300s）

### 第一步：设追及时间为 t

[停顿0.3s]两车位移相等时追上：[停顿0.5s][强调]s₁ = s₂[/强调][停顿0.5s]

## 总结（300-360s）

[停顿0.5s]记住：[强调]追及问题，位移相等是追上的条件[/强调]。[停顿1s]
"""


def _make_mock_client(text: str):
    msg = MagicMock()
    msg.content = [MagicMock(text=text)]
    client = MagicMock()
    client.messages.create.return_value = msg
    return client


def test_generate_script_returns_string():
    """generate_script 应返回包含四个结构段的字符串。"""
    client = _make_mock_client(MOCK_SCRIPT)
    problem = {
        "id": "必修1-001",
        "chapter": "第一章 运动学",
        "topic": "追及问题",
        "difficulty": 3,
        "problem_text": "一辆摩托车从静止出发以a=3m/s²...",
        "solution_steps": [{"step": "设未知量", "content": "设 t"}],
        "key_formula": ["s = v₀t + ½at²"],
        "key_points": ["追及问题"],
    }

    from scripts.lib.script_generator import generate_script
    result = generate_script(problem, client)

    assert isinstance(result, str)
    assert len(result) > 100
    # 验证 Claude API 被正确调用
    client.messages.create.assert_called_once()
    call_kwargs = client.messages.create.call_args[1]
    assert "必修1-001" in str(call_kwargs) or "必修1-001" in str(client.messages.create.call_args)


def test_generate_script_includes_problem_content():
    """generate_script 调用 Claude 时应将题目内容包含在 prompt 中。"""
    client = _make_mock_client(MOCK_SCRIPT)
    problem = {
        "id": "必修1-001",
        "chapter": "第一章 运动学",
        "topic": "追及问题",
        "difficulty": 3,
        "problem_text": "独特题目文本UNIQUE_MARKER",
        "solution_steps": [],
        "key_formula": [],
        "key_points": [],
    }

    from scripts.lib.script_generator import generate_script
    generate_script(problem, client)

    call_args_str = str(client.messages.create.call_args)
    assert "UNIQUE_MARKER" in call_args_str


def test_refine_script_calls_claude_with_original():
    """refine_script 应将原始文案和润色指令传给 Claude。"""
    original = "## 开场\n原始内容"
    refined = "## 开场\n润色后内容"
    client = _make_mock_client(refined)

    from scripts.lib.script_generator import refine_script
    result = refine_script(original, "加强总结部分", client)

    assert result == refined
    args_str = str(client.messages.create.call_args)
    assert "原始内容" in args_str or original in args_str
```

- [ ] **Step 2: 运行测试，确认失败**

```bash
.venv/Scripts/python.exe -m pytest tests/test_script_generator.py -v
```

Expected: `ImportError: No module named 'scripts.lib.script_generator'`

- [ ] **Step 3: 创建 scripts/lib/script_generator.py**

```python
"""用 Claude API 从 problem.yaml 生成/润色解说文案 script.md。"""
from typing import Any

SCRIPT_SYSTEM_PROMPT = """你是一位高中物理视频博主，正在制作人教版高中物理习题讲解系列短视频（3-8分钟）。
面向高中生，风格清晰通俗、节奏感强。

## 必须遵循的文案四段结构

### 开场（0-15s）
一句话抓住注意力，点明这道题的"坑"或"套路"。
例："这道追及题，90%的同学会在这一步犯错——"

### 审题（15-60s）
- 朗读题目（语速稍慢，关键词处停顿）
- 圈出已知量、求解量、隐含条件

### 解题过程（60-300s）
- 分步骤，每步先说"为什么"再说"怎么做"
- 每写一个公式，用语言解释物理含义
- 关键步骤用"注意！"或"这里是重点"引导

### 总结（300-360s）
- 提炼解题套路（1-2句话）
- 给出同类题的判断口诀

## TTS 停顿标记（必须插入）
- `[停顿0.3s]`：逗号处短停顿
- `[停顿0.5s]`：句子结束中停顿
- `[停顿1s]`：重要结论前长停顿
- `[强调]文字[/强调]`：关键公式或易错点加重

## 输出要求
输出完整 Markdown 文件内容，以如下 frontmatter 开头（id 替换为实际值）：
---
problem_id: {problem_id}
tts_voice: zh-CN-XiaoxiaoNeural
tts_rate: "+0%"
estimated_duration: "5min"
---
"""

REFINE_SYSTEM_PROMPT = """你是高中物理视频脚本编辑。根据用户的润色指令，改进已有文案。
保持原有的四段结构（开场/审题/解题/总结）和所有 TTS 停顿标记不变。
直接输出改进后的完整文案，不要解释修改内容。"""


def generate_script(
    problem: dict,
    client: Any,
    model: str = "claude-sonnet-4-6",
) -> str:
    """
    调用 Claude API 从 problem.yaml 内容生成解说文案。

    Returns:
        script.md 完整内容字符串（含 frontmatter）
    """
    solution_steps_text = "\n".join(
        f"  - {s['step']}: {s.get('content', '').strip()}"
        for s in problem.get("solution_steps", [])
    )
    user_message = f"""请根据以下题目信息生成完整的视频解说文案：

题目ID: {problem['id']}
章节: {problem['chapter']}
主题: {problem['topic']}
难度: {problem.get('difficulty', 3)}星

题目原文:
{problem.get('problem_text', '')}

解题步骤（参考，需要展开讲解）:
{solution_steps_text}

关键公式: {', '.join(problem.get('key_formula', []))}
关键考点: {', '.join(problem.get('key_points', []))}
"""
    response = client.messages.create(
        model=model,
        max_tokens=2048,
        system=SCRIPT_SYSTEM_PROMPT.format(problem_id=problem['id']),
        messages=[{"role": "user", "content": user_message}],
    )
    return response.content[0].text.strip()


def refine_script(
    original_script: str,
    instructions: str,
    client: Any,
    model: str = "claude-sonnet-4-6",
) -> str:
    """
    调用 Claude API 对已有文案进行润色。

    Args:
        original_script: 原始 script.md 内容
        instructions: 润色指令，如"加强总结部分"
        client: anthropic.Anthropic 客户端

    Returns:
        润色后的文案字符串
    """
    user_message = f"""润色指令：{instructions}

原始文案：
{original_script}
"""
    response = client.messages.create(
        model=model,
        max_tokens=2048,
        system=REFINE_SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_message}],
    )
    return response.content[0].text.strip()
```

- [ ] **Step 4: 运行测试，确认通过**

```bash
.venv/Scripts/python.exe -m pytest tests/test_script_generator.py -v
```

Expected: `3 passed`

- [ ] **Step 5: 提交**

```bash
git add scripts/lib/script_generator.py tests/test_script_generator.py
git commit -m "feat: add script_generator with Claude API for script.md generation"
```

---

## Task 3: gen-script 命令实现

**Files:**
- Modify: `scripts/commands/gen_script.py`
- Modify: `tests/test_cli.py` (追加测试)

- [ ] **Step 1: 追加集成测试到 tests/test_cli.py**

在 `tests/test_cli.py` 末尾追加：

```python
def test_gen_script_missing_problem(tmp_path):
    """gen-script 找不到 problem.yaml 时应以非零退出。"""
    result = runner.invoke(app, [
        "gen-script",
        "--id", "必修1-999",
        "--problems-dir", str(tmp_path / "problems"),
    ])
    assert result.exit_code != 0


def test_gen_script_creates_script_md(tmp_path):
    """gen-script 调用成功时应在 output/<id>/ 生成 script.md。"""
    import yaml
    from unittest.mock import MagicMock, patch

    # 准备 problem.yaml
    problems_dir = tmp_path / "problems" / "必修1" / "第一章-运动学"
    problems_dir.mkdir(parents=True)
    problem = {
        "id": "必修1-001", "chapter": "第一章 运动学", "topic": "追及",
        "difficulty": 3, "problem_text": "测试题目", "solution_steps": [],
        "key_formula": [], "key_points": [], "status": "pending",
        "created_at": "2026-04-11", "published_at": None,
        "bilibili_bvid": None, "douyin_vid": None,
    }
    (problems_dir / "必修1-001.yaml").write_text(
        yaml.dump(problem, allow_unicode=True), encoding="utf-8"
    )

    mock_script = "---\nproblem_id: 必修1-001\n---\n\n## 开场\n测试文案"
    mock_msg = MagicMock()
    mock_msg.content = [MagicMock(text=mock_script)]
    mock_client = MagicMock()
    mock_client.messages.create.return_value = mock_msg

    with patch("anthropic.Anthropic", return_value=mock_client):
        result = runner.invoke(app, [
            "gen-script",
            "--id", "必修1-001",
            "--problems-dir", str(tmp_path / "problems"),
            "--output-dir", str(tmp_path / "output"),
            "--api-key", "fake-key",
        ])

    assert result.exit_code == 0
    script_file = tmp_path / "output" / "必修1-001" / "script.md"
    assert script_file.exists()
    assert "开场" in script_file.read_text(encoding="utf-8")
```

- [ ] **Step 2: 运行新测试，确认失败**

```bash
.venv/Scripts/python.exe -m pytest tests/test_cli.py::test_gen_script_missing_problem tests/test_cli.py::test_gen_script_creates_script_md -v
```

Expected: FAIL

- [ ] **Step 3: 替换 scripts/commands/gen_script.py**

```python
"""physics gen-script — 调用 Claude 从 problem.yaml 生成解说文案 script.md。"""
import os
from pathlib import Path

import typer
from rich.console import Console

app = typer.Typer()
console = Console()


@app.callback(invoke_without_command=True)
def gen_script(
    problem_id: str = typer.Option(..., "--id", help="题目 ID，如 '必修1-001'"),
    problems_dir: str = typer.Option("problems", help="题库根目录"),
    output_dir: str = typer.Option("output", help="输出根目录"),
    api_key: str = typer.Option("", "--api-key", envvar="ANTHROPIC_API_KEY"),
    model: str = typer.Option("claude-sonnet-4-6", help="Claude 模型"),
):
    """根据 problem.yaml 调用 Claude 生成解说文案 script.md。"""
    from scripts.lib.problem_loader import load_problem, get_output_dir, update_problem_status
    from scripts.lib.script_generator import generate_script

    try:
        problem = load_problem(problem_id, problems_dir)
    except FileNotFoundError as e:
        console.print(f"[red]错误：{e}[/red]")
        raise typer.Exit(code=1)

    key = api_key or os.environ.get("ANTHROPIC_API_KEY", "")
    if not key:
        console.print("[red]错误：未设置 ANTHROPIC_API_KEY[/red]")
        raise typer.Exit(code=1)

    import anthropic
    client = anthropic.Anthropic(api_key=key)

    console.print(f"[bold]生成文案：{problem_id} — {problem.get('topic', '')}[/bold]")
    script_content = generate_script(problem, client, model)

    out_dir = get_output_dir(problem_id, output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    script_path = out_dir / "script.md"
    script_path.write_text(script_content, encoding="utf-8")

    update_problem_status(problem_id, "scripted", problems_dir)
    console.print(f"[green]✓ 文案已生成：{script_path}[/green]")
    console.print("[yellow]请审阅文案后继续，或用 edit-script 润色[/yellow]")
```

- [ ] **Step 4: 运行全部 test_cli.py**

```bash
.venv/Scripts/python.exe -m pytest tests/test_cli.py -v
```

Expected: 所有原有测试 + 新增 2 个 = 18 passed

- [ ] **Step 5: 提交**

```bash
git add scripts/commands/gen_script.py tests/test_cli.py
git commit -m "feat: implement gen-script command with Claude API"
```

---

## Task 4: edit-script 命令实现

**Files:**
- Modify: `scripts/commands/edit_script.py`
- Modify: `tests/test_cli.py` (追加测试)

- [ ] **Step 1: 追加集成测试**

在 `tests/test_cli.py` 末尾追加：

```python
def test_edit_script_missing_script_file(tmp_path):
    """edit-script 找不到 script.md 时应以非零退出。"""
    result = runner.invoke(app, [
        "edit-script",
        "--id", "必修1-001",
        "--output-dir", str(tmp_path / "output"),
        "--instructions", "加强总结",
        "--auto-approve",
        "--api-key", "fake-key",
    ])
    assert result.exit_code != 0


def test_edit_script_updates_file(tmp_path):
    """edit-script --auto-approve 应用 Claude 修改覆盖 script.md。"""
    from unittest.mock import MagicMock, patch

    script_dir = tmp_path / "output" / "必修1-001"
    script_dir.mkdir(parents=True)
    original = "## 开场\n原始内容"
    (script_dir / "script.md").write_text(original, encoding="utf-8")

    refined = "## 开场\n润色后内容"
    mock_msg = MagicMock()
    mock_msg.content = [MagicMock(text=refined)]
    mock_client = MagicMock()
    mock_client.messages.create.return_value = mock_msg

    with patch("anthropic.Anthropic", return_value=mock_client):
        result = runner.invoke(app, [
            "edit-script",
            "--id", "必修1-001",
            "--output-dir", str(tmp_path / "output"),
            "--instructions", "加强总结部分",
            "--auto-approve",
            "--api-key", "fake-key",
        ])

    assert result.exit_code == 0
    content = (script_dir / "script.md").read_text(encoding="utf-8")
    assert content == refined
```

- [ ] **Step 2: 运行新测试，确认失败**

```bash
.venv/Scripts/python.exe -m pytest tests/test_cli.py::test_edit_script_missing_script_file tests/test_cli.py::test_edit_script_updates_file -v
```

Expected: FAIL

- [ ] **Step 3: 替换 scripts/commands/edit_script.py**

```python
"""physics edit-script — Claude 润色文稿，输出 diff 供确认后覆盖。"""
import difflib
import os
from pathlib import Path

import typer
from rich.console import Console

app = typer.Typer()
console = Console()


@app.callback(invoke_without_command=True)
def edit_script(
    problem_id: str = typer.Option(..., "--id", help="题目 ID"),
    output_dir: str = typer.Option("output", help="输出根目录"),
    instructions: str = typer.Option("请改进文案的节奏感和表达清晰度", help="润色指令"),
    auto_approve: bool = typer.Option(False, "--auto-approve", help="跳过确认直接覆盖"),
    api_key: str = typer.Option("", "--api-key", envvar="ANTHROPIC_API_KEY"),
    model: str = typer.Option("claude-sonnet-4-6", help="Claude 模型"),
):
    """Claude 润色 script.md，展示 diff，确认后覆盖。"""
    from scripts.lib.script_generator import refine_script

    script_path = Path(output_dir) / problem_id / "script.md"
    if not script_path.exists():
        console.print(f"[red]错误：找不到文案文件：{script_path}[/red]")
        raise typer.Exit(code=1)

    original = script_path.read_text(encoding="utf-8")

    key = api_key or os.environ.get("ANTHROPIC_API_KEY", "")
    if not key:
        console.print("[red]错误：未设置 ANTHROPIC_API_KEY[/red]")
        raise typer.Exit(code=1)

    import anthropic
    client = anthropic.Anthropic(api_key=key)

    console.print(f"[bold]润色文案：{problem_id}[/bold]")
    console.print(f"指令：{instructions}")
    refined = refine_script(original, instructions, client, model)

    # 展示 unified diff
    diff = list(difflib.unified_diff(
        original.splitlines(keepends=True),
        refined.splitlines(keepends=True),
        fromfile="原始",
        tofile="润色后",
    ))
    if diff:
        console.print("\n[dim]" + "".join(diff[:50]) + "[/dim]")  # 最多展示50行
    else:
        console.print("[yellow]Claude 未作任何修改[/yellow]")
        raise typer.Exit(code=0)

    if not auto_approve:
        confirm = typer.confirm("是否应用以上修改？")
        if not confirm:
            console.print("[yellow]已取消，文案未修改[/yellow]")
            raise typer.Exit(code=0)

    script_path.write_text(refined, encoding="utf-8")
    console.print(f"[green]✓ 文案已更新：{script_path}[/green]")
```

- [ ] **Step 4: 运行全部 test_cli.py**

```bash
.venv/Scripts/python.exe -m pytest tests/test_cli.py -v
```

Expected: 20 passed

- [ ] **Step 5: 提交**

```bash
git add scripts/commands/edit_script.py tests/test_cli.py
git commit -m "feat: implement edit-script command with Claude API and diff display"
```

---

## Task 5: TTS 引擎 — tts.py

**Files:**
- Create: `scripts/lib/tts.py`
- Create: `tests/test_tts.py`

- [ ] **Step 1: 安装 edge-tts**

```bash
cd "d:/中国高中物理人教版解题范式"
.venv/Scripts/pip.exe install edge-tts
```

Expected: `Successfully installed edge-tts-...`

- [ ] **Step 2: 写失败测试**

创建 `tests/test_tts.py`：

```python
import pytest
from pathlib import Path
from unittest.mock import MagicMock, AsyncMock, patch


SAMPLE_SCRIPT = """---
problem_id: 必修1-001
tts_voice: zh-CN-XiaoxiaoNeural
tts_rate: "+0%"
estimated_duration: "5min"
---

## 开场（0-15s）

[停顿0.5s]这道追及题，90%的同学会在这一步犯错——[停顿1s]

## 审题（15-60s）

题目是这样的：[停顿0.5s]一辆摩托车[强调]从静止出发[/强调]...[停顿0.5s]

## 解题过程（60-300s）

### 第一步：建立方程

注意！[停顿0.3s]两车[强调]位移相等[/强调]时追上。[停顿0.5s]

## 总结（300-360s）

记住：[强调]追及问题，位移相等是关键[/强调]。[停顿1s]
"""


def test_extract_tts_text_removes_frontmatter():
    """extract_tts_text 应去掉 YAML frontmatter。"""
    from scripts.lib.tts import extract_tts_text
    result = extract_tts_text(SAMPLE_SCRIPT)
    assert "problem_id" not in result
    assert "tts_voice" not in result


def test_extract_tts_text_removes_pause_markers():
    """extract_tts_text 应去掉所有 [停顿Xs] 标记。"""
    from scripts.lib.tts import extract_tts_text
    result = extract_tts_text(SAMPLE_SCRIPT)
    assert "[停顿" not in result


def test_extract_tts_text_removes_emphasis_tags():
    """extract_tts_text 应去掉 [强调][/强调] 标签，保留内容。"""
    from scripts.lib.tts import extract_tts_text
    result = extract_tts_text(SAMPLE_SCRIPT)
    assert "[强调]" not in result
    assert "[/强调]" not in result
    assert "位移相等" in result  # 内容保留


def test_extract_tts_text_removes_markdown_headers():
    """extract_tts_text 应去掉 Markdown 标题行（## ### 等）。"""
    from scripts.lib.tts import extract_tts_text
    result = extract_tts_text(SAMPLE_SCRIPT)
    assert "## 开场" not in result
    assert "### 第一步" not in result


def test_generate_voice_files_creates_mp3_and_srt(tmp_path):
    """generate_voice_files 应生成 voice.mp3 和 voice.srt 文件。"""
    script_path = tmp_path / "script.md"
    script_path.write_text(SAMPLE_SCRIPT, encoding="utf-8")

    # Mock edge_tts.Communicate and SubMaker
    async def mock_stream():
        yield {"type": "audio", "data": b"fake_audio_bytes"}
        yield {
            "type": "WordBoundary",
            "offset": 0,
            "duration": 5000000,
            "text": "这道",
        }

    mock_communicate = MagicMock()
    mock_communicate.stream = mock_stream

    mock_submaker = MagicMock()
    mock_submaker.get_srt.return_value = (
        "1\n00:00:00,000 --> 00:00:00,500\n这道\n\n"
    )

    with patch("edge_tts.Communicate", return_value=mock_communicate), \
         patch("edge_tts.SubMaker", return_value=mock_submaker):
        from scripts.lib.tts import generate_voice_files
        mp3_path, srt_path = generate_voice_files(
            str(script_path),
            str(tmp_path / "output"),
        )

    assert Path(mp3_path).exists()
    assert Path(srt_path).exists()
    assert Path(mp3_path).stat().st_size > 0
```

- [ ] **Step 3: 运行测试，确认失败**

```bash
.venv/Scripts/python.exe -m pytest tests/test_tts.py -v
```

Expected: `ImportError: No module named 'scripts.lib.tts'`

- [ ] **Step 4: 创建 scripts/lib/tts.py**

```python
"""edge-tts TTS 引擎：将 script.md 转为 voice.mp3 + voice.srt。"""
import asyncio
import re
from pathlib import Path

import edge_tts

# 正则：TTS 标记
_FRONTMATTER = re.compile(r"^---\n.*?---\n", re.DOTALL)
_PAUSE = re.compile(r"\[停顿\d+\.?\d*s\]")
_EMPH_OPEN = re.compile(r"\[强调\]")
_EMPH_CLOSE = re.compile(r"\[/强调\]")
_MD_HEADER = re.compile(r"^#{1,4} .+$", re.MULTILINE)


def extract_tts_text(script_content: str) -> str:
    """从 script.md 中提取纯 TTS 文本（去掉 frontmatter、标题、标记）。"""
    text = _FRONTMATTER.sub("", script_content)
    text = _MD_HEADER.sub("", text)
    text = _PAUSE.sub("", text)
    text = _EMPH_OPEN.sub("", text)
    text = _EMPH_CLOSE.sub("", text)
    # 规范化空白
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


async def _generate_async(
    text: str,
    mp3_path: str,
    srt_path: str,
    voice: str,
    rate: str,
) -> None:
    """异步核心：edge-tts 流式生成 MP3 + SRT。"""
    communicate = edge_tts.Communicate(text, voice=voice, rate=rate)
    submaker = edge_tts.SubMaker()

    audio_bytes = bytearray()
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            audio_bytes.extend(chunk["data"])
        elif chunk["type"] == "WordBoundary":
            submaker.feed(chunk)

    Path(mp3_path).write_bytes(bytes(audio_bytes))
    Path(srt_path).write_text(submaker.get_srt(), encoding="utf-8")


def generate_voice_files(
    script_path: str,
    output_dir: str,
    voice: str = "zh-CN-XiaoxiaoNeural",
    rate: str = "+0%",
) -> tuple[str, str]:
    """
    从 script.md 生成 voice.mp3 和 voice.srt。

    Returns:
        (mp3_path, srt_path) 绝对路径元组
    """
    content = Path(script_path).read_text(encoding="utf-8")
    tts_text = extract_tts_text(content)

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    mp3_path = str(out / "voice.mp3")
    srt_path = str(out / "voice.srt")

    asyncio.run(_generate_async(tts_text, mp3_path, srt_path, voice, rate))
    return mp3_path, srt_path
```

- [ ] **Step 5: 运行测试，确认通过**

```bash
.venv/Scripts/python.exe -m pytest tests/test_tts.py -v
```

Expected: `5 passed`

- [ ] **Step 6: 提交**

```bash
git add scripts/lib/tts.py tests/test_tts.py
git commit -m "feat: add tts.py for edge-tts MP3+SRT generation"
```

---

## Task 6: gen-voice 命令实现

**Files:**
- Modify: `scripts/commands/gen_voice.py`
- Modify: `tests/test_cli.py` (追加测试)

- [ ] **Step 1: 追加集成测试**

在 `tests/test_cli.py` 末尾追加：

```python
def test_gen_voice_missing_script(tmp_path):
    """gen-voice 找不到 script.md 时应以非零退出。"""
    result = runner.invoke(app, [
        "gen-voice",
        "--id", "必修1-001",
        "--output-dir", str(tmp_path / "output"),
    ])
    assert result.exit_code != 0


def test_gen_voice_creates_mp3_and_srt(tmp_path):
    """gen-voice 应生成 voice.mp3 和 voice.srt。"""
    from unittest.mock import MagicMock, patch

    script_dir = tmp_path / "output" / "必修1-001"
    script_dir.mkdir(parents=True)
    (script_dir / "script.md").write_text(
        "---\nproblem_id: 必修1-001\n---\n\n这是测试文案。", encoding="utf-8"
    )

    async def mock_stream():
        yield {"type": "audio", "data": b"mp3bytes"}
        yield {"type": "WordBoundary", "offset": 0, "duration": 100000, "text": "这是"}

    mock_communicate = MagicMock()
    mock_communicate.stream = mock_stream
    mock_submaker = MagicMock()
    mock_submaker.get_srt.return_value = "1\n00:00:00,000 --> 00:00:00,100\n这是\n\n"

    with patch("edge_tts.Communicate", return_value=mock_communicate), \
         patch("edge_tts.SubMaker", return_value=mock_submaker):
        result = runner.invoke(app, [
            "gen-voice",
            "--id", "必修1-001",
            "--output-dir", str(tmp_path / "output"),
        ])

    assert result.exit_code == 0
    assert (script_dir / "voice.mp3").exists()
    assert (script_dir / "voice.srt").exists()
```

- [ ] **Step 2: 运行新测试，确认失败**

```bash
.venv/Scripts/python.exe -m pytest tests/test_cli.py::test_gen_voice_missing_script tests/test_cli.py::test_gen_voice_creates_mp3_and_srt -v
```

Expected: FAIL

- [ ] **Step 3: 替换 scripts/commands/gen_voice.py**

```python
"""physics gen-voice — 用 edge-tts 生成配音 voice.mp3 和字幕 voice.srt。"""
from pathlib import Path

import typer
from rich.console import Console

app = typer.Typer()
console = Console()


@app.callback(invoke_without_command=True)
def gen_voice(
    problem_id: str = typer.Option(..., "--id", help="题目 ID"),
    output_dir: str = typer.Option("output", help="输出根目录"),
    voice: str = typer.Option("zh-CN-XiaoxiaoNeural", help="edge-tts 声音名称"),
    rate: str = typer.Option("+0%", help="语速，如 '+10%' 或 '-5%'"),
):
    """用 edge-tts 将 script.md 生成配音 voice.mp3 + 字幕 voice.srt。"""
    from scripts.lib.tts import generate_voice_files

    script_path = Path(output_dir) / problem_id / "script.md"
    if not script_path.exists():
        console.print(f"[red]错误：找不到文案文件：{script_path}[/red]")
        console.print("[yellow]提示：请先运行 physics gen-script[/yellow]")
        raise typer.Exit(code=1)

    out_dir = Path(output_dir) / problem_id
    console.print(f"[bold]生成配音：{problem_id}[/bold]")
    console.print(f"声音：{voice}，语速：{rate}")

    mp3_path, srt_path = generate_voice_files(
        str(script_path),
        str(out_dir),
        voice=voice,
        rate=rate,
    )

    console.print(f"[green]✓ MP3：{mp3_path}[/green]")
    console.print(f"[green]✓ SRT：{srt_path}[/green]")
    console.print("[yellow]请试听 voice.mp3，满意后继续[/yellow]")
```

- [ ] **Step 4: 运行全部 test_cli.py**

```bash
.venv/Scripts/python.exe -m pytest tests/test_cli.py -v
```

Expected: 22 passed

- [ ] **Step 5: 提交**

```bash
git add scripts/commands/gen_voice.py tests/test_cli.py
git commit -m "feat: implement gen-voice command with edge-tts"
```

---

## Task 7: Manim 代码生成器 — manim_generator.py

**Files:**
- Create: `scripts/lib/manim_generator.py`
- Create: `tests/test_manim_generator.py`

- [ ] **Step 1: 写失败测试**

创建 `tests/test_manim_generator.py`：

```python
import ast
import pytest
from unittest.mock import MagicMock


MOCK_MANIM_CODE = '''"""Manim animation for problem 必修1-001."""
from manim import *

PHYSICS_BG = "#1a1a2e"
TEXT_COLOR = WHITE
FORMULA_COLOR = "#ffd700"
HIGHLIGHT_COLOR = "#e94560"
STEP_COLOR = "#00b4d8"
CN_FONT = "Microsoft YaHei"


class PhysicsScene(Scene):
    def setup(self):
        self.camera.background_color = PHYSICS_BG

    def cn_text(self, text, font_size=32, color=TEXT_COLOR):
        return Text(text, font=CN_FONT, font_size=font_size, color=color)

    def formula(self, tex, font_size=36, color=FORMULA_COLOR):
        return MathTex(tex, font_size=font_size, color=color)


class ProblemScene(PhysicsScene):
    def construct(self):
        title = self.cn_text("追及问题", font_size=40)
        self.play(Write(title))
        self.wait(1)
        self.play(FadeOut(title))
'''


def _make_mock_client(text: str):
    msg = MagicMock()
    msg.content = [MagicMock(text=text)]
    client = MagicMock()
    client.messages.create.return_value = msg
    return client


def test_generate_manim_code_returns_string():
    """generate_manim_code 应返回包含 ProblemScene 类的字符串。"""
    client = _make_mock_client(MOCK_MANIM_CODE)
    script_content = "## 开场\n[停顿0.5s]测试文案"
    problem = {"id": "必修1-001", "topic": "追及问题", "key_formula": ["s = v₀t + ½at²"]}

    from scripts.lib.manim_generator import generate_manim_code
    result = generate_manim_code(script_content, problem, client)

    assert isinstance(result, str)
    assert "ProblemScene" in result


def test_generate_manim_code_is_valid_python():
    """generate_manim_code 返回的代码应为有效的 Python 语法。"""
    client = _make_mock_client(MOCK_MANIM_CODE)

    from scripts.lib.manim_generator import generate_manim_code
    result = generate_manim_code("文案", {"id": "001", "topic": "追及", "key_formula": []}, client)

    # 不应抛出 SyntaxError
    try:
        ast.parse(result)
    except SyntaxError as e:
        pytest.fail(f"生成的代码语法错误：{e}")


def test_generate_manim_code_strips_markdown_fences():
    """generate_manim_code 应去掉 Claude 可能返回的 ```python ... ``` 围栏。"""
    fenced = f"```python\n{MOCK_MANIM_CODE}\n```"
    client = _make_mock_client(fenced)

    from scripts.lib.manim_generator import generate_manim_code
    result = generate_manim_code("文案", {"id": "001", "topic": "追及", "key_formula": []}, client)

    assert not result.startswith("```")
    assert not result.endswith("```")


def test_generate_manim_code_passes_problem_info():
    """generate_manim_code 应将题目关键信息传给 Claude。"""
    client = _make_mock_client(MOCK_MANIM_CODE)

    from scripts.lib.manim_generator import generate_manim_code
    generate_manim_code(
        "文案内容",
        {"id": "必修1-001", "topic": "追及问题UNIQUE_TOPIC", "key_formula": []},
        client,
    )

    call_str = str(client.messages.create.call_args)
    assert "UNIQUE_TOPIC" in call_str
```

- [ ] **Step 2: 运行测试，确认失败**

```bash
.venv/Scripts/python.exe -m pytest tests/test_manim_generator.py -v
```

Expected: `ImportError: No module named 'scripts.lib.manim_generator'`

- [ ] **Step 3: 创建 scripts/lib/manim_generator.py**

```python
"""用 Claude API 生成自包含的 Manim 动画代码 animation.py。"""
import re
from typing import Any

# 自包含的 Manim 场景基类（内嵌到每个生成文件，避免外部导入依赖）
MANIM_PREAMBLE = '''"""自动生成的 Manim 物理动画场景。"""
from manim import *

# ── 配色规范 ──────────────────────────────────────────────
PHYSICS_BG = "#1a1a2e"
TEXT_COLOR = WHITE
FORMULA_COLOR = "#ffd700"
HIGHLIGHT_COLOR = "#e94560"
STEP_COLOR = "#00b4d8"
CN_FONT = "Microsoft YaHei"


class PhysicsScene(Scene):
    """物理动画基类，统一配色和工具方法。"""

    def setup(self):
        self.camera.background_color = PHYSICS_BG

    def cn_text(self, text: str, font_size: int = 32, color=TEXT_COLOR) -> Text:
        return Text(text, font=CN_FONT, font_size=font_size, color=color)

    def formula(self, tex: str, font_size: int = 36, color=FORMULA_COLOR) -> MathTex:
        return MathTex(tex, font_size=font_size, color=color)

    def step_title(self, text: str) -> Text:
        return Text(text, font=CN_FONT, font_size=28, color=STEP_COLOR)

    def pause_for_tts(self, seconds: float = 0.5):
        self.wait(seconds)

    def highlight_formula(self, mob: MathTex):
        self.play(mob.animate.set_color(HIGHLIGHT_COLOR), run_time=0.3)
        self.wait(0.5)
        self.play(mob.animate.set_color(FORMULA_COLOR), run_time=0.3)

'''

MANIM_SYSTEM_PROMPT = """你是 Manim 动画代码生成专家，专门为高中物理视频制作动画场景。

## 规则
1. 输出纯 Python 代码，不加 Markdown 代码围栏（不要 ```python）
2. 必须定义名为 `ProblemScene` 的类，继承 `PhysicsScene`
3. 使用 `self.cn_text()` 创建中文文字，使用 `self.formula()` 创建公式
4. 使用 `self.pause_for_tts(秒数)` 对应脚本中的 [停顿Xs] 标记
5. 动画分段对应脚本的四个结构：开场→审题→解题→总结
6. 每步解题后 `self.clear()` 清除画面再进入下一步

## 布局规范
- 题目文字放左侧（LEFT*2），动画/图形放右侧（RIGHT*2）
- 步骤标题用 `self.step_title()` 放顶部
- 公式用金色 `self.formula()`，强调时调用 `self.highlight_formula()`

## 输出
只输出 `class ProblemScene(PhysicsScene):` 这个类的完整代码，不要输出 PhysicsScene 基类（已经预置在文件中）。"""


def _strip_fences(code: str) -> str:
    """去掉 Claude 可能返回的 ```python ... ``` 围栏。"""
    code = re.sub(r"^```(?:python)?\n?", "", code.strip())
    code = re.sub(r"\n?```$", "", code.strip())
    return code.strip()


def generate_manim_code(
    script_content: str,
    problem: dict,
    client: Any,
    model: str = "claude-sonnet-4-6",
) -> str:
    """
    调用 Claude API 生成自包含的 Manim 动画代码。

    Returns:
        完整的 animation.py 文件内容（含基类 + ProblemScene）
    """
    key_formulas = "\n".join(f"  - {f}" for f in problem.get("key_formula", []))
    user_message = f"""请为以下物理题生成 Manim 动画场景代码（只输出 ProblemScene 类）：

题目主题: {problem.get('topic', '')}
题目ID: {problem.get('id', '')}

关键公式（需要在动画中展示）:
{key_formulas or '（无）'}

视频文案（动画需与此对应）:
{script_content[:1500]}
"""
    response = client.messages.create(
        model=model,
        max_tokens=3000,
        system=MANIM_SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_message}],
    )
    scene_class_code = _strip_fences(response.content[0].text)
    # 组合：前置基类 + 生成的场景类
    return MANIM_PREAMBLE + scene_class_code
```

- [ ] **Step 4: 运行测试，确认通过**

```bash
.venv/Scripts/python.exe -m pytest tests/test_manim_generator.py -v
```

Expected: `4 passed`

- [ ] **Step 5: 提交**

```bash
git add scripts/lib/manim_generator.py tests/test_manim_generator.py
git commit -m "feat: add manim_generator for self-contained animation.py generation"
```

---

## Task 8: gen-manim 命令实现

**Files:**
- Modify: `scripts/commands/gen_manim.py`
- Modify: `tests/test_cli.py` (追加测试)

- [ ] **Step 1: 追加集成测试**

在 `tests/test_cli.py` 末尾追加：

```python
def test_gen_manim_missing_script(tmp_path):
    """gen-manim 找不到 script.md 时应以非零退出。"""
    result = runner.invoke(app, [
        "gen-manim",
        "--id", "必修1-001",
        "--output-dir", str(tmp_path / "output"),
        "--api-key", "fake",
    ])
    assert result.exit_code != 0


def test_gen_manim_creates_animation_py(tmp_path):
    """gen-manim 应在 output/<id>/ 生成 animation.py。"""
    import yaml
    from unittest.mock import MagicMock, patch

    # 准备 script.md
    script_dir = tmp_path / "output" / "必修1-001"
    script_dir.mkdir(parents=True)
    (script_dir / "script.md").write_text("## 开场\n测试文案", encoding="utf-8")

    # 准备 problem.yaml
    problems_dir = tmp_path / "problems" / "必修1" / "第一章-运动学"
    problems_dir.mkdir(parents=True)
    problem = {
        "id": "必修1-001", "topic": "追及", "key_formula": [],
        "status": "scripted", "chapter": "第一章 运动学",
    }
    (problems_dir / "必修1-001.yaml").write_text(
        yaml.dump(problem, allow_unicode=True), encoding="utf-8"
    )

    mock_code = "class ProblemScene(PhysicsScene):\n    def construct(self):\n        pass"
    mock_msg = MagicMock()
    mock_msg.content = [MagicMock(text=mock_code)]
    mock_client = MagicMock()
    mock_client.messages.create.return_value = mock_msg

    with patch("anthropic.Anthropic", return_value=mock_client):
        result = runner.invoke(app, [
            "gen-manim",
            "--id", "必修1-001",
            "--output-dir", str(tmp_path / "output"),
            "--problems-dir", str(tmp_path / "problems"),
            "--api-key", "fake-key",
        ])

    assert result.exit_code == 0
    assert (script_dir / "animation.py").exists()
```

- [ ] **Step 2: 运行新测试，确认失败**

```bash
.venv/Scripts/python.exe -m pytest tests/test_cli.py::test_gen_manim_missing_script tests/test_cli.py::test_gen_manim_creates_animation_py -v
```

Expected: FAIL

- [ ] **Step 3: 替换 scripts/commands/gen_manim.py**

```python
"""physics gen-manim — 调用 Claude 从 script.md 生成 Manim 动画代码 animation.py。"""
import os
from pathlib import Path

import typer
from rich.console import Console

app = typer.Typer()
console = Console()


@app.callback(invoke_without_command=True)
def gen_manim(
    problem_id: str = typer.Option(..., "--id", help="题目 ID"),
    output_dir: str = typer.Option("output", help="输出根目录"),
    problems_dir: str = typer.Option("problems", help="题库根目录"),
    api_key: str = typer.Option("", "--api-key", envvar="ANTHROPIC_API_KEY"),
    model: str = typer.Option("claude-sonnet-4-6", help="Claude 模型"),
):
    """根据 script.md 调用 Claude 生成自包含 Manim 动画代码 animation.py。"""
    from scripts.lib.manim_generator import generate_manim_code
    from scripts.lib.problem_loader import load_problem, update_problem_status

    script_path = Path(output_dir) / problem_id / "script.md"
    if not script_path.exists():
        console.print(f"[red]错误：找不到文案文件：{script_path}[/red]")
        console.print("[yellow]提示：请先运行 physics gen-script[/yellow]")
        raise typer.Exit(code=1)

    key = api_key or os.environ.get("ANTHROPIC_API_KEY", "")
    if not key:
        console.print("[red]错误：未设置 ANTHROPIC_API_KEY[/red]")
        raise typer.Exit(code=1)

    try:
        problem = load_problem(problem_id, problems_dir)
    except FileNotFoundError as e:
        console.print(f"[red]错误：{e}[/red]")
        raise typer.Exit(code=1)

    import anthropic
    client = anthropic.Anthropic(api_key=key)

    script_content = script_path.read_text(encoding="utf-8")
    console.print(f"[bold]生成 Manim 代码：{problem_id}[/bold]")
    manim_code = generate_manim_code(script_content, problem, client, model)

    out_dir = Path(output_dir) / problem_id
    animation_path = out_dir / "animation.py"
    animation_path.write_text(manim_code, encoding="utf-8")

    update_problem_status(problem_id, "animated", problems_dir)
    console.print(f"[green]✓ 动画代码已生成：{animation_path}[/green]")
    console.print("[yellow]请审阅 animation.py 后运行 physics render[/yellow]")
```

- [ ] **Step 4: 运行全部 test_cli.py**

```bash
.venv/Scripts/python.exe -m pytest tests/test_cli.py -v
```

Expected: 24 passed

- [ ] **Step 5: 提交**

```bash
git add scripts/commands/gen_manim.py tests/test_cli.py
git commit -m "feat: implement gen-manim command with Claude API"
```

---

## Task 9: render 命令实现

**Files:**
- Modify: `scripts/commands/render.py`
- Modify: `tests/test_cli.py` (追加测试)

- [ ] **Step 1: 追加集成测试**

在 `tests/test_cli.py` 末尾追加：

```python
def test_render_missing_animation_py(tmp_path):
    """render 找不到 animation.py 时应以非零退出。"""
    result = runner.invoke(app, [
        "render",
        "--id", "必修1-001",
        "--output-dir", str(tmp_path / "output"),
    ])
    assert result.exit_code != 0


def test_render_manim_not_found(tmp_path):
    """render 找不到 manim 可执行文件时应报友好错误。"""
    from unittest.mock import patch
    import subprocess

    anim_dir = tmp_path / "output" / "必修1-001"
    anim_dir.mkdir(parents=True)
    (anim_dir / "animation.py").write_text("# placeholder", encoding="utf-8")

    with patch("shutil.which", return_value=None):
        result = runner.invoke(app, [
            "render",
            "--id", "必修1-001",
            "--output-dir", str(tmp_path / "output"),
        ])

    assert result.exit_code != 0
    assert "manim" in result.output.lower()
```

- [ ] **Step 2: 运行新测试，确认失败**

```bash
.venv/Scripts/python.exe -m pytest tests/test_cli.py::test_render_missing_animation_py tests/test_cli.py::test_render_manim_not_found -v
```

Expected: FAIL

- [ ] **Step 3: 替换 scripts/commands/render.py**

```python
"""physics render — 运行 Manim 渲染 animation.py → animation.mp4。"""
import shutil
import subprocess
from pathlib import Path

import typer
from rich.console import Console

app = typer.Typer()
console = Console()

# Manim 质量参数映射
QUALITY_MAP = {"l": "480p15", "m": "720p30", "h": "1080p60"}


@app.callback(invoke_without_command=True)
def render(
    problem_id: str = typer.Option(..., "--id", help="题目 ID"),
    output_dir: str = typer.Option("output", help="输出根目录"),
    quality: str = typer.Option("l", "--quality", "-q", help="渲染质量：l/m/h (480p/720p/1080p)"),
):
    """运行 Manim 渲染 animation.py → animation.mp4。"""
    out_dir = Path(output_dir) / problem_id
    animation_py = out_dir / "animation.py"

    if not animation_py.exists():
        console.print(f"[red]错误：找不到动画文件：{animation_py}[/red]")
        console.print("[yellow]提示：请先运行 physics gen-manim[/yellow]")
        raise typer.Exit(code=1)

    if not shutil.which("manim"):
        console.print("[red]错误：找不到 manim 命令，请先安装 Manim Community[/red]")
        console.print("[dim]安装：pip install manim[/dim]")
        raise typer.Exit(code=1)

    media_dir = out_dir / "media"
    console.print(f"[bold]渲染动画：{problem_id} (质量: {quality})[/bold]")

    result = subprocess.run(
        [
            "manim", "render",
            "-q", quality,
            "--media_dir", str(media_dir),
            str(animation_py),
            "ProblemScene",
        ],
        capture_output=True,
        text=True,
    )

    if result.returncode != 0:
        console.print(f"[red]Manim 渲染失败：[/red]")
        console.print(result.stderr[-2000:])  # 最后2000字符
        raise typer.Exit(code=1)

    # 查找生成的 MP4
    quality_dir = QUALITY_MAP.get(quality, "480p15")
    mp4_candidates = list(media_dir.rglob("ProblemScene.mp4"))
    if not mp4_candidates:
        console.print(f"[red]错误：Manim 渲染完成但找不到输出 MP4[/red]")
        raise typer.Exit(code=1)

    dest = out_dir / "animation.mp4"
    shutil.copy(mp4_candidates[0], dest)
    console.print(f"[green]✓ 动画已渲染：{dest}[/green]")
    console.print("[yellow]请预览 animation.mp4，满意后运行 physics compose[/yellow]")
```

- [ ] **Step 4: 运行全部 test_cli.py**

```bash
.venv/Scripts/python.exe -m pytest tests/test_cli.py -v
```

Expected: 26 passed

- [ ] **Step 5: 提交**

```bash
git add scripts/commands/render.py tests/test_cli.py
git commit -m "feat: implement render command with manim subprocess"
```

---

## Task 10: compose 命令实现

**Files:**
- Modify: `scripts/commands/compose.py`
- Modify: `tests/test_cli.py` (追加测试)

- [ ] **Step 1: 追加集成测试**

在 `tests/test_cli.py` 末尾追加：

```python
def test_compose_missing_video(tmp_path):
    """compose 找不到 animation.mp4 时应以非零退出。"""
    # 只有 voice.mp3，没有 animation.mp4
    out_dir = tmp_path / "output" / "必修1-001"
    out_dir.mkdir(parents=True)
    (out_dir / "voice.mp3").write_bytes(b"fake")

    result = runner.invoke(app, [
        "compose",
        "--id", "必修1-001",
        "--output-dir", str(tmp_path / "output"),
    ])
    assert result.exit_code != 0


def test_compose_missing_audio(tmp_path):
    """compose 找不到 voice.mp3 时应以非零退出。"""
    out_dir = tmp_path / "output" / "必修1-001"
    out_dir.mkdir(parents=True)
    (out_dir / "animation.mp4").write_bytes(b"fake")

    result = runner.invoke(app, [
        "compose",
        "--id", "必修1-001",
        "--output-dir", str(tmp_path / "output"),
    ])
    assert result.exit_code != 0


def test_compose_ffmpeg_not_found(tmp_path):
    """compose 找不到 ffmpeg 时应报友好错误。"""
    from unittest.mock import patch

    out_dir = tmp_path / "output" / "必修1-001"
    out_dir.mkdir(parents=True)
    (out_dir / "animation.mp4").write_bytes(b"fake")
    (out_dir / "voice.mp3").write_bytes(b"fake")

    with patch("shutil.which", return_value=None):
        result = runner.invoke(app, [
            "compose",
            "--id", "必修1-001",
            "--output-dir", str(tmp_path / "output"),
        ])

    assert result.exit_code != 0
    assert "ffmpeg" in result.output.lower()
```

- [ ] **Step 2: 运行新测试，确认失败**

```bash
.venv/Scripts/python.exe -m pytest tests/test_cli.py::test_compose_missing_video tests/test_cli.py::test_compose_missing_audio tests/test_cli.py::test_compose_ffmpeg_not_found -v
```

Expected: FAIL（存根直接退出0）

- [ ] **Step 3: 替换 scripts/commands/compose.py**

```python
"""physics compose — 用 ffmpeg 合并 animation.mp4 + voice.mp3 → final.mp4。"""
import shutil
import subprocess
from pathlib import Path

import typer
from rich.console import Console

app = typer.Typer()
console = Console()


@app.callback(invoke_without_command=True)
def compose(
    problem_id: str = typer.Option(..., "--id", help="题目 ID"),
    output_dir: str = typer.Option("output", help="输出根目录"),
):
    """用 ffmpeg 合并 animation.mp4 + voice.mp3 → final.mp4。"""
    out_dir = Path(output_dir) / problem_id
    video_path = out_dir / "animation.mp4"
    audio_path = out_dir / "voice.mp3"
    final_path = out_dir / "final.mp4"

    if not video_path.exists():
        console.print(f"[red]错误：找不到动画文件：{video_path}[/red]")
        console.print("[yellow]提示：请先运行 physics render[/yellow]")
        raise typer.Exit(code=1)

    if not audio_path.exists():
        console.print(f"[red]错误：找不到配音文件：{audio_path}[/red]")
        console.print("[yellow]提示：请先运行 physics gen-voice[/yellow]")
        raise typer.Exit(code=1)

    if not shutil.which("ffmpeg"):
        console.print("[red]错误：找不到 ffmpeg 命令，请先安装 ffmpeg[/red]")
        console.print("[dim]安装（Windows）：winget install ffmpeg[/dim]")
        raise typer.Exit(code=1)

    console.print(f"[bold]合成视频：{problem_id}[/bold]")
    result = subprocess.run(
        [
            "ffmpeg", "-y",
            "-i", str(video_path),
            "-i", str(audio_path),
            "-c:v", "copy",
            "-c:a", "aac",
            "-shortest",
            str(final_path),
        ],
        capture_output=True,
        text=True,
    )

    if result.returncode != 0:
        console.print("[red]ffmpeg 合成失败：[/red]")
        console.print(result.stderr[-1000:])
        raise typer.Exit(code=1)

    console.print(f"[green]✓ 成品视频：{final_path}[/green]")
    console.print("[yellow]请预览 final.mp4，满意后运行 physics publish[/yellow]")
```

- [ ] **Step 4: 运行全部 test_cli.py**

```bash
.venv/Scripts/python.exe -m pytest tests/test_cli.py -v
```

Expected: 29 passed

- [ ] **Step 5: 提交**

```bash
git add scripts/commands/compose.py tests/test_cli.py
git commit -m "feat: implement compose command with ffmpeg"
```

---

## Task 11: E2E 冒烟测试 + pipeline 编排 + 推送

**Files:**
- Create: `tests/test_e2e_content.py`
- Modify: `scripts/pipeline.py`

- [ ] **Step 1: 创建 E2E 冒烟测试**

创建 `tests/test_e2e_content.py`：

```python
"""端到端冒烟测试：gen-script → gen-voice（全 mock，不依赖网络）。"""
import json
import yaml
import pytest
from pathlib import Path
from unittest.mock import MagicMock, patch
from typer.testing import CliRunner
from scripts.physics import app

runner = CliRunner()


def _make_problem(tmp_path) -> Path:
    """在 tmp_path 中创建测试 problem.yaml，返回 problems_dir。"""
    problems_dir = tmp_path / "problems"
    d = problems_dir / "必修1" / "第一章-运动学"
    d.mkdir(parents=True)
    problem = {
        "id": "必修1-001",
        "chapter": "第一章 运动学",
        "topic": "匀加速追及",
        "difficulty": 3,
        "problem_text": "摩托车从静止出发以a=3m/s²加速，求追及时间。",
        "solution_steps": [{"step": "设追及时间t", "content": ""}],
        "key_formula": ["s = v₀t + ½at²"],
        "key_points": ["追及问题"],
        "status": "pending",
        "created_at": "2026-04-11",
        "published_at": None,
        "bilibili_bvid": None,
        "douyin_vid": None,
    }
    (d / "必修1-001.yaml").write_text(
        yaml.dump(problem, allow_unicode=True), encoding="utf-8"
    )
    return problems_dir


MOCK_SCRIPT = """---
problem_id: 必修1-001
tts_voice: zh-CN-XiaoxiaoNeural
tts_rate: "+0%"
estimated_duration: "5min"
---

## 开场（0-15s）

[停顿0.5s]这道追及题，90%同学会犯错——[停顿1s]

## 总结（300-360s）

[强调]追及问题，位移相等是关键[/强调]。[停顿1s]
"""


def test_gen_script_to_gen_voice_e2e(tmp_path):
    """完整流程：gen-script → gen-voice（全 mock）。"""
    problems_dir = _make_problem(tmp_path)
    output_dir = tmp_path / "output"

    # Mock Claude API for gen-script
    mock_script_msg = MagicMock()
    mock_script_msg.content = [MagicMock(text=MOCK_SCRIPT)]
    mock_client = MagicMock()
    mock_client.messages.create.return_value = mock_script_msg

    with patch("anthropic.Anthropic", return_value=mock_client):
        result = runner.invoke(app, [
            "gen-script",
            "--id", "必修1-001",
            "--problems-dir", str(problems_dir),
            "--output-dir", str(output_dir),
            "--api-key", "fake-key",
        ])
    assert result.exit_code == 0, result.output
    script_path = output_dir / "必修1-001" / "script.md"
    assert script_path.exists()

    # Mock edge-tts for gen-voice
    async def mock_stream():
        yield {"type": "audio", "data": b"fake_mp3"}
        yield {"type": "WordBoundary", "offset": 0, "duration": 100000, "text": "追及"}

    mock_communicate = MagicMock()
    mock_communicate.stream = mock_stream
    mock_submaker = MagicMock()
    mock_submaker.get_srt.return_value = "1\n00:00:00,000 --> 00:00:00,100\n追及\n\n"

    with patch("edge_tts.Communicate", return_value=mock_communicate), \
         patch("edge_tts.SubMaker", return_value=mock_submaker):
        result = runner.invoke(app, [
            "gen-voice",
            "--id", "必修1-001",
            "--output-dir", str(output_dir),
        ])
    assert result.exit_code == 0, result.output
    assert (output_dir / "必修1-001" / "voice.mp3").exists()
    assert (output_dir / "必修1-001" / "voice.srt").exists()

    # 验证 problem.yaml status 已更新为 scripted
    import yaml as yaml_module
    problem_yaml = list((problems_dir).rglob("必修1-001.yaml"))[0]
    data = yaml_module.safe_load(problem_yaml.read_text(encoding="utf-8"))
    assert data["status"] == "scripted"
```

- [ ] **Step 2: 运行 E2E 测试**

```bash
.venv/Scripts/python.exe -m pytest tests/test_e2e_content.py -v
```

Expected: `1 passed`

- [ ] **Step 3: 运行全部测试，确认无回归**

```bash
.venv/Scripts/python.exe -m pytest tests/ -v
```

Expected: 所有测试全部通过（约 50+ 个）

- [ ] **Step 4: 更新 scripts/pipeline.py，编排阶段 4-9**

```python
"""physics pipeline — 批量运行连续阶段的编排器。"""
import os
from pathlib import Path

import typer
from rich.console import Console

app = typer.Typer()
console = Console()

STAGE_NAMES = {
    1: "scrape", 2: "curate", 3: "new-problem",
    4: "gen-script", 5: "edit-script", 6: "gen-manim",
    7: "render", 8: "gen-voice", 9: "compose", 10: "publish",
}


@app.command()
def pipeline(
    problem_id: str = typer.Option(..., "--problem-id", help="单题 ID，如 '必修1-001'"),
    from_stage: int = typer.Option(4, "--from-stage", help="从第几阶段开始（4-9）"),
    to_stage: int = typer.Option(9, "--to-stage", help="到第几阶段结束（4-9）"),
    auto_approve: bool = typer.Option(False, "--auto-approve", help="跳过所有人工干预点"),
    problems_dir: str = typer.Option("problems", help="题库根目录"),
    output_dir: str = typer.Option("output", help="输出根目录"),
    api_key: str = typer.Option("", "--api-key", envvar="ANTHROPIC_API_KEY"),
):
    """运行单题的连续制作阶段（默认阶段4-9：文案→合成）。

    阶段编号：
      4=gen-script  5=edit-script  6=gen-manim
      7=render      8=gen-voice    9=compose
    """
    from typer.testing import CliRunner
    from scripts.physics import app as physics_app

    runner = CliRunner()
    key = api_key or os.environ.get("ANTHROPIC_API_KEY", "")

    stage_commands = {
        4: ["gen-script", "--id", problem_id, "--problems-dir", problems_dir,
            "--output-dir", output_dir, "--api-key", key],
        5: ["edit-script", "--id", problem_id, "--output-dir", output_dir,
            "--auto-approve", "--api-key", key] if auto_approve else None,
        6: ["gen-manim", "--id", problem_id, "--output-dir", output_dir,
            "--problems-dir", problems_dir, "--api-key", key],
        7: ["render", "--id", problem_id, "--output-dir", output_dir],
        8: ["gen-voice", "--id", problem_id, "--output-dir", output_dir],
        9: ["compose", "--id", problem_id, "--output-dir", output_dir],
    }

    for stage_num in range(from_stage, to_stage + 1):
        stage_name = STAGE_NAMES.get(stage_num, f"stage-{stage_num}")
        cmd = stage_commands.get(stage_num)

        if cmd is None:
            console.print(f"[dim]阶段 {stage_num} ({stage_name})：已跳过（--auto-approve 未启用）[/dim]")
            continue

        console.print(f"\n[bold cyan]── 阶段 {stage_num}：{stage_name} ──[/bold cyan]")
        result = runner.invoke(physics_app, cmd)

        if result.exit_code != 0:
            console.print(f"[red]阶段 {stage_num} 失败，流水线终止[/red]")
            console.print(result.output)
            raise typer.Exit(code=1)

        console.print(result.output.strip())

        if not auto_approve and stage_num < to_stage:
            if not typer.confirm(f"阶段 {stage_num} 完成，继续阶段 {stage_num + 1}？"):
                console.print("[yellow]已暂停，稍后可用 --from-stage 继续[/yellow]")
                raise typer.Exit(code=0)

    console.print(f"\n[green]✓ 流水线完成（阶段 {from_stage}→{to_stage}）[/green]")
```

- [ ] **Step 5: 运行全部测试确认无回归**

```bash
.venv/Scripts/python.exe -m pytest tests/ -v
```

Expected: 所有测试通过

- [ ] **Step 6: 提交**

```bash
git add tests/test_e2e_content.py scripts/pipeline.py
git commit -m "test: add e2e content pipeline smoke test; feat: implement pipeline orchestration for stages 4-9"
```

- [ ] **Step 7: 推送**

```bash
git push origin main
```

Expected: 推送成功

---

## 自检结果

覆盖 spec 各项需求：
- [x] 阶段4 `physics gen-script`：Task 2-3（Claude API → script.md）
- [x] 阶段5 `physics edit-script`：Task 4（润色 + unified diff）
- [x] 阶段6 `physics gen-manim`：Task 7-8（Claude API → 自包含 animation.py）
- [x] 阶段7 `physics render`：Task 9（manim subprocess，找不到时友好报错）
- [x] 阶段8 `physics gen-voice`：Task 5-6（edge-tts MP3+SRT）
- [x] 阶段9 `physics compose`：Task 10（ffmpeg，找不到时友好报错）
- [x] problem.yaml status 字段更新：Task 1（update_problem_status）
- [x] 所有命令用 @app.callback + --id Option 模式（兼容 add_typer）
- [x] render/compose 外部依赖缺失时友好退出不崩溃
- [x] 每步均有 TDD（先写失败测试）
- [x] 每步均有 commit
- [x] E2E 全 mock 测试，不依赖网络和外部工具

**Plan 4（多平台发布：`physics publish`）将在本计划完成后编写。**

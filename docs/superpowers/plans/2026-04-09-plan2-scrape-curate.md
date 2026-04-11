# 资料抓取与习题评选 Implementation Plan

> ✅ **COMPLETED 2026-04-11** — 全部 8 个 Task 已完成，35 个测试全部通过，已推送至 main 分支。
> 实现偏差记录：所有命令改用 `@app.callback(invoke_without_command=True)` + `--id/--chapter` Option（替代 `typer.Argument`），因 `add_typer` 模式下 positional arg 不可用。

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 实现 `physics scrape` 和 `physics curate` 两个命令的完整功能，以及 `physics new-problem` 的从候选导入功能，让流水线的前三阶段可以端到端运行。

**Architecture:** `scrape` 从 sources.yaml 配置的来源（本地 Markdown 目录 / PDF 文件）读取习题，输出标准化 JSON 到 `raw/<章节>/`；`curate` 读取 `raw/` 中的 JSON，调用 Claude API 按五维评分标准评选，输出 `candidates/<章节>-candidates.yaml`；`new-problem` 从 candidates.yaml 中选中的条目生成 `problems/<章节>/<id>.yaml`。每个命令都是独立模块，通过文件传递状态。

**Tech Stack:** Python 3.11+, Typer, PyYAML, pdfplumber, anthropic SDK, rich (进度显示)

---

## 文件结构

```
scripts/
├── commands/
│   ├── scrape.py          # Modify: 实现 scrape 命令（现为存根）
│   ├── curate.py          # Modify: 实现 curate 命令（现为存根）
│   └── new_problem.py     # Modify: 实现 new-problem 命令（现为存根）
├── lib/
│   ├── __init__.py        # Create: 空文件
│   ├── sources.py         # Create: 读取解析 sources.yaml
│   ├── scraper_pdf.py     # Create: PDF 抓取逻辑
│   ├── scraper_dir.py     # Create: 本地目录 Markdown 抓取逻辑
│   └── curator.py         # Create: Claude API 评选逻辑
tests/
├── test_cli.py            # 已存在，不修改
├── test_sources.py        # Create: 测试 sources.py
├── test_scraper_dir.py    # Create: 测试目录抓取
├── test_scraper_pdf.py    # Create: 测试 PDF 抓取（mock pdfplumber）
├── test_curator.py        # Create: 测试 curator（mock Anthropic API）
└── test_new_problem.py    # Create: 测试 new-problem 命令
fixtures/
└── exercises/             # Create: 测试用 Markdown 题目文件
    └── sample_problem.md
```

---

## Task 1: 共享库基础 — sources.py

**Files:**
- Create: `scripts/lib/__init__.py`
- Create: `scripts/lib/sources.py`
- Create: `tests/test_sources.py`

- [ ] **Step 1: 写失败测试**

创建 `tests/test_sources.py`：

```python
import pytest
import yaml
from pathlib import Path


def test_load_sources_returns_list(tmp_path):
    """load_sources 应返回 sources 列表。"""
    config = {
        "sources": [
            {"id": "test_pdf", "type": "pdf", "enabled": True, "path": "a.pdf"},
            {"id": "test_dir", "type": "directory", "enabled": False, "path": "b/"},
        ],
        "output_dir": "raw/",
        "candidates_dir": "candidates/",
    }
    cfg_file = tmp_path / "sources.yaml"
    cfg_file.write_text(yaml.dump(config, allow_unicode=True))

    from scripts.lib.sources import load_sources
    result = load_sources(str(cfg_file))

    assert len(result["sources"]) == 2
    assert result["output_dir"] == "raw/"
    assert result["candidates_dir"] == "candidates/"


def test_get_enabled_sources(tmp_path):
    """get_enabled_sources 只返回 enabled=True 的来源。"""
    config = {
        "sources": [
            {"id": "s1", "type": "pdf", "enabled": True, "path": "a.pdf"},
            {"id": "s2", "type": "directory", "enabled": False, "path": "b/"},
            {"id": "s3", "type": "directory", "enabled": True, "path": "c/"},
        ],
        "output_dir": "raw/",
        "candidates_dir": "candidates/",
    }
    cfg_file = tmp_path / "sources.yaml"
    cfg_file.write_text(yaml.dump(config, allow_unicode=True))

    from scripts.lib.sources import load_sources, get_enabled_sources
    cfg = load_sources(str(cfg_file))
    enabled = get_enabled_sources(cfg)

    assert len(enabled) == 2
    assert all(s["enabled"] for s in enabled)


def test_load_sources_file_not_found():
    """sources.yaml 不存在时抛出 FileNotFoundError。"""
    from scripts.lib.sources import load_sources
    with pytest.raises(FileNotFoundError):
        load_sources("nonexistent_sources.yaml")
```

- [ ] **Step 2: 运行测试，确认失败**

```bash
cd "d:/中国高中物理人教版解题范式"
.venv/Scripts/python.exe -m pytest tests/test_sources.py -v
```

Expected: `ImportError: No module named 'scripts.lib'`

- [ ] **Step 3: 创建 scripts/lib/__init__.py**（空文件）

- [ ] **Step 4: 创建 scripts/lib/sources.py**

```python
"""读取和解析 sources.yaml 配置文件。"""
from pathlib import Path
from typing import Any

import yaml


def load_sources(config_path: str = "sources.yaml") -> dict[str, Any]:
    """读取 sources.yaml，返回完整配置字典。"""
    path = Path(config_path)
    if not path.exists():
        raise FileNotFoundError(f"sources.yaml not found: {config_path}")
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def get_enabled_sources(config: dict[str, Any]) -> list[dict[str, Any]]:
    """返回所有 enabled=True 的来源列表。"""
    return [s for s in config.get("sources", []) if s.get("enabled", False)]
```

- [ ] **Step 5: 运行测试，确认通过**

```bash
.venv/Scripts/python.exe -m pytest tests/test_sources.py -v
```

Expected: `3 passed`

- [ ] **Step 6: 提交**

```bash
git add scripts/lib/ tests/test_sources.py
git commit -m "feat: add sources.py config loader"
```

---

## Task 2: 本地目录抓取器 — scraper_dir.py

**Files:**
- Create: `scripts/lib/scraper_dir.py`
- Create: `tests/test_scraper_dir.py`
- Create: `fixtures/exercises/sample_problem.md`

- [ ] **Step 1: 创建测试 fixture**

创建目录 `fixtures/exercises/`。

创建 `fixtures/exercises/sample_problem.md`：

```markdown
# 匀加速直线运动追及问题

一辆摩托车从静止开始以加速度 a=3 m/s² 做匀加速直线运动。
同时，一辆卡车以速度 v=12 m/s 做匀速直线运动，
摩托车在卡车后方 s₀=20 m 处出发。
求：摩托车追上卡车所需时间。

## 答案

设追及时间为 t，两车位移相等时追上：
s_摩托 = s_卡车 + 20
½at² = vt + 20
解得 t = 10s
```

- [ ] **Step 2: 写失败测试**

创建 `tests/test_scraper_dir.py`：

```python
import json
import pytest
from pathlib import Path


def test_scrape_directory_returns_problems(tmp_path):
    """scrape_directory 应返回包含所有 .md 文件内容的列表。"""
    ex_dir = tmp_path / "exercises"
    ex_dir.mkdir()
    (ex_dir / "problem1.md").write_text("# 题目1\n一道匀加速题目。", encoding="utf-8")
    (ex_dir / "problem2.md").write_text("# 题目2\n一道自由落体题目。", encoding="utf-8")

    from scripts.lib.scraper_dir import scrape_directory
    results = scrape_directory(str(ex_dir), source_id="test_dir", chapter="第一章 运动学")

    assert len(results) == 2
    assert all(r["source_id"] == "test_dir" for r in results)
    assert all(r["chapter"] == "第一章 运动学" for r in results)
    assert all("raw_text" in r for r in results)
    assert all("scraped_at" in r for r in results)


def test_scrape_directory_raw_text_content(tmp_path):
    """raw_text 应包含文件的完整内容。"""
    ex_dir = tmp_path / "exercises"
    ex_dir.mkdir()
    content = "# 追及问题\n\n摩托车从静止出发..."
    (ex_dir / "chase.md").write_text(content, encoding="utf-8")

    from scripts.lib.scraper_dir import scrape_directory
    results = scrape_directory(str(ex_dir), source_id="s", chapter="第一章")

    assert results[0]["raw_text"] == content


def test_scrape_directory_empty_dir(tmp_path):
    """空目录应返回空列表。"""
    ex_dir = tmp_path / "empty"
    ex_dir.mkdir()

    from scripts.lib.scraper_dir import scrape_directory
    results = scrape_directory(str(ex_dir), source_id="s", chapter="第一章")

    assert results == []


def test_scrape_directory_nonexistent_raises(tmp_path):
    """目录不存在时抛出 FileNotFoundError。"""
    from scripts.lib.scraper_dir import scrape_directory
    with pytest.raises(FileNotFoundError):
        scrape_directory(str(tmp_path / "no_such_dir"), source_id="s", chapter="c")


def test_save_raw_problems_creates_json_files(tmp_path):
    """save_raw_problems 应将每道题保存为 JSON 文件。"""
    problems = [
        {"source_id": "s", "chapter": "第一章", "raw_text": "题目1", "scraped_at": "2026-04-09T10:00:00"},
        {"source_id": "s", "chapter": "第一章", "raw_text": "题目2", "scraped_at": "2026-04-09T10:00:01"},
    ]
    out_dir = tmp_path / "raw" / "第一章-运动学"

    from scripts.lib.scraper_dir import save_raw_problems
    saved = save_raw_problems(problems, str(out_dir))

    assert len(saved) == 2
    assert out_dir.exists()
    json_files = list(out_dir.glob("*.json"))
    assert len(json_files) == 2
    for f in json_files:
        data = json.loads(f.read_text(encoding="utf-8"))
        assert "raw_text" in data
```

- [ ] **Step 3: 运行测试，确认失败**

```bash
.venv/Scripts/python.exe -m pytest tests/test_scraper_dir.py -v
```

Expected: `ImportError: No module named 'scripts.lib.scraper_dir'`

- [ ] **Step 4: 创建 scripts/lib/scraper_dir.py**

```python
"""本地 Markdown 目录抓取器：读取 resources/exercises/ 下的 .md 文件。"""
import json
from datetime import datetime
from pathlib import Path


def scrape_directory(
    dir_path: str,
    source_id: str,
    chapter: str,
) -> list[dict]:
    """
    读取目录下所有 .md 文件，返回原始题目列表。

    Returns:
        list of dicts with keys: source_id, chapter, raw_text, source_ref, scraped_at
    """
    path = Path(dir_path)
    if not path.exists():
        raise FileNotFoundError(f"Directory not found: {dir_path}")

    problems = []
    for md_file in sorted(path.glob("*.md")):
        raw_text = md_file.read_text(encoding="utf-8")
        problems.append({
            "source_id": source_id,
            "source_ref": md_file.name,
            "chapter": chapter,
            "raw_text": raw_text,
            "scraped_at": datetime.now().isoformat(timespec="seconds"),
        })
    return problems


def save_raw_problems(problems: list[dict], out_dir: str) -> list[str]:
    """
    将原始题目列表保存为 JSON 文件到 out_dir。

    Returns:
        list of saved file paths
    """
    out_path = Path(out_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    saved = []
    for i, problem in enumerate(problems):
        filename = f"{i:04d}.json"
        file_path = out_path / filename
        file_path.write_text(
            json.dumps(problem, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        saved.append(str(file_path))
    return saved
```

- [ ] **Step 5: 运行测试，确认通过**

```bash
.venv/Scripts/python.exe -m pytest tests/test_scraper_dir.py -v
```

Expected: `5 passed`

- [ ] **Step 6: 提交**

```bash
git add scripts/lib/scraper_dir.py tests/test_scraper_dir.py fixtures/
git commit -m "feat: add directory scraper for local Markdown exercises"
```

---

## Task 3: PDF 抓取器 — scraper_pdf.py

**Files:**
- Create: `scripts/lib/scraper_pdf.py`
- Create: `tests/test_scraper_pdf.py`

- [ ] **Step 1: 安装 pdfplumber**

```bash
cd "d:/中国高中物理人教版解题范式"
.venv/Scripts/pip.exe install pdfplumber
```

Expected: `Successfully installed pdfplumber-...`

- [ ] **Step 2: 写失败测试**

创建 `tests/test_scraper_pdf.py`：

```python
import json
import pytest
from pathlib import Path
from unittest.mock import MagicMock, patch


def test_scrape_pdf_calls_pdfplumber(tmp_path):
    """scrape_pdf 应调用 pdfplumber 读取指定页范围。"""
    mock_page = MagicMock()
    mock_page.extract_text.return_value = "例题1 一辆汽车以加速度a=2m/s²出发..."
    mock_pdf = MagicMock()
    mock_pdf.pages = [mock_page, mock_page]
    mock_pdf.__enter__ = lambda s: s
    mock_pdf.__exit__ = MagicMock(return_value=False)

    with patch("pdfplumber.open", return_value=mock_pdf):
        from scripts.lib.scraper_pdf import scrape_pdf
        results = scrape_pdf(
            pdf_path="fake.pdf",
            source_id="local_pdf",
            chapter="第一章 运动学",
            page_start=1,
            page_end=2,
        )

    assert len(results) > 0
    assert all(r["source_id"] == "local_pdf" for r in results)
    assert all(r["chapter"] == "第一章 运动学" for r in results)


def test_scrape_pdf_extracts_problems_by_keyword(tmp_path):
    """scrape_pdf 应识别含'例题'或'习题'关键词的段落为题目。"""
    page_text = """
第一章 运动学

例题1 一辆汽车从静止出发以a=2m/s²加速。求10s末的速度。

解：v = v₀ + at = 0 + 2×10 = 20 m/s

例题2 自由落体从h=45m高处落下，求落地时间。

解：h = ½gt²，t = 3s
"""
    mock_page = MagicMock()
    mock_page.extract_text.return_value = page_text
    mock_pdf = MagicMock()
    mock_pdf.pages = [mock_page]
    mock_pdf.__enter__ = lambda s: s
    mock_pdf.__exit__ = MagicMock(return_value=False)

    with patch("pdfplumber.open", return_value=mock_pdf):
        from scripts.lib.scraper_pdf import scrape_pdf
        results = scrape_pdf(
            pdf_path="fake.pdf",
            source_id="local_pdf",
            chapter="第一章 运动学",
            page_start=1,
            page_end=1,
        )

    assert len(results) == 2
    assert "例题1" in results[0]["raw_text"]
    assert "例题2" in results[1]["raw_text"]


def test_scrape_pdf_file_not_found():
    """PDF 文件不存在时抛出 FileNotFoundError。"""
    from scripts.lib.scraper_pdf import scrape_pdf
    with pytest.raises(FileNotFoundError):
        scrape_pdf(
            pdf_path="nonexistent.pdf",
            source_id="s",
            chapter="c",
            page_start=1,
            page_end=5,
        )
```

- [ ] **Step 3: 运行测试，确认失败**

```bash
.venv/Scripts/python.exe -m pytest tests/test_scraper_pdf.py -v
```

Expected: `ImportError: No module named 'scripts.lib.scraper_pdf'`

- [ ] **Step 4: 创建 scripts/lib/scraper_pdf.py**

```python
"""PDF 教材抓取器：用 pdfplumber 提取习题文本。"""
import re
from datetime import datetime
from pathlib import Path

import pdfplumber

# 识别题目开头的关键词（匹配"例题"、"习题"、"练习"后跟数字）
PROBLEM_KEYWORDS = re.compile(r"^(例题|习题|练习题?)\s*\d+", re.MULTILINE)


def scrape_pdf(
    pdf_path: str,
    source_id: str,
    chapter: str,
    page_start: int,
    page_end: int,
) -> list[dict]:
    """
    从 PDF 文件的指定页范围提取习题。

    Args:
        pdf_path: PDF 文件路径
        source_id: sources.yaml 中的 source id
        chapter: 章节名称
        page_start: 起始页（1-based）
        page_end: 结束页（1-based，含）

    Returns:
        list of dicts with keys: source_id, source_ref, chapter, raw_text, scraped_at
    """
    path = Path(pdf_path)
    if not path.exists():
        raise FileNotFoundError(f"PDF not found: {pdf_path}")

    full_text = ""
    with pdfplumber.open(str(path)) as pdf:
        pages = pdf.pages[page_start - 1: page_end]
        for page_num, page in enumerate(pages, start=page_start):
            text = page.extract_text() or ""
            full_text += f"\n{text}"

    return _split_problems(full_text, source_id, chapter, pdf_path)


def _split_problems(text: str, source_id: str, chapter: str, source_ref: str) -> list[dict]:
    """按题目关键词将文本切分为独立题目。"""
    matches = list(PROBLEM_KEYWORDS.finditer(text))
    if not matches:
        return []

    problems = []
    for i, match in enumerate(matches):
        start = match.start()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        problem_text = text[start:end].strip()
        if len(problem_text) > 20:  # 过滤过短的片段
            problems.append({
                "source_id": source_id,
                "source_ref": f"{source_ref}:{match.group()}",
                "chapter": chapter,
                "raw_text": problem_text,
                "scraped_at": datetime.now().isoformat(timespec="seconds"),
            })
    return problems
```

- [ ] **Step 5: 运行测试，确认通过**

```bash
.venv/Scripts/python.exe -m pytest tests/test_scraper_pdf.py -v
```

Expected: `3 passed`

- [ ] **Step 6: 提交**

```bash
git add scripts/lib/scraper_pdf.py tests/test_scraper_pdf.py
git commit -m "feat: add PDF scraper using pdfplumber"
```

---

## Task 4: scrape 命令实现

**Files:**
- Modify: `scripts/commands/scrape.py`
- Modify: `tests/test_cli.py` (追加 scrape 集成测试)

- [ ] **Step 1: 追加集成测试到 tests/test_cli.py**

在 `tests/test_cli.py` 末尾追加：

```python
import os
import tempfile
from pathlib import Path


def test_scrape_directory_source(tmp_path):
    """scrape 命令处理 directory 类型来源，应在 raw/ 目录生成 JSON 文件。"""
    import yaml
    # 创建测试题目文件
    ex_dir = tmp_path / "exercises"
    ex_dir.mkdir()
    (ex_dir / "p1.md").write_text("# 追及问题\n摩托车从静止出发...", encoding="utf-8")

    # 创建测试 sources.yaml
    sources_cfg = {
        "sources": [{
            "id": "test_dir",
            "type": "directory",
            "enabled": True,
            "description": "test",
            "path": str(ex_dir),
        }],
        "output_dir": str(tmp_path / "raw") + "/",
        "candidates_dir": str(tmp_path / "candidates") + "/",
    }
    sources_file = tmp_path / "sources.yaml"
    sources_file.write_text(yaml.dump(sources_cfg, allow_unicode=True))

    result = runner.invoke(app, [
        "scrape",
        "--sources-file", str(sources_file),
        "--output-dir", str(tmp_path / "raw"),
    ])
    assert result.exit_code == 0
    json_files = list((tmp_path / "raw").rglob("*.json"))
    assert len(json_files) == 1


def test_scrape_invalid_sources_file():
    """sources-file 不存在时应以非零退出码退出。"""
    result = runner.invoke(app, [
        "scrape",
        "--sources-file", "nonexistent_sources.yaml",
    ])
    assert result.exit_code != 0
```

- [ ] **Step 2: 运行新测试，确认失败**

```bash
.venv/Scripts/python.exe -m pytest tests/test_cli.py::test_scrape_directory_source tests/test_cli.py::test_scrape_invalid_sources_file -v
```

Expected: FAIL（scrape 仍是存根）

- [ ] **Step 3: 替换 scripts/commands/scrape.py**

```python
"""physics scrape — 从配置来源抓取习题到 raw/ 目录。"""
from pathlib import Path

import typer
from rich.console import Console
from rich.progress import track

from scripts.lib.sources import load_sources, get_enabled_sources
from scripts.lib.scraper_dir import scrape_directory, save_raw_problems
from scripts.lib.scraper_pdf import scrape_pdf

app = typer.Typer()
console = Console()


@app.command()
def scrape(
    chapter: str = typer.Option("", help="章节过滤，如 '第一章 运动学'（空=全部）"),
    source: str = typer.Option("all", help="来源 ID 过滤，或 'all'"),
    sources_file: str = typer.Option("sources.yaml", help="sources.yaml 路径"),
    output_dir: str = typer.Option("", help="输出目录覆盖（默认读取 sources.yaml 配置）"),
):
    """从 sources.yaml 配置的来源抓取物理习题到 raw/ 目录。"""
    try:
        config = load_sources(sources_file)
    except FileNotFoundError as e:
        console.print(f"[red]错误：{e}[/red]")
        raise typer.Exit(code=1)

    raw_dir = output_dir or config.get("output_dir", "raw/")
    enabled = get_enabled_sources(config)

    if source != "all":
        enabled = [s for s in enabled if s["id"] == source]

    if not enabled:
        console.print("[yellow]没有找到启用的来源，请检查 sources.yaml[/yellow]")
        raise typer.Exit(code=0)

    total_saved = 0
    for src in enabled:
        src_id = src["id"]
        src_type = src["type"]
        console.print(f"\n[bold]来源：{src_id} ({src_type})[/bold]")

        if src_type == "directory":
            chapter_name = chapter or src.get("description", src_id)
            try:
                problems = scrape_directory(
                    dir_path=src["path"],
                    source_id=src_id,
                    chapter=chapter_name,
                )
            except FileNotFoundError as e:
                console.print(f"  [yellow]跳过：{e}[/yellow]")
                continue

            out_subdir = Path(raw_dir) / _safe_dirname(chapter_name)
            saved = save_raw_problems(problems, str(out_subdir))
            console.print(f"  保存 {len(saved)} 道题 → {out_subdir}")
            total_saved += len(saved)

        elif src_type == "pdf":
            pdf_path = src.get("path", "")
            chapters_cfg = src.get("chapters", [])
            for ch in chapters_cfg:
                ch_name = ch["name"]
                if chapter and chapter not in ch_name:
                    continue
                pages = ch.get("pages", [1, 999])
                try:
                    problems = scrape_pdf(
                        pdf_path=pdf_path,
                        source_id=src_id,
                        chapter=ch_name,
                        page_start=pages[0],
                        page_end=pages[1],
                    )
                except FileNotFoundError as e:
                    console.print(f"  [yellow]跳过：{e}[/yellow]")
                    continue

                out_subdir = Path(raw_dir) / _safe_dirname(ch_name)
                saved = save_raw_problems(problems, str(out_subdir))
                console.print(f"  {ch_name}：保存 {len(saved)} 道题 → {out_subdir}")
                total_saved += len(saved)

        elif src_type == "web":
            console.print(f"  [dim]web 类型暂未实现，跳过[/dim]")

    console.print(f"\n[green]✓ 抓取完成，共 {total_saved} 道题[/green]")


def _safe_dirname(name: str) -> str:
    """将章节名转为安全的目录名（去掉空格和特殊字符）。"""
    return name.replace(" ", "-").replace("/", "-")
```

- [ ] **Step 4: 运行测试，确认通过**

```bash
.venv/Scripts/python.exe -m pytest tests/test_cli.py -v
```

Expected: `14 passed`（原12 + 新2）

- [ ] **Step 5: 提交**

```bash
git add scripts/commands/scrape.py tests/test_cli.py
git commit -m "feat: implement scrape command for directory and PDF sources"
```

---

## Task 5: Claude 评选器 — curator.py

**Files:**
- Create: `scripts/lib/curator.py`
- Create: `tests/test_curator.py`

- [ ] **Step 1: 安装 anthropic SDK**

```bash
.venv/Scripts/pip.exe install anthropic
```

Expected: `Successfully installed anthropic-...`

- [ ] **Step 2: 写失败测试**

创建 `tests/test_curator.py`：

```python
import json
import pytest
from pathlib import Path
from unittest.mock import MagicMock, patch


MOCK_CLAUDE_RESPONSE = json.dumps({
    "topic": "匀加速直线运动追及问题",
    "paradigm_value": "high",
    "scores": {
        "paradigm_value": 5,
        "knowledge_coverage": 4,
        "difficulty": 3,
        "visual_potential": 4,
        "dedup": 5
    },
    "reason": "经典追及模型，覆盖位移相等条件，高考高频考点，解题步骤典型，适合Manim展示",
    "difficulty": 3
})


def _make_mock_client(response_text: str):
    mock_msg = MagicMock()
    mock_msg.content = [MagicMock(text=response_text)]
    mock_client = MagicMock()
    mock_client.messages.create.return_value = mock_msg
    return mock_client


def test_evaluate_problem_returns_dict():
    """evaluate_problem 应返回包含 topic/paradigm_value/reason/difficulty 的字典。"""
    mock_client = _make_mock_client(MOCK_CLAUDE_RESPONSE)

    from scripts.lib.curator import evaluate_problem
    result = evaluate_problem(
        raw_text="一辆摩托车从静止出发以a=3m/s²加速...",
        chapter="第一章 运动学",
        existing_topics=[],
        client=mock_client,
    )

    assert result["topic"] == "匀加速直线运动追及问题"
    assert result["paradigm_value"] in ("high", "medium", "low")
    assert isinstance(result["reason"], str)
    assert isinstance(result["difficulty"], int)


def test_evaluate_problem_passes_existing_topics():
    """evaluate_problem 应将已有题目列表传给 Claude，用于去重判断。"""
    mock_client = _make_mock_client(MOCK_CLAUDE_RESPONSE)

    from scripts.lib.curator import evaluate_problem
    evaluate_problem(
        raw_text="题目文本",
        chapter="第一章 运动学",
        existing_topics=["自由落体", "匀速直线运动"],
        client=mock_client,
    )

    call_args = mock_client.messages.create.call_args
    prompt_text = str(call_args)
    assert "自由落体" in prompt_text or "匀速直线运动" in prompt_text


def test_curate_problems_returns_candidates(tmp_path):
    """curate_problems 应读取 raw/ JSON 文件，为每道题生成候选条目。"""
    raw_dir = tmp_path / "raw" / "第一章-运动学"
    raw_dir.mkdir(parents=True)
    (raw_dir / "0000.json").write_text(
        json.dumps({
            "source_id": "test",
            "chapter": "第一章 运动学",
            "raw_text": "例题1 追及问题...",
            "scraped_at": "2026-04-09T10:00:00",
        }, ensure_ascii=False),
        encoding="utf-8",
    )

    mock_client = _make_mock_client(MOCK_CLAUDE_RESPONSE)

    from scripts.lib.curator import curate_problems
    candidates = curate_problems(
        raw_dir=str(raw_dir),
        chapter="第一章 运动学",
        client=mock_client,
    )

    assert len(candidates) == 1
    assert "raw_ref" in candidates[0]
    assert "topic" in candidates[0]
    assert candidates[0]["selected"] is False


def test_save_candidates_creates_yaml(tmp_path):
    """save_candidates 应将候选列表保存为 YAML 文件。"""
    import yaml
    candidates = [
        {
            "raw_ref": "raw/第一章-运动学/0000.json",
            "topic": "追及问题",
            "paradigm_value": "high",
            "reason": "经典模型",
            "difficulty": 3,
            "selected": False,
            "notes": "",
        }
    ]
    out_file = tmp_path / "candidates.yaml"

    from scripts.lib.curator import save_candidates
    save_candidates(candidates, str(out_file))

    assert out_file.exists()
    data = yaml.safe_load(out_file.read_text(encoding="utf-8"))
    assert "candidates" in data
    assert len(data["candidates"]) == 1
    assert data["candidates"][0]["topic"] == "追及问题"
```

- [ ] **Step 3: 运行测试，确认失败**

```bash
.venv/Scripts/python.exe -m pytest tests/test_curator.py -v
```

Expected: `ImportError: No module named 'scripts.lib.curator'`

- [ ] **Step 4: 创建 scripts/lib/curator.py**

```python
"""Claude API 习题评选器：按五维标准为原始题目打分。"""
import json
import os
from pathlib import Path
from typing import Any

import yaml


EVALUATION_PROMPT = """你是一位高中物理教育专家，正在为一个视频课程项目评选习题。

## 章节
{chapter}

## 已有题目（用于去重判断）
{existing_topics}

## 待评选题目
{raw_text}

## 评分标准（每项1-5分）
1. **范式价值**：是否体现典型解题套路，能迁移到同类题（5=极具典型性）
2. **知识覆盖**：是否覆盖该章节核心公式和概念（5=全面覆盖核心知识点）
3. **难度适中**：目标3-4星（3分=适中，1=太简单，5=太难）
4. **视觉潜力**：能否用 Manim 做出有吸引力的动画（5=过程丰富、对比明显）
5. **去重**：与已有题目不重复（5=完全新颖，1=与已有题目高度重复）

## 输出格式（严格 JSON，不要有其他文字）
{{
  "topic": "简短题目主题（10字以内）",
  "paradigm_value": "high/medium/low",
  "scores": {{
    "paradigm_value": <1-5>,
    "knowledge_coverage": <1-5>,
    "difficulty": <1-5>,
    "visual_potential": <1-5>,
    "dedup": <1-5>
  }},
  "reason": "一句话推荐/不推荐理由（20字以内）",
  "difficulty": <1-5>
}}"""


def evaluate_problem(
    raw_text: str,
    chapter: str,
    existing_topics: list[str],
    client: Any,
    model: str = "claude-haiku-4-5-20251001",
) -> dict:
    """
    调用 Claude API 对单道题进行五维评分。

    Args:
        raw_text: 原始题目文本
        chapter: 章节名称
        existing_topics: 已入库题目主题列表（用于去重）
        client: anthropic.Anthropic 客户端实例
        model: 使用的 Claude 模型

    Returns:
        dict with keys: topic, paradigm_value, scores, reason, difficulty
    """
    existing_str = "（暂无）" if not existing_topics else "\n".join(f"- {t}" for t in existing_topics)
    prompt = EVALUATION_PROMPT.format(
        chapter=chapter,
        existing_topics=existing_str,
        raw_text=raw_text[:2000],  # 限制长度
    )

    response = client.messages.create(
        model=model,
        max_tokens=512,
        messages=[{"role": "user", "content": prompt}],
    )
    raw_json = response.content[0].text.strip()
    return json.loads(raw_json)


def curate_problems(
    raw_dir: str,
    chapter: str,
    client: Any,
) -> list[dict]:
    """
    读取 raw_dir 下的所有 JSON 文件，为每道题调用 Claude 评选。

    Returns:
        list of candidate dicts (selected=False, 等待人工确认)
    """
    raw_path = Path(raw_dir)
    json_files = sorted(raw_path.glob("*.json"))

    # 收集已有题目（本次批次内也做去重）
    existing_topics: list[str] = []
    candidates = []

    for json_file in json_files:
        problem = json.loads(json_file.read_text(encoding="utf-8"))
        raw_text = problem.get("raw_text", "")
        if not raw_text.strip():
            continue

        evaluation = evaluate_problem(
            raw_text=raw_text,
            chapter=chapter,
            existing_topics=existing_topics,
            client=client,
        )

        candidate = {
            "raw_ref": str(json_file),
            "topic": evaluation.get("topic", "未知"),
            "paradigm_value": evaluation.get("paradigm_value", "medium"),
            "scores": evaluation.get("scores", {}),
            "reason": evaluation.get("reason", ""),
            "difficulty": evaluation.get("difficulty", 3),
            "selected": False,
            "notes": "",
        }
        candidates.append(candidate)
        existing_topics.append(evaluation.get("topic", ""))

    return candidates


def save_candidates(candidates: list[dict], out_file: str) -> None:
    """将候选列表保存为 YAML 文件。"""
    out_path = Path(out_file)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    data = {"candidates": candidates}
    with open(out_path, "w", encoding="utf-8") as f:
        yaml.dump(data, f, allow_unicode=True, default_flow_style=False, sort_keys=False)
```

- [ ] **Step 5: 运行测试，确认通过**

```bash
.venv/Scripts/python.exe -m pytest tests/test_curator.py -v
```

Expected: `4 passed`

- [ ] **Step 6: 提交**

```bash
git add scripts/lib/curator.py tests/test_curator.py
git commit -m "feat: add Claude-powered problem curator with 5-dimension scoring"
```

---

## Task 6: curate 命令实现

**Files:**
- Modify: `scripts/commands/curate.py`
- Modify: `tests/test_cli.py` (追加 curate 集成测试)

- [ ] **Step 1: 追加集成测试到 tests/test_cli.py**

在 `tests/test_cli.py` 末尾追加：

```python
def test_curate_missing_raw_dir():
    """curate 传入不存在的 raw-dir 时应以非零退出。"""
    result = runner.invoke(app, [
        "curate", "第一章-运动学",
        "--raw-dir", "/nonexistent/raw/第一章-运动学",
        "--output-file", "/tmp/candidates.yaml",
        "--dry-run",
    ])
    assert result.exit_code != 0


def test_curate_dry_run_no_api_call(tmp_path):
    """curate --dry-run 应打印找到的题目数量，不调用 Claude API。"""
    import json
    raw_dir = tmp_path / "raw" / "第一章-运动学"
    raw_dir.mkdir(parents=True)
    (raw_dir / "0000.json").write_text(
        json.dumps({"raw_text": "题目1", "chapter": "第一章", "source_id": "s", "scraped_at": "2026-04-09T10:00:00"}),
        encoding="utf-8",
    )
    result = runner.invoke(app, [
        "curate", "第一章 运动学",
        "--raw-dir", str(raw_dir),
        "--output-file", str(tmp_path / "candidates.yaml"),
        "--dry-run",
    ])
    assert result.exit_code == 0
    assert "1" in result.output  # 找到1道题
```

- [ ] **Step 2: 运行新测试，确认失败**

```bash
.venv/Scripts/python.exe -m pytest tests/test_cli.py::test_curate_missing_raw_dir tests/test_cli.py::test_curate_dry_run_no_api_call -v
```

Expected: FAIL

- [ ] **Step 3: 替换 scripts/commands/curate.py**

```python
"""physics curate — Claude 评选原始习题，生成 candidates.yaml。"""
import os
from pathlib import Path

import typer
from rich.console import Console
from rich.progress import track

app = typer.Typer()
console = Console()


@app.command()
def curate(
    chapter: str = typer.Argument(..., help="章节名称，如 '第一章 运动学'"),
    raw_dir: str = typer.Option("", help="raw/ 子目录路径（默认自动推断）"),
    output_file: str = typer.Option("", help="candidates.yaml 输出路径（默认自动推断）"),
    auto_approve: bool = typer.Option(False, "--auto-approve", help="跳过人工审核，selected=True 自动入库"),
    dry_run: bool = typer.Option(False, "--dry-run", help="只统计题目数量，不调用 Claude API"),
    api_key: str = typer.Option("", "--api-key", envvar="ANTHROPIC_API_KEY", help="Anthropic API Key"),
):
    """读取 raw/ 中的习题，调用 Claude 五维评分，输出 candidates.yaml。"""
    from scripts.lib.scraper_dir import _safe_dirname  # 复用 safe dirname 函数（已在 scrape 中定义，此处导入）
    from scripts.lib.curator import curate_problems, save_candidates

    # 推断路径
    safe_ch = _safe_dirname(chapter)
    actual_raw_dir = raw_dir or f"raw/{safe_ch}"
    actual_output = output_file or f"candidates/{safe_ch}-candidates.yaml"

    raw_path = Path(actual_raw_dir)
    if not raw_path.exists():
        console.print(f"[red]错误：raw 目录不存在：{actual_raw_dir}[/red]")
        raise typer.Exit(code=1)

    json_files = list(raw_path.glob("*.json"))
    console.print(f"找到 {len(json_files)} 道原始题目 in {actual_raw_dir}")

    if dry_run:
        console.print("[dim]--dry-run 模式，不调用 Claude API[/dim]")
        raise typer.Exit(code=0)

    # 初始化 Anthropic 客户端
    key = api_key or os.environ.get("ANTHROPIC_API_KEY", "")
    if not key:
        console.print("[red]错误：未设置 ANTHROPIC_API_KEY，请通过 --api-key 或环境变量提供[/red]")
        raise typer.Exit(code=1)

    import anthropic
    client = anthropic.Anthropic(api_key=key)

    console.print(f"[bold]开始评选...[/bold]")
    candidates = curate_problems(
        raw_dir=actual_raw_dir,
        chapter=chapter,
        client=client,
    )

    save_candidates(candidates, actual_output)
    console.print(f"\n[green]✓ 评选完成，{len(candidates)} 道候选题 → {actual_output}[/green]")
    console.print("[yellow]请打开 candidates.yaml，将想要入库的题目的 selected 改为 true[/yellow]")
```

注意：`_safe_dirname` 定义在 `scraper_dir.py` 中，需要将该函数移到 `lib/sources.py` 或直接内联。为避免循环依赖，在 `curate.py` 内直接内联这个简单函数：

将 `curate.py` 中的这行：
```python
    from scripts.lib.scraper_dir import _safe_dirname
```
替换为：
```python
    def _safe_dirname(name: str) -> str:
        return name.replace(" ", "-").replace("/", "-")
```

最终 `scripts/commands/curate.py` 完整内容：

```python
"""physics curate — Claude 评选原始习题，生成 candidates.yaml。"""
import os
from pathlib import Path

import typer
from rich.console import Console

app = typer.Typer()
console = Console()


def _safe_dirname(name: str) -> str:
    return name.replace(" ", "-").replace("/", "-")


@app.command()
def curate(
    chapter: str = typer.Argument(..., help="章节名称，如 '第一章 运动学'"),
    raw_dir: str = typer.Option("", help="raw/ 子目录路径（默认自动推断）"),
    output_file: str = typer.Option("", help="candidates.yaml 输出路径（默认自动推断）"),
    auto_approve: bool = typer.Option(False, "--auto-approve", help="跳过人工审核，selected=True 自动入库"),
    dry_run: bool = typer.Option(False, "--dry-run", help="只统计题目数量，不调用 Claude API"),
    api_key: str = typer.Option("", "--api-key", envvar="ANTHROPIC_API_KEY", help="Anthropic API Key"),
):
    """读取 raw/ 中的习题，调用 Claude 五维评分，输出 candidates.yaml。"""
    from scripts.lib.curator import curate_problems, save_candidates

    safe_ch = _safe_dirname(chapter)
    actual_raw_dir = raw_dir or f"raw/{safe_ch}"
    actual_output = output_file or f"candidates/{safe_ch}-candidates.yaml"

    raw_path = Path(actual_raw_dir)
    if not raw_path.exists():
        console.print(f"[red]错误：raw 目录不存在：{actual_raw_dir}[/red]")
        raise typer.Exit(code=1)

    json_files = list(raw_path.glob("*.json"))
    console.print(f"找到 {len(json_files)} 道原始题目 in {actual_raw_dir}")

    if dry_run:
        console.print("[dim]--dry-run 模式，不调用 Claude API[/dim]")
        raise typer.Exit(code=0)

    key = api_key or os.environ.get("ANTHROPIC_API_KEY", "")
    if not key:
        console.print("[red]错误：未设置 ANTHROPIC_API_KEY，请通过 --api-key 或环境变量提供[/red]")
        raise typer.Exit(code=1)

    import anthropic
    client = anthropic.Anthropic(api_key=key)

    console.print("[bold]开始评选...[/bold]")
    candidates = curate_problems(
        raw_dir=actual_raw_dir,
        chapter=chapter,
        client=client,
    )

    save_candidates(candidates, actual_output)
    console.print(f"\n[green]✓ 评选完成，{len(candidates)} 道候选题 → {actual_output}[/green]")
    console.print("[yellow]请打开 candidates.yaml，将想要入库的题目的 selected 改为 true[/yellow]")
```

- [ ] **Step 4: 运行全部测试**

```bash
.venv/Scripts/python.exe -m pytest tests/test_cli.py -v
```

Expected: `16 passed`

- [ ] **Step 5: 提交**

```bash
git add scripts/commands/curate.py tests/test_cli.py
git commit -m "feat: implement curate command with Claude 5-dimension scoring"
```

---

## Task 7: new-problem 命令实现

**Files:**
- Modify: `scripts/commands/new_problem.py`
- Create: `tests/test_new_problem.py`

- [ ] **Step 1: 写失败测试**

创建 `tests/test_new_problem.py`：

```python
import yaml
import pytest
from pathlib import Path
from typer.testing import CliRunner
from scripts.physics import app

runner = CliRunner()


def test_new_problem_from_candidate(tmp_path):
    """new-problem --from-candidate 应从 candidates.yaml 中找到 selected=True 的条目并生成 problem.yaml。"""
    candidates_file = tmp_path / "candidates.yaml"
    candidates_data = {
        "candidates": [
            {
                "raw_ref": "raw/第一章-运动学/0000.json",
                "topic": "匀加速直线运动追及问题",
                "paradigm_value": "high",
                "reason": "经典模型",
                "difficulty": 3,
                "selected": True,
                "notes": "",
            },
            {
                "raw_ref": "raw/第一章-运动学/0001.json",
                "topic": "自由落体",
                "paradigm_value": "medium",
                "reason": "简单",
                "difficulty": 2,
                "selected": False,
                "notes": "",
            },
        ]
    }
    candidates_file.write_text(yaml.dump(candidates_data, allow_unicode=True), encoding="utf-8")

    # 需要 raw 文件存在
    raw_dir = tmp_path / "raw" / "第一章-运动学"
    raw_dir.mkdir(parents=True)
    import json
    (raw_dir / "0000.json").write_text(
        json.dumps({
            "raw_text": "一辆摩托车从静止出发以a=3m/s²加速，同时卡车以v=12m/s匀速，求追及时间。",
            "chapter": "第一章 运动学",
            "source_id": "test",
            "scraped_at": "2026-04-09T10:00:00",
        }, ensure_ascii=False),
        encoding="utf-8",
    )

    problems_dir = tmp_path / "problems" / "必修1" / "第一章-运动学"
    result = runner.invoke(app, [
        "new-problem", "必修1-001",
        "--from-candidate", str(candidates_file),
        "--problems-dir", str(tmp_path / "problems"),
    ])

    assert result.exit_code == 0
    yaml_files = list((tmp_path / "problems").rglob("*.yaml"))
    assert len(yaml_files) == 1
    data = yaml.safe_load(yaml_files[0].read_text(encoding="utf-8"))
    assert data["id"] == "必修1-001"
    assert data["topic"] == "匀加速直线运动追及问题"
    assert data["status"] == "pending"
    assert data["difficulty"] == 3


def test_new_problem_no_selected_candidate(tmp_path):
    """candidates.yaml 中没有 selected=True 的条目时应报错退出。"""
    candidates_file = tmp_path / "candidates.yaml"
    candidates_data = {
        "candidates": [
            {"raw_ref": "raw/0.json", "topic": "题目", "paradigm_value": "low",
             "reason": "不好", "difficulty": 2, "selected": False, "notes": ""},
        ]
    }
    candidates_file.write_text(yaml.dump(candidates_data, allow_unicode=True), encoding="utf-8")

    result = runner.invoke(app, [
        "new-problem", "必修1-001",
        "--from-candidate", str(candidates_file),
        "--problems-dir", str(tmp_path / "problems"),
    ])

    assert result.exit_code != 0


def test_new_problem_creates_valid_yaml_schema(tmp_path):
    """生成的 problem.yaml 应包含所有必要字段。"""
    candidates_file = tmp_path / "candidates.yaml"
    candidates_data = {
        "candidates": [{
            "raw_ref": "raw/第一章-运动学/0000.json",
            "topic": "追及问题",
            "paradigm_value": "high",
            "reason": "经典",
            "difficulty": 3,
            "selected": True,
            "notes": "",
        }]
    }
    candidates_file.write_text(yaml.dump(candidates_data, allow_unicode=True), encoding="utf-8")

    import json
    raw_dir = tmp_path / "raw" / "第一章-运动学"
    raw_dir.mkdir(parents=True)
    (raw_dir / "0000.json").write_text(
        json.dumps({"raw_text": "题目文本", "chapter": "第一章 运动学", "source_id": "s", "scraped_at": "2026-04-09T10:00:00"}),
        encoding="utf-8",
    )

    runner.invoke(app, [
        "new-problem", "必修1-002",
        "--from-candidate", str(candidates_file),
        "--problems-dir", str(tmp_path / "problems"),
    ])

    yaml_files = list((tmp_path / "problems").rglob("*.yaml"))
    data = yaml.safe_load(yaml_files[0].read_text(encoding="utf-8"))

    required_fields = ["id", "chapter", "topic", "difficulty", "problem_text",
                       "solution_steps", "key_formula", "key_points", "status",
                       "created_at", "published_at", "bilibili_bvid"]
    for field in required_fields:
        assert field in data, f"Missing field: {field}"
```

- [ ] **Step 2: 运行测试，确认失败**

```bash
.venv/Scripts/python.exe -m pytest tests/test_new_problem.py -v
```

Expected: FAIL（new-problem 仍是存根）

- [ ] **Step 3: 替换 scripts/commands/new_problem.py**

```python
"""physics new-problem — 从 candidates.yaml 选中条目生成 problem.yaml。"""
import json
from datetime import date
from pathlib import Path

import typer
import yaml
from rich.console import Console

app = typer.Typer()
console = Console()


def _safe_dirname(name: str) -> str:
    return name.replace(" ", "-").replace("/", "-")


@app.command()
def new_problem(
    problem_id: str = typer.Argument(..., help="题目 ID，如 '必修1-001'"),
    from_candidate: str = typer.Option("", help="candidates.yaml 路径，自动导入第一个 selected=True 的条目"),
    problems_dir: str = typer.Option("problems", help="题库根目录"),
):
    """从 candidates.yaml 选中的条目生成 problem.yaml，正式录入题库。"""
    if not from_candidate:
        console.print("[red]错误：请通过 --from-candidate 指定 candidates.yaml 路径[/red]")
        raise typer.Exit(code=1)

    candidates_path = Path(from_candidate)
    if not candidates_path.exists():
        console.print(f"[red]错误：candidates 文件不存在：{from_candidate}[/red]")
        raise typer.Exit(code=1)

    with open(candidates_path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)

    selected = [c for c in data.get("candidates", []) if c.get("selected")]
    if not selected:
        console.print("[red]错误：没有 selected=True 的候选题目，请先编辑 candidates.yaml[/red]")
        raise typer.Exit(code=1)

    candidate = selected[0]
    console.print(f"导入：{candidate['topic']} (难度 {candidate['difficulty']}★)")

    # 读取原始题目文本
    raw_ref = candidate.get("raw_ref", "")
    raw_text = ""
    if raw_ref and Path(raw_ref).exists():
        raw_json = json.loads(Path(raw_ref).read_text(encoding="utf-8"))
        raw_text = raw_json.get("raw_text", "")
        chapter = raw_json.get("chapter", "")
    else:
        chapter = ""

    # 推断存放路径：problems/<必修X>/<第X章-XXX>/<problem_id>.yaml
    parts = problem_id.split("-")
    book = parts[0] if parts else "必修1"
    chapter_dir = _safe_dirname(chapter) if chapter else "第一章-运动学"
    out_dir = Path(problems_dir) / book / chapter_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / f"{problem_id}.yaml"

    problem = {
        "id": problem_id,
        "chapter": chapter or "（待填写）",
        "topic": candidate["topic"],
        "difficulty": candidate["difficulty"],
        "textbook_ref": "人教版必修1（待填写）",
        "problem_text": raw_text or "（待填写）",
        "solution_steps": [
            {"step": "审题：圈出关键信息", "content": "已知：\n求："},
            {"step": "建立物理模型", "content": ""},
            {"step": "列方程求解", "content": ""},
            {"step": "验算", "content": ""},
        ],
        "key_formula": [],
        "key_points": [candidate["topic"]],
        "status": "pending",
        "created_at": date.today().isoformat(),
        "published_at": None,
        "bilibili_bvid": None,
        "douyin_vid": None,
    }

    with open(out_file, "w", encoding="utf-8") as f:
        yaml.dump(problem, f, allow_unicode=True, default_flow_style=False, sort_keys=False)

    console.print(f"[green]✓ 已生成：{out_file}[/green]")
    console.print("[yellow]请打开 problem.yaml 补充 solution_steps 和 key_formula[/yellow]")
```

- [ ] **Step 4: 运行测试，确认通过**

```bash
.venv/Scripts/python.exe -m pytest tests/test_new_problem.py -v
```

Expected: `3 passed`

- [ ] **Step 5: 运行全部测试，确认无回归**

```bash
.venv/Scripts/python.exe -m pytest tests/ -v
```

Expected: 所有已有测试 + 新测试全部通过

- [ ] **Step 6: 提交**

```bash
git add scripts/commands/new_problem.py tests/test_new_problem.py
git commit -m "feat: implement new-problem command to import from candidates.yaml"
```

---

## Task 8: 端到端冒烟测试 + 推送

**Files:**
- Create: `tests/test_e2e_scrape_curate.py`

- [ ] **Step 1: 写端到端冒烟测试**

创建 `tests/test_e2e_scrape_curate.py`：

```python
"""端到端冒烟测试：scrape → (curate dry-run) → new-problem 全流程。"""
import json
import yaml
import pytest
from pathlib import Path
from typer.testing import CliRunner
from scripts.physics import app

runner = CliRunner()


def test_scrape_then_new_problem_e2e(tmp_path):
    """完整流程：写入 Markdown 题目 → scrape → 手动设置 selected → new-problem。"""
    # 1. 准备 exercises 目录
    ex_dir = tmp_path / "exercises"
    ex_dir.mkdir()
    (ex_dir / "chase.md").write_text(
        "# 追及问题\n一辆摩托车从静止出发以a=3m/s²加速，卡车以12m/s匀速，摩托落后20m，求追及时间。",
        encoding="utf-8",
    )

    # 2. 准备 sources.yaml
    sources_cfg = {
        "sources": [{
            "id": "local_ex", "type": "directory", "enabled": True,
            "description": "第一章 运动学", "path": str(ex_dir),
        }],
        "output_dir": str(tmp_path / "raw") + "/",
        "candidates_dir": str(tmp_path / "candidates") + "/",
    }
    sources_file = tmp_path / "sources.yaml"
    sources_file.write_text(yaml.dump(sources_cfg, allow_unicode=True))

    # 3. 运行 scrape
    result = runner.invoke(app, [
        "scrape",
        "--sources-file", str(sources_file),
        "--output-dir", str(tmp_path / "raw"),
    ])
    assert result.exit_code == 0
    json_files = list((tmp_path / "raw").rglob("*.json"))
    assert len(json_files) == 1

    # 4. 手动构造 candidates.yaml（模拟 curate 输出 + 人工 selected=True）
    raw_file = json_files[0]
    candidates_file = tmp_path / "candidates" / "第一章-运动学-candidates.yaml"
    candidates_file.parent.mkdir(parents=True, exist_ok=True)
    candidates_data = {
        "candidates": [{
            "raw_ref": str(raw_file),
            "topic": "匀加速追及",
            "paradigm_value": "high",
            "reason": "经典追及模型",
            "difficulty": 3,
            "selected": True,
            "notes": "",
        }]
    }
    candidates_file.write_text(yaml.dump(candidates_data, allow_unicode=True), encoding="utf-8")

    # 5. 运行 new-problem
    result = runner.invoke(app, [
        "new-problem", "必修1-001",
        "--from-candidate", str(candidates_file),
        "--problems-dir", str(tmp_path / "problems"),
    ])
    assert result.exit_code == 0

    # 6. 验证最终产物
    problem_files = list((tmp_path / "problems").rglob("*.yaml"))
    assert len(problem_files) == 1
    problem = yaml.safe_load(problem_files[0].read_text(encoding="utf-8"))
    assert problem["id"] == "必修1-001"
    assert problem["status"] == "pending"
    assert "追及" in problem["topic"]
```

- [ ] **Step 2: 运行端到端测试**

```bash
.venv/Scripts/python.exe -m pytest tests/test_e2e_scrape_curate.py -v
```

Expected: `1 passed`

- [ ] **Step 3: 运行全部测试**

```bash
.venv/Scripts/python.exe -m pytest tests/ -v
```

Expected: 全部通过（至少 20 个测试）

- [ ] **Step 4: 提交并推送**

```bash
git add tests/test_e2e_scrape_curate.py
git commit -m "test: add e2e smoke test for scrape→curate→new-problem pipeline"
git push origin main
```

Expected: `main -> main` 推送成功

---

## 自检结果

覆盖 spec 各项需求：
- [x] 阶段1 `physics scrape`：Task 2（目录）、Task 3（PDF）、Task 4（命令集成）
- [x] 阶段2 `physics curate`：Task 5（Claude 评选）、Task 6（命令集成）
- [x] 阶段3 `physics new-problem`：Task 7
- [x] sources.yaml 来源配置解析：Task 1
- [x] raw/ 输出 JSON 格式：Task 2
- [x] candidates.yaml 格式（含 selected/paradigm_value/scores/reason）：Task 5
- [x] problem.yaml 完整字段：Task 7
- [x] 端到端冒烟测试：Task 8
- [x] 每步均有 TDD（先写失败测试）
- [x] 每步均有 commit

**Plan 3（文案生成 + Manim + TTS + 合成 + 发布）将在本计划完成后编写。**

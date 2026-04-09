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
    sources_file.write_text(yaml.dump(sources_cfg, allow_unicode=True), encoding="utf-8")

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
        "new-problem",
        "--id", "必修1-001",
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

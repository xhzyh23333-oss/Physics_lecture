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
        "new-problem",
        "--id", "必修1-001",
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
        "new-problem",
        "--id", "必修1-001",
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
        "new-problem",
        "--id", "必修1-002",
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

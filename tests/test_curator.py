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

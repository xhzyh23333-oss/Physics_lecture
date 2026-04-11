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

题目是这样的：[停顿0.5s]一辆摩托车[强调]从静止出发[/强调]...[停顿0.5s]

## 解题过程（60-300s）

### 第一步：建立方程

注意！[停顿0.3s]两车[强调]位移相等[/强调]时追上。[停顿0.5s]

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

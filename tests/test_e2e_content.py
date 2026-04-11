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

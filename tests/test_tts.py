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

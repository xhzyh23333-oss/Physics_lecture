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


def test_curate_missing_raw_dir():
    """curate 传入不存在的 raw-dir 时应以非零退出。"""
    result = runner.invoke(app, [
        "curate",
        "--chapter", "第一章-运动学",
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
        "curate",
        "--chapter", "第一章 运动学",
        "--raw-dir", str(raw_dir),
        "--output-file", str(tmp_path / "candidates.yaml"),
        "--dry-run",
    ])
    assert result.exit_code == 0
    assert "1" in result.output  # 找到1道题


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

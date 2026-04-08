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

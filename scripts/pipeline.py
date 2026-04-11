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

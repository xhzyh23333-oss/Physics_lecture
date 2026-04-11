"""physics gen-script — 调用 Claude 从 problem.yaml 生成解说文案 script.md。"""
import os
from pathlib import Path

import typer
from rich.console import Console

app = typer.Typer()
console = Console()


@app.callback(invoke_without_command=True)
def gen_script(
    problem_id: str = typer.Option(..., "--id", help="题目 ID，如 '必修1-001'"),
    problems_dir: str = typer.Option("problems", help="题库根目录"),
    output_dir: str = typer.Option("output", help="输出根目录"),
    api_key: str = typer.Option("", "--api-key", envvar="ANTHROPIC_API_KEY"),
    model: str = typer.Option("claude-sonnet-4-6", help="Claude 模型"),
):
    """根据 problem.yaml 调用 Claude 生成解说文案 script.md。"""
    from scripts.lib.problem_loader import load_problem, get_output_dir, update_problem_status
    from scripts.lib.script_generator import generate_script

    try:
        problem = load_problem(problem_id, problems_dir)
    except FileNotFoundError as e:
        console.print(f"[red]错误：{e}[/red]")
        raise typer.Exit(code=1)

    key = api_key or os.environ.get("ANTHROPIC_API_KEY", "")
    if not key:
        console.print("[red]错误：未设置 ANTHROPIC_API_KEY[/red]")
        raise typer.Exit(code=1)

    import anthropic
    client = anthropic.Anthropic(api_key=key)

    console.print(f"[bold]生成文案：{problem_id} — {problem.get('topic', '')}[/bold]")
    script_content = generate_script(problem, client, model)

    out_dir = get_output_dir(problem_id, output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    script_path = out_dir / "script.md"
    script_path.write_text(script_content, encoding="utf-8")

    update_problem_status(problem_id, "scripted", problems_dir)
    console.print(f"[green]✓ 文案已生成：{script_path}[/green]")
    console.print("[yellow]请审阅文案后继续，或用 edit-script 润色[/yellow]")

"""physics gen-manim — 调用 Claude 从 script.md 生成 Manim 动画代码 animation.py。"""
import os
from pathlib import Path

import typer
from rich.console import Console

app = typer.Typer()
console = Console()


@app.callback(invoke_without_command=True)
def gen_manim(
    problem_id: str = typer.Option(..., "--id", help="题目 ID"),
    output_dir: str = typer.Option("output", help="输出根目录"),
    problems_dir: str = typer.Option("problems", help="题库根目录"),
    api_key: str = typer.Option("", "--api-key", envvar="ANTHROPIC_API_KEY"),
    model: str = typer.Option("claude-sonnet-4-6", help="Claude 模型"),
):
    """根据 script.md 调用 Claude 生成自包含 Manim 动画代码 animation.py。"""
    from scripts.lib.manim_generator import generate_manim_code
    from scripts.lib.problem_loader import load_problem, update_problem_status

    script_path = Path(output_dir) / problem_id / "script.md"
    if not script_path.exists():
        console.print(f"[red]错误：找不到文案文件：{script_path}[/red]")
        console.print("[yellow]提示：请先运行 physics gen-script[/yellow]")
        raise typer.Exit(code=1)

    key = api_key or os.environ.get("ANTHROPIC_API_KEY", "")
    if not key:
        console.print("[red]错误：未设置 ANTHROPIC_API_KEY[/red]")
        raise typer.Exit(code=1)

    try:
        problem = load_problem(problem_id, problems_dir)
    except FileNotFoundError as e:
        console.print(f"[red]错误：{e}[/red]")
        raise typer.Exit(code=1)

    import anthropic
    client = anthropic.Anthropic(api_key=key)

    script_content = script_path.read_text(encoding="utf-8")
    console.print(f"[bold]生成 Manim 代码：{problem_id}[/bold]")
    manim_code = generate_manim_code(script_content, problem, client, model)

    out_dir = Path(output_dir) / problem_id
    animation_path = out_dir / "animation.py"
    animation_path.write_text(manim_code, encoding="utf-8")

    update_problem_status(problem_id, "animated", problems_dir)
    console.print(f"[green]✓ 动画代码已生成：{animation_path}[/green]")
    console.print("[yellow]请审阅 animation.py 后运行 physics render[/yellow]")

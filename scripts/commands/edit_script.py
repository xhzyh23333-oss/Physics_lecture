"""physics edit-script — Claude 润色文稿，输出 diff 供确认后覆盖。"""
import difflib
import os
from pathlib import Path

import typer
from rich.console import Console

app = typer.Typer()
console = Console()


@app.callback(invoke_without_command=True)
def edit_script(
    problem_id: str = typer.Option(..., "--id", help="题目 ID"),
    output_dir: str = typer.Option("output", help="输出根目录"),
    instructions: str = typer.Option("请改进文案的节奏感和表达清晰度", help="润色指令"),
    auto_approve: bool = typer.Option(False, "--auto-approve", help="跳过确认直接覆盖"),
    api_key: str = typer.Option("", "--api-key", envvar="ANTHROPIC_API_KEY"),
    model: str = typer.Option("claude-sonnet-4-6", help="Claude 模型"),
):
    """Claude 润色 script.md，展示 diff，确认后覆盖。"""
    from scripts.lib.script_generator import refine_script

    script_path = Path(output_dir) / problem_id / "script.md"
    if not script_path.exists():
        console.print(f"[red]错误：找不到文案文件：{script_path}[/red]")
        raise typer.Exit(code=1)

    original = script_path.read_text(encoding="utf-8")

    key = api_key or os.environ.get("ANTHROPIC_API_KEY", "")
    if not key:
        console.print("[red]错误：未设置 ANTHROPIC_API_KEY[/red]")
        raise typer.Exit(code=1)

    import anthropic
    client = anthropic.Anthropic(api_key=key)

    console.print(f"[bold]润色文案：{problem_id}[/bold]")
    console.print(f"指令：{instructions}")
    refined = refine_script(original, instructions, client, model)

    # 展示 unified diff
    diff = list(difflib.unified_diff(
        original.splitlines(keepends=True),
        refined.splitlines(keepends=True),
        fromfile="原始",
        tofile="润色后",
    ))
    if diff:
        console.print("\n[dim]" + "".join(diff[:50]) + "[/dim]")  # 最多展示50行
    else:
        console.print("[yellow]Claude 未作任何修改[/yellow]")
        raise typer.Exit(code=0)

    if not auto_approve:
        confirm = typer.confirm("是否应用以上修改？")
        if not confirm:
            console.print("[yellow]已取消，文案未修改[/yellow]")
            raise typer.Exit(code=0)

    script_path.write_text(refined, encoding="utf-8")
    console.print(f"[green]✓ 文案已更新：{script_path}[/green]")

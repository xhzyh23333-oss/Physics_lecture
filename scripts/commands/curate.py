"""physics curate — Claude 评选原始习题，生成 candidates.yaml。"""
import os
from pathlib import Path

import typer
from rich.console import Console

app = typer.Typer()
console = Console()


def _safe_dirname(name: str) -> str:
    return name.replace(" ", "-").replace("/", "-")


@app.callback(invoke_without_command=True)
def curate(
    chapter: str = typer.Option(..., "--chapter", "-c", help="章节名称，如 '第一章 运动学'"),
    raw_dir: str = typer.Option("", help="raw/ 子目录路径（默认自动推断）"),
    output_file: str = typer.Option("", help="candidates.yaml 输出路径（默认自动推断）"),
    auto_approve: bool = typer.Option(False, "--auto-approve", help="跳过人工审核，selected=True 自动入库"),
    dry_run: bool = typer.Option(False, "--dry-run", help="只统计题目数量，不调用 Claude API"),
    api_key: str = typer.Option("", "--api-key", envvar="ANTHROPIC_API_KEY", help="Anthropic API Key"),
):
    """读取 raw/ 中的习题，调用 Claude 五维评分，输出 candidates.yaml。"""
    from scripts.lib.curator import curate_problems, save_candidates

    safe_ch = _safe_dirname(chapter)
    actual_raw_dir = raw_dir or f"raw/{safe_ch}"
    actual_output = output_file or f"candidates/{safe_ch}-candidates.yaml"

    raw_path = Path(actual_raw_dir)
    if not raw_path.exists():
        console.print(f"[red]错误：raw 目录不存在：{actual_raw_dir}[/red]")
        raise typer.Exit(code=1)

    json_files = list(raw_path.glob("*.json"))
    console.print(f"找到 {len(json_files)} 道原始题目 in {actual_raw_dir}")

    if dry_run:
        console.print("[dim]--dry-run 模式，不调用 Claude API[/dim]")
        raise typer.Exit(code=0)

    key = api_key or os.environ.get("ANTHROPIC_API_KEY", "")
    if not key:
        console.print("[red]错误：未设置 ANTHROPIC_API_KEY，请通过 --api-key 或环境变量提供[/red]")
        raise typer.Exit(code=1)

    import anthropic
    client = anthropic.Anthropic(api_key=key)

    console.print("[bold]开始评选...[/bold]")
    candidates = curate_problems(
        raw_dir=actual_raw_dir,
        chapter=chapter,
        client=client,
    )

    save_candidates(candidates, actual_output)
    console.print(f"\n[green]✓ 评选完成，{len(candidates)} 道候选题 → {actual_output}[/green]")
    console.print("[yellow]请打开 candidates.yaml，将想要入库的题目的 selected 改为 true[/yellow]")

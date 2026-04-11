"""physics render — 运行 Manim 渲染 animation.py → animation.mp4。"""
import shutil
import subprocess
from pathlib import Path

import typer
from rich.console import Console

app = typer.Typer()
console = Console()

# Manim 质量参数映射
QUALITY_MAP = {"l": "480p15", "m": "720p30", "h": "1080p60"}


@app.callback(invoke_without_command=True)
def render(
    problem_id: str = typer.Option(..., "--id", help="题目 ID"),
    output_dir: str = typer.Option("output", help="输出根目录"),
    quality: str = typer.Option("l", "--quality", "-q", help="渲染质量：l/m/h (480p/720p/1080p)"),
):
    """运行 Manim 渲染 animation.py → animation.mp4。"""
    out_dir = Path(output_dir) / problem_id
    animation_py = out_dir / "animation.py"

    if not animation_py.exists():
        console.print(f"[red]错误：找不到动画文件：{animation_py}[/red]")
        console.print("[yellow]提示：请先运行 physics gen-manim[/yellow]")
        raise typer.Exit(code=1)

    if not shutil.which("manim"):
        console.print("[red]错误：找不到 manim 命令，请先安装 Manim Community[/red]")
        console.print("[dim]安装：pip install manim[/dim]")
        raise typer.Exit(code=1)

    media_dir = out_dir / "media"
    console.print(f"[bold]渲染动画：{problem_id} (质量: {quality})[/bold]")

    result = subprocess.run(
        [
            "manim", "render",
            "-q", quality,
            "--media_dir", str(media_dir),
            str(animation_py),
            "ProblemScene",
        ],
        capture_output=True,
        text=True,
    )

    if result.returncode != 0:
        console.print(f"[red]Manim 渲染失败：[/red]")
        console.print(result.stderr[-2000:])  # 最后2000字符
        raise typer.Exit(code=1)

    # 查找生成的 MP4
    mp4_candidates = list(media_dir.rglob("ProblemScene.mp4"))
    if not mp4_candidates:
        console.print(f"[red]错误：Manim 渲染完成但找不到输出 MP4[/red]")
        raise typer.Exit(code=1)

    dest = out_dir / "animation.mp4"
    shutil.copy(mp4_candidates[0], dest)
    console.print(f"[green]✓ 动画已渲染：{dest}[/green]")
    console.print("[yellow]请预览 animation.mp4，满意后运行 physics compose[/yellow]")

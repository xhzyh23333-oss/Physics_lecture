"""physics compose — 用 ffmpeg 合并 animation.mp4 + voice.mp3 → final.mp4。"""
import shutil
import subprocess
from pathlib import Path

import typer
from rich.console import Console

app = typer.Typer()
console = Console()


@app.callback(invoke_without_command=True)
def compose(
    problem_id: str = typer.Option(..., "--id", help="题目 ID"),
    output_dir: str = typer.Option("output", help="输出根目录"),
):
    """用 ffmpeg 合并 animation.mp4 + voice.mp3 → final.mp4。"""
    out_dir = Path(output_dir) / problem_id
    video_path = out_dir / "animation.mp4"
    audio_path = out_dir / "voice.mp3"
    final_path = out_dir / "final.mp4"

    if not video_path.exists():
        console.print(f"[red]错误：找不到动画文件：{video_path}[/red]")
        console.print("[yellow]提示：请先运行 physics render[/yellow]")
        raise typer.Exit(code=1)

    if not audio_path.exists():
        console.print(f"[red]错误：找不到配音文件：{audio_path}[/red]")
        console.print("[yellow]提示：请先运行 physics gen-voice[/yellow]")
        raise typer.Exit(code=1)

    if not shutil.which("ffmpeg"):
        console.print("[red]错误：找不到 ffmpeg 命令，请先安装 ffmpeg[/red]")
        console.print("[dim]安装（Windows）：winget install ffmpeg[/dim]")
        raise typer.Exit(code=1)

    console.print(f"[bold]合成视频：{problem_id}[/bold]")
    result = subprocess.run(
        [
            "ffmpeg", "-y",
            "-i", str(video_path),
            "-i", str(audio_path),
            "-c:v", "copy",
            "-c:a", "aac",
            "-shortest",
            str(final_path),
        ],
        capture_output=True,
        text=True,
    )

    if result.returncode != 0:
        console.print("[red]ffmpeg 合成失败：[/red]")
        console.print(result.stderr[-1000:])
        raise typer.Exit(code=1)

    console.print(f"[green]✓ 成品视频：{final_path}[/green]")
    console.print("[yellow]请预览 final.mp4，满意后运行 physics publish[/yellow]")

"""physics gen-voice — 用 edge-tts 生成配音 voice.mp3 和字幕 voice.srt。"""
from pathlib import Path

import typer
from rich.console import Console

app = typer.Typer()
console = Console()


@app.callback(invoke_without_command=True)
def gen_voice(
    problem_id: str = typer.Option(..., "--id", help="题目 ID"),
    output_dir: str = typer.Option("output", help="输出根目录"),
    voice: str = typer.Option("zh-CN-XiaoxiaoNeural", help="edge-tts 声音名称"),
    rate: str = typer.Option("+0%", help="语速，如 '+10%' 或 '-5%'"),
):
    """用 edge-tts 将 script.md 生成配音 voice.mp3 + 字幕 voice.srt。"""
    from scripts.lib.tts import generate_voice_files

    script_path = Path(output_dir) / problem_id / "script.md"
    if not script_path.exists():
        console.print(f"[red]错误：找不到文案文件：{script_path}[/red]")
        console.print("[yellow]提示：请先运行 physics gen-script[/yellow]")
        raise typer.Exit(code=1)

    out_dir = Path(output_dir) / problem_id
    console.print(f"[bold]生成配音：{problem_id}[/bold]")
    console.print(f"声音：{voice}，语速：{rate}")

    mp3_path, srt_path = generate_voice_files(
        str(script_path),
        str(out_dir),
        voice=voice,
        rate=rate,
    )

    console.print(f"[green]✓ MP3：{mp3_path}[/green]")
    console.print(f"[green]✓ SRT：{srt_path}[/green]")
    console.print("[yellow]请试听 voice.mp3，满意后继续[/yellow]")

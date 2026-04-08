import typer

app = typer.Typer()


@app.command()
def gen_voice(
    problem_id: str = typer.Argument(..., help="题目 ID"),
    voice: str = typer.Option("zh-CN-XiaoxiaoNeural", help="edge-tts 声音名称"),
    rate: str = typer.Option("+0%", help="语速，如 '+10%' 或 '-5%'"),
):
    """用 edge-tts 生成配音 voice.mp3 和字幕 voice.srt。"""
    typer.echo(f"[gen-voice] 暂未实现 — id={problem_id}, voice={voice}")
    raise typer.Exit(code=0)

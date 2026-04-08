import typer

app = typer.Typer()


@app.command()
def compose(
    problem_id: str = typer.Argument(..., help="题目 ID"),
    auto_approve: bool = typer.Option(False, "--auto-approve"),
):
    """用 ffmpeg 合并 animation.mp4 + voice.mp3 → final.mp4。"""
    typer.echo(f"[compose] 暂未实现 — id={problem_id}")
    raise typer.Exit(code=0)

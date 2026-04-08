import typer

app = typer.Typer()


@app.command()
def render(
    problem_id: str = typer.Argument(..., help="题目 ID"),
    quality: str = typer.Option("h", "--quality", "-q", help="l/m/h (480p/720p/1080p)"),
):
    """运行 Manim 渲染 animation.py → animation.mp4。"""
    typer.echo(f"[render] 暂未实现 — id={problem_id}, quality={quality}")
    raise typer.Exit(code=0)

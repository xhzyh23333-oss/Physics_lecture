import typer

app = typer.Typer()


@app.command()
def gen_manim(
    problem_id: str = typer.Argument(..., help="题目 ID"),
    auto_approve: bool = typer.Option(False, "--auto-approve"),
):
    """根据 script.md 生成 Manim 动画代码 animation.py。"""
    typer.echo(f"[gen-manim] 暂未实现 — id={problem_id}")
    raise typer.Exit(code=0)

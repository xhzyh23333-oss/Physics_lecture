import typer

app = typer.Typer()


@app.command()
def publish(
    problem_id: str = typer.Argument(..., help="题目 ID"),
    platform: str = typer.Option("all", help="bilibili/douyin/all"),
    dry_run: bool = typer.Option(False, "--dry-run", help="演习模式，不真实发布"),
):
    """将 final.mp4 发布到目标平台。"""
    typer.echo(f"[publish] 暂未实现 — id={problem_id}, platform={platform}")
    raise typer.Exit(code=0)

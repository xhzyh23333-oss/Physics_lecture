import typer

app = typer.Typer()


@app.command()
def curate(
    chapter: str = typer.Argument(..., help="章节，如 '必修1/第一章-运动学'"),
    auto_approve: bool = typer.Option(False, "--auto-approve", help="跳过人工确认"),
):
    """Claude 评选 raw/ 中的习题，输出 candidates.yaml。"""
    typer.echo(f"[curate] 暂未实现 — chapter={chapter}")
    raise typer.Exit(code=0)

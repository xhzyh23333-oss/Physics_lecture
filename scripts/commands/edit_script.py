import typer

app = typer.Typer()


@app.command()
def edit_script(
    problem_id: str = typer.Argument(..., help="题目 ID"),
    auto_approve: bool = typer.Option(False, "--auto-approve"),
):
    """Claude 润色文稿，输出 before/after diff 供人工确认。"""
    typer.echo(f"[edit-script] 暂未实现 — id={problem_id}")
    raise typer.Exit(code=0)

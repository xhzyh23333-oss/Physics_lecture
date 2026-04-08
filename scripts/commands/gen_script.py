import typer

app = typer.Typer()


@app.command()
def gen_script(
    problem_id: str = typer.Argument(..., help="题目 ID，如 '必修1-001'"),
    auto_approve: bool = typer.Option(False, "--auto-approve"),
):
    """根据 problem.yaml 生成解说文稿 script.md。"""
    typer.echo(f"[gen-script] 暂未实现 — id={problem_id}")
    raise typer.Exit(code=0)

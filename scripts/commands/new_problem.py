import typer

app = typer.Typer()


@app.command()
def new_problem(
    problem_id: str = typer.Argument(..., help="题目 ID，如 '必修1-001'"),
    from_candidate: str = typer.Option("", help="从 candidates.yaml 的条目导入"),
):
    """将题目正式录入题库，生成 problem.yaml。"""
    typer.echo(f"[new-problem] 暂未实现 — id={problem_id}")
    raise typer.Exit(code=0)

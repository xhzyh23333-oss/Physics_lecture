import typer

app = typer.Typer()


@app.command()
def pipeline(
    batch: str = typer.Option("", "--batch", help="批量处理章节路径，如 '必修1/第一章-运动学'"),
    problem_id: str = typer.Option("", "--problem-id", help="单题处理"),
    auto_approve: bool = typer.Option(False, "--auto-approve", help="跳过所有人工干预点"),
    from_stage: int = typer.Option(1, "--from-stage", help="从第几阶段开始（1-10）"),
    to_stage: int = typer.Option(10, "--to-stage", help="到第几阶段结束（1-10）"),
):
    """运行完整 Pipeline 或其中的连续阶段。

    阶段编号：
      1=scrape  2=curate  3=new-problem  4=gen-script  5=edit-script
      6=gen-manim  7=render  8=gen-voice  9=compose  10=publish
    """
    typer.echo(f"[pipeline] 暂未实现 — batch={batch}, from={from_stage}, to={to_stage}")
    raise typer.Exit(code=0)

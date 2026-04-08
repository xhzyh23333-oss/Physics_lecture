import typer

app = typer.Typer()


@app.command()
def scrape(
    chapter: str = typer.Option("", help="章节，如 '必修1/第一章-运动学'"),
    source: str = typer.Option("all", help="抓取来源 ID，或 'all'"),
):
    """从配置的来源抓取物理习题到 raw/ 目录。"""
    typer.echo(f"[scrape] 暂未实现 — chapter={chapter}, source={source}")
    raise typer.Exit(code=0)

"""physics scrape — 从配置来源抓取习题到 raw/ 目录。"""
from pathlib import Path

import typer
from rich.console import Console

from scripts.lib.sources import load_sources, get_enabled_sources
from scripts.lib.scraper_dir import scrape_directory, save_raw_problems
from scripts.lib.scraper_pdf import scrape_pdf

app = typer.Typer()
console = Console()


@app.callback(invoke_without_command=True)
def scrape(
    chapter: str = typer.Option("", help="章节过滤，如 '第一章 运动学'（空=全部）"),
    source: str = typer.Option("all", help="来源 ID 过滤，或 'all'"),
    sources_file: str = typer.Option("sources.yaml", help="sources.yaml 路径"),
    output_dir: str = typer.Option("", help="输出目录覆盖（默认读取 sources.yaml 配置）"),
):
    """从 sources.yaml 配置的来源抓取物理习题到 raw/ 目录。"""
    try:
        config = load_sources(sources_file)
    except FileNotFoundError as e:
        console.print(f"[red]错误：{e}[/red]")
        raise typer.Exit(code=1)

    raw_dir = output_dir or config.get("output_dir", "raw/")
    enabled = get_enabled_sources(config)

    if source != "all":
        enabled = [s for s in enabled if s["id"] == source]

    if not enabled:
        console.print("[yellow]没有找到启用的来源，请检查 sources.yaml[/yellow]")
        raise typer.Exit(code=0)

    total_saved = 0
    for src in enabled:
        src_id = src["id"]
        src_type = src["type"]
        console.print(f"\n[bold]来源：{src_id} ({src_type})[/bold]")

        if src_type == "directory":
            chapter_name = chapter or src.get("description", src_id)
            try:
                problems = scrape_directory(
                    dir_path=src["path"],
                    source_id=src_id,
                    chapter=chapter_name,
                )
            except FileNotFoundError as e:
                console.print(f"  [yellow]跳过：{e}[/yellow]")
                continue

            out_subdir = Path(raw_dir) / _safe_dirname(chapter_name)
            saved = save_raw_problems(problems, str(out_subdir))
            console.print(f"  保存 {len(saved)} 道题 → {out_subdir}")
            total_saved += len(saved)

        elif src_type == "pdf":
            pdf_path = src.get("path", "")
            chapters_cfg = src.get("chapters", [])
            for ch in chapters_cfg:
                ch_name = ch["name"]
                if chapter and chapter not in ch_name:
                    continue
                pages = ch.get("pages", [1, 999])
                try:
                    problems = scrape_pdf(
                        pdf_path=pdf_path,
                        source_id=src_id,
                        chapter=ch_name,
                        page_start=pages[0],
                        page_end=pages[1],
                    )
                except FileNotFoundError as e:
                    console.print(f"  [yellow]跳过：{e}[/yellow]")
                    continue

                out_subdir = Path(raw_dir) / _safe_dirname(ch_name)
                saved = save_raw_problems(problems, str(out_subdir))
                console.print(f"  {ch_name}：保存 {len(saved)} 道题 → {out_subdir}")
                total_saved += len(saved)

        elif src_type == "web":
            console.print(f"  [dim]web 类型暂未实现，跳过[/dim]")

    console.print(f"\n[green]✓ 抓取完成，共 {total_saved} 道题[/green]")


def _safe_dirname(name: str) -> str:
    """将章节名转为安全的目录名（去掉空格和特殊字符）。"""
    return name.replace(" ", "-").replace("/", "-")

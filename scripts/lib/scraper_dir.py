"""本地 Markdown 目录抓取器：读取 resources/exercises/ 下的 .md 文件。"""
import json
from datetime import datetime
from pathlib import Path


def scrape_directory(
    dir_path: str,
    source_id: str,
    chapter: str,
) -> list[dict]:
    """
    读取目录下所有 .md 文件，返回原始题目列表。

    Returns:
        list of dicts with keys: source_id, chapter, raw_text, source_ref, scraped_at
    """
    path = Path(dir_path)
    if not path.exists():
        raise FileNotFoundError(f"Directory not found: {dir_path}")

    problems = []
    for md_file in sorted(path.glob("*.md")):
        raw_text = md_file.read_text(encoding="utf-8")
        problems.append({
            "source_id": source_id,
            "source_ref": md_file.name,
            "chapter": chapter,
            "raw_text": raw_text,
            "scraped_at": datetime.now().isoformat(timespec="seconds"),
        })
    return problems


def save_raw_problems(problems: list[dict], out_dir: str) -> list[str]:
    """
    将原始题目列表保存为 JSON 文件到 out_dir。

    Returns:
        list of saved file paths
    """
    out_path = Path(out_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    saved = []
    for i, problem in enumerate(problems):
        filename = f"{i:04d}.json"
        file_path = out_path / filename
        file_path.write_text(
            json.dumps(problem, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        saved.append(str(file_path))
    return saved

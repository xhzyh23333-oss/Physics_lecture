import json
import pytest
from pathlib import Path


def test_scrape_directory_returns_problems(tmp_path):
    """scrape_directory 应返回包含所有 .md 文件内容的列表。"""
    ex_dir = tmp_path / "exercises"
    ex_dir.mkdir()
    (ex_dir / "problem1.md").write_text("# 题目1\n一道匀加速题目。", encoding="utf-8")
    (ex_dir / "problem2.md").write_text("# 题目2\n一道自由落体题目。", encoding="utf-8")

    from scripts.lib.scraper_dir import scrape_directory
    results = scrape_directory(str(ex_dir), source_id="test_dir", chapter="第一章 运动学")

    assert len(results) == 2
    assert all(r["source_id"] == "test_dir" for r in results)
    assert all(r["chapter"] == "第一章 运动学" for r in results)
    assert all("raw_text" in r for r in results)
    assert all("scraped_at" in r for r in results)


def test_scrape_directory_raw_text_content(tmp_path):
    """raw_text 应包含文件的完整内容。"""
    ex_dir = tmp_path / "exercises"
    ex_dir.mkdir()
    content = "# 追及问题\n\n摩托车从静止出发..."
    (ex_dir / "chase.md").write_text(content, encoding="utf-8")

    from scripts.lib.scraper_dir import scrape_directory
    results = scrape_directory(str(ex_dir), source_id="s", chapter="第一章")

    assert results[0]["raw_text"] == content


def test_scrape_directory_empty_dir(tmp_path):
    """空目录应返回空列表。"""
    ex_dir = tmp_path / "empty"
    ex_dir.mkdir()

    from scripts.lib.scraper_dir import scrape_directory
    results = scrape_directory(str(ex_dir), source_id="s", chapter="第一章")

    assert results == []


def test_scrape_directory_nonexistent_raises(tmp_path):
    """目录不存在时抛出 FileNotFoundError。"""
    from scripts.lib.scraper_dir import scrape_directory
    with pytest.raises(FileNotFoundError):
        scrape_directory(str(tmp_path / "no_such_dir"), source_id="s", chapter="c")


def test_save_raw_problems_creates_json_files(tmp_path):
    """save_raw_problems 应将每道题保存为 JSON 文件。"""
    problems = [
        {"source_id": "s", "chapter": "第一章", "raw_text": "题目1", "scraped_at": "2026-04-09T10:00:00"},
        {"source_id": "s", "chapter": "第一章", "raw_text": "题目2", "scraped_at": "2026-04-09T10:00:01"},
    ]
    out_dir = tmp_path / "raw" / "第一章-运动学"

    from scripts.lib.scraper_dir import save_raw_problems
    saved = save_raw_problems(problems, str(out_dir))

    assert len(saved) == 2
    assert out_dir.exists()
    json_files = list(out_dir.glob("*.json"))
    assert len(json_files) == 2
    for f in json_files:
        data = json.loads(f.read_text(encoding="utf-8"))
        assert "raw_text" in data

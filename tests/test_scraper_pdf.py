import json
import pytest
from pathlib import Path
from unittest.mock import MagicMock, patch


def test_scrape_pdf_calls_pdfplumber(tmp_path):
    """scrape_pdf 应调用 pdfplumber 读取指定页范围。"""
    mock_page = MagicMock()
    mock_page.extract_text.return_value = "例题1 一辆汽车以加速度a=2m/s²出发..."
    mock_pdf = MagicMock()
    mock_pdf.pages = [mock_page, mock_page]
    mock_pdf.__enter__ = lambda s: s
    mock_pdf.__exit__ = MagicMock(return_value=False)

    with patch("pdfplumber.open", return_value=mock_pdf):
        from scripts.lib.scraper_pdf import scrape_pdf
        results = scrape_pdf(
            pdf_path="fake.pdf",
            source_id="local_pdf",
            chapter="第一章 运动学",
            page_start=1,
            page_end=2,
        )

    assert len(results) > 0
    assert all(r["source_id"] == "local_pdf" for r in results)
    assert all(r["chapter"] == "第一章 运动学" for r in results)


def test_scrape_pdf_extracts_problems_by_keyword(tmp_path):
    """scrape_pdf 应识别含'例题'或'习题'关键词的段落为题目。"""
    page_text = """
第一章 运动学

例题1 一辆汽车从静止出发以a=2m/s²加速。求10s末的速度。

解：v = v₀ + at = 0 + 2×10 = 20 m/s

例题2 自由落体从h=45m高处落下，求落地时间。

解：h = ½gt²，t = 3s
"""
    mock_page = MagicMock()
    mock_page.extract_text.return_value = page_text
    mock_pdf = MagicMock()
    mock_pdf.pages = [mock_page]
    mock_pdf.__enter__ = lambda s: s
    mock_pdf.__exit__ = MagicMock(return_value=False)

    with patch("pdfplumber.open", return_value=mock_pdf):
        from scripts.lib.scraper_pdf import scrape_pdf
        results = scrape_pdf(
            pdf_path="fake.pdf",
            source_id="local_pdf",
            chapter="第一章 运动学",
            page_start=1,
            page_end=1,
        )

    assert len(results) == 2
    assert "例题1" in results[0]["raw_text"]
    assert "例题2" in results[1]["raw_text"]


def test_scrape_pdf_file_not_found():
    """PDF 文件不存在时抛出 FileNotFoundError。"""
    from scripts.lib.scraper_pdf import scrape_pdf
    with pytest.raises(FileNotFoundError):
        scrape_pdf(
            pdf_path="nonexistent.pdf",
            source_id="s",
            chapter="c",
            page_start=1,
            page_end=5,
        )

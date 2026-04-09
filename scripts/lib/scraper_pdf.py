"""PDF 教材抓取器：用 pdfplumber 提取习题文本。"""
import re
from datetime import datetime
from pathlib import Path

import pdfplumber

# 识别题目开头的关键词（匹配"例题"、"习题"、"练习"后跟数字）
PROBLEM_KEYWORDS = re.compile(r"^(例题|习题|练习题?)\s*\d+", re.MULTILINE)


def scrape_pdf(
    pdf_path: str,
    source_id: str,
    chapter: str,
    page_start: int,
    page_end: int,
) -> list[dict]:
    """
    从 PDF 文件的指定页范围提取习题。

    Args:
        pdf_path: PDF 文件路径
        source_id: sources.yaml 中的 source id
        chapter: 章节名称
        page_start: 起始页（1-based）
        page_end: 结束页（1-based，含）

    Returns:
        list of dicts with keys: source_id, source_ref, chapter, raw_text, scraped_at
    """
    path = Path(pdf_path)
    full_text = ""
    try:
        pdf_ctx = pdfplumber.open(str(path))
    except FileNotFoundError:
        raise FileNotFoundError(f"PDF not found: {pdf_path}")
    except Exception as e:
        if not path.exists():
            raise FileNotFoundError(f"PDF not found: {pdf_path}")
        raise
    with pdf_ctx as pdf:
        pages = pdf.pages[page_start - 1: page_end]
        for page_num, page in enumerate(pages, start=page_start):
            text = page.extract_text() or ""
            full_text += f"\n{text}"

    return _split_problems(full_text, source_id, chapter, pdf_path)


def _split_problems(text: str, source_id: str, chapter: str, source_ref: str) -> list[dict]:
    """按题目关键词将文本切分为独立题目。"""
    matches = list(PROBLEM_KEYWORDS.finditer(text))
    if not matches:
        return []

    problems = []
    for i, match in enumerate(matches):
        start = match.start()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        problem_text = text[start:end].strip()
        if len(problem_text) > 20:  # 过滤过短的片段
            problems.append({
                "source_id": source_id,
                "source_ref": f"{source_ref}:{match.group()}",
                "chapter": chapter,
                "raw_text": problem_text,
                "scraped_at": datetime.now().isoformat(timespec="seconds"),
            })
    return problems

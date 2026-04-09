"""Claude API 习题评选器：按五维标准为原始题目打分。"""
import json
import os
from pathlib import Path
from typing import Any

import yaml


EVALUATION_PROMPT = """你是一位高中物理教育专家，正在为一个视频课程项目评选习题。

## 章节
{chapter}

## 已有题目（用于去重判断）
{existing_topics}

## 待评选题目
{raw_text}

## 评分标准（每项1-5分）
1. **范式价值**：是否体现典型解题套路，能迁移到同类题（5=极具典型性）
2. **知识覆盖**：是否覆盖该章节核心公式和概念（5=全面覆盖核心知识点）
3. **难度适中**：目标3-4星（3分=适中，1=太简单，5=太难）
4. **视觉潜力**：能否用 Manim 做出有吸引力的动画（5=过程丰富、对比明显）
5. **去重**：与已有题目不重复（5=完全新颖，1=与已有题目高度重复）

## 输出格式（严格 JSON，不要有其他文字）
{{
  "topic": "简短题目主题（10字以内）",
  "paradigm_value": "high/medium/low",
  "scores": {{
    "paradigm_value": <1-5>,
    "knowledge_coverage": <1-5>,
    "difficulty": <1-5>,
    "visual_potential": <1-5>,
    "dedup": <1-5>
  }},
  "reason": "一句话推荐/不推荐理由（20字以内）",
  "difficulty": <1-5>
}}"""


def evaluate_problem(
    raw_text: str,
    chapter: str,
    existing_topics: list[str],
    client: Any,
    model: str = "claude-haiku-4-5-20251001",
) -> dict:
    """
    调用 Claude API 对单道题进行五维评分。

    Args:
        raw_text: 原始题目文本
        chapter: 章节名称
        existing_topics: 已入库题目主题列表（用于去重）
        client: anthropic.Anthropic 客户端实例
        model: 使用的 Claude 模型

    Returns:
        dict with keys: topic, paradigm_value, scores, reason, difficulty
    """
    existing_str = "（暂无）" if not existing_topics else "\n".join(f"- {t}" for t in existing_topics)
    prompt = EVALUATION_PROMPT.format(
        chapter=chapter,
        existing_topics=existing_str,
        raw_text=raw_text[:2000],  # 限制长度
    )

    response = client.messages.create(
        model=model,
        max_tokens=512,
        messages=[{"role": "user", "content": prompt}],
    )
    raw_json = response.content[0].text.strip()
    return json.loads(raw_json)


def curate_problems(
    raw_dir: str,
    chapter: str,
    client: Any,
) -> list[dict]:
    """
    读取 raw_dir 下的所有 JSON 文件，为每道题调用 Claude 评选。

    Returns:
        list of candidate dicts (selected=False, 等待人工确认)
    """
    raw_path = Path(raw_dir)
    json_files = sorted(raw_path.glob("*.json"))

    # 收集已有题目（本次批次内也做去重）
    existing_topics: list[str] = []
    candidates = []

    for json_file in json_files:
        problem = json.loads(json_file.read_text(encoding="utf-8"))
        raw_text = problem.get("raw_text", "")
        if not raw_text.strip():
            continue

        evaluation = evaluate_problem(
            raw_text=raw_text,
            chapter=chapter,
            existing_topics=existing_topics,
            client=client,
        )

        candidate = {
            "raw_ref": str(json_file),
            "topic": evaluation.get("topic", "未知"),
            "paradigm_value": evaluation.get("paradigm_value", "medium"),
            "scores": evaluation.get("scores", {}),
            "reason": evaluation.get("reason", ""),
            "difficulty": evaluation.get("difficulty", 3),
            "selected": False,
            "notes": "",
        }
        candidates.append(candidate)
        existing_topics.append(evaluation.get("topic", ""))

    return candidates


def save_candidates(candidates: list[dict], out_file: str) -> None:
    """将候选列表保存为 YAML 文件。"""
    out_path = Path(out_file)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    data = {"candidates": candidates}
    with open(out_path, "w", encoding="utf-8") as f:
        yaml.dump(data, f, allow_unicode=True, default_flow_style=False, sort_keys=False)

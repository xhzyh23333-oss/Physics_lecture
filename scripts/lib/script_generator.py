"""用 Claude API 从 problem.yaml 生成/润色解说文案 script.md。"""
from typing import Any

SCRIPT_SYSTEM_PROMPT = """你是一位高中物理视频博主，正在制作人教版高中物理习题讲解系列短视频（3-8分钟）。
面向高中生，风格清晰通俗、节奏感强。

## 必须遵循的文案四段结构

### 开场（0-15s）
一句话抓住注意力，点明这道题的"坑"或"套路"。
例："这道追及题，90%的同学会在这一步犯错——"

### 审题（15-60s）
- 朗读题目（语速稍慢，关键词处停顿）
- 圈出已知量、求解量、隐含条件

### 解题过程（60-300s）
- 分步骤，每步先说"为什么"再说"怎么做"
- 每写一个公式，用语言解释物理含义
- 关键步骤用"注意！"或"这里是重点"引导

### 总结（300-360s）
- 提炼解题套路（1-2句话）
- 给出同类题的判断口诀

## TTS 停顿标记（必须插入）
- `[停顿0.3s]`：逗号处短停顿
- `[停顿0.5s]`：句子结束中停顿
- `[停顿1s]`：重要结论前长停顿
- `[强调]文字[/强调]`：关键公式或易错点加重

## 输出要求
输出完整 Markdown 文件内容，以如下 frontmatter 开头（id 替换为实际值）：
---
problem_id: {problem_id}
tts_voice: zh-CN-XiaoxiaoNeural
tts_rate: "+0%"
estimated_duration: "5min"
---
"""

REFINE_SYSTEM_PROMPT = """你是高中物理视频脚本编辑。根据用户的润色指令，改进已有文案。
保持原有的四段结构（开场/审题/解题/总结）和所有 TTS 停顿标记不变。
直接输出改进后的完整文案，不要解释修改内容。"""


def generate_script(
    problem: dict,
    client: Any,
    model: str = "claude-sonnet-4-6",
) -> str:
    """
    调用 Claude API 从 problem.yaml 内容生成解说文案。

    Returns:
        script.md 完整内容字符串（含 frontmatter）
    """
    solution_steps_text = "\n".join(
        f"  - {s['step']}: {s.get('content', '').strip()}"
        for s in problem.get("solution_steps", [])
    )
    user_message = f"""请根据以下题目信息生成完整的视频解说文案：

题目ID: {problem['id']}
章节: {problem['chapter']}
主题: {problem['topic']}
难度: {problem.get('difficulty', 3)}星

题目原文:
{problem.get('problem_text', '')}

解题步骤（参考，需要展开讲解）:
{solution_steps_text}

关键公式: {', '.join(problem.get('key_formula', []))}
关键考点: {', '.join(problem.get('key_points', []))}
"""
    response = client.messages.create(
        model=model,
        max_tokens=2048,
        system=SCRIPT_SYSTEM_PROMPT.format(problem_id=problem['id']),
        messages=[{"role": "user", "content": user_message}],
    )
    return response.content[0].text.strip()


def refine_script(
    original_script: str,
    instructions: str,
    client: Any,
    model: str = "claude-sonnet-4-6",
) -> str:
    """
    调用 Claude API 对已有文案进行润色。

    Args:
        original_script: 原始 script.md 内容
        instructions: 润色指令，如"加强总结部分"
        client: anthropic.Anthropic 客户端

    Returns:
        润色后的文案字符串
    """
    user_message = f"""润色指令：{instructions}

原始文案：
{original_script}
"""
    response = client.messages.create(
        model=model,
        max_tokens=2048,
        system=REFINE_SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_message}],
    )
    return response.content[0].text.strip()

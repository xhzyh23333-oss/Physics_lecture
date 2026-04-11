"""用 Claude API 生成自包含的 Manim 动画代码 animation.py。"""
import re
from typing import Any

# 自包含的 Manim 场景基类（内嵌到每个生成文件，避免外部导入依赖）
MANIM_PREAMBLE = '''"""自动生成的 Manim 物理动画场景。"""
from manim import *

# ── 配色规范 ──────────────────────────────────────────────
PHYSICS_BG = "#1a1a2e"
TEXT_COLOR = WHITE
FORMULA_COLOR = "#ffd700"
HIGHLIGHT_COLOR = "#e94560"
STEP_COLOR = "#00b4d8"
CN_FONT = "Microsoft YaHei"


class PhysicsScene(Scene):
    """物理动画基类，统一配色和工具方法。"""

    def setup(self):
        self.camera.background_color = PHYSICS_BG

    def cn_text(self, text: str, font_size: int = 32, color=TEXT_COLOR) -> Text:
        return Text(text, font=CN_FONT, font_size=font_size, color=color)

    def formula(self, tex: str, font_size: int = 36, color=FORMULA_COLOR) -> MathTex:
        return MathTex(tex, font_size=font_size, color=color)

    def step_title(self, text: str) -> Text:
        return Text(text, font=CN_FONT, font_size=28, color=STEP_COLOR)

    def pause_for_tts(self, seconds: float = 0.5):
        self.wait(seconds)

    def highlight_formula(self, mob: MathTex):
        self.play(mob.animate.set_color(HIGHLIGHT_COLOR), run_time=0.3)
        self.wait(0.5)
        self.play(mob.animate.set_color(FORMULA_COLOR), run_time=0.3)

'''

MANIM_SYSTEM_PROMPT = """你是 Manim 动画代码生成专家，专门为高中物理视频制作动画场景。

## 规则
1. 输出纯 Python 代码，不加 Markdown 代码围栏（不要 ```python）
2. 必须定义名为 `ProblemScene` 的类，继承 `PhysicsScene`
3. 使用 `self.cn_text()` 创建中文文字，使用 `self.formula()` 创建公式
4. 使用 `self.pause_for_tts(秒数)` 对应脚本中的 [停顿Xs] 标记
5. 动画分段对应脚本的四个结构：开场→审题→解题→总结
6. 每步解题后 `self.clear()` 清除画面再进入下一步

## 布局规范
- 题目文字放左侧（LEFT*2），动画/图形放右侧（RIGHT*2）
- 步骤标题用 `self.step_title()` 放顶部
- 公式用金色 `self.formula()`，强调时调用 `self.highlight_formula()`

## 输出
只输出 `class ProblemScene(PhysicsScene):` 这个类的完整代码，不要输出 PhysicsScene 基类（已经预置在文件中）。"""


def _strip_fences(code: str) -> str:
    """去掉 Claude 可能返回的 ```python ... ``` 围栏。"""
    code = re.sub(r"^```(?:python)?\n?", "", code.strip())
    code = re.sub(r"\n?```$", "", code.strip())
    return code.strip()


def generate_manim_code(
    script_content: str,
    problem: dict,
    client: Any,
    model: str = "claude-sonnet-4-6",
) -> str:
    """
    调用 Claude API 生成自包含的 Manim 动画代码。

    Returns:
        完整的 animation.py 文件内容（含基类 + ProblemScene）
    """
    key_formulas = "\n".join(f"  - {f}" for f in problem.get("key_formula", []))
    user_message = f"""请为以下物理题生成 Manim 动画场景代码（只输出 ProblemScene 类）：

题目主题: {problem.get('topic', '')}
题目ID: {problem.get('id', '')}

关键公式（需要在动画中展示）:
{key_formulas or '（无）'}

视频文案（动画需与此对应）:
{script_content[:1500]}
"""
    response = client.messages.create(
        model=model,
        max_tokens=3000,
        system=MANIM_SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_message}],
    )
    scene_class_code = _strip_fences(response.content[0].text)
    # 组合：前置基类 + 生成的场景类
    return MANIM_PREAMBLE + scene_class_code

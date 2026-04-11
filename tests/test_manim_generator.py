import ast
import pytest
from unittest.mock import MagicMock


MOCK_MANIM_CODE = '''"""Manim animation for problem 必修1-001."""
from manim import *

PHYSICS_BG = "#1a1a2e"
TEXT_COLOR = WHITE
FORMULA_COLOR = "#ffd700"
HIGHLIGHT_COLOR = "#e94560"
STEP_COLOR = "#00b4d8"
CN_FONT = "Microsoft YaHei"


class PhysicsScene(Scene):
    def setup(self):
        self.camera.background_color = PHYSICS_BG

    def cn_text(self, text, font_size=32, color=TEXT_COLOR):
        return Text(text, font=CN_FONT, font_size=font_size, color=color)

    def formula(self, tex, font_size=36, color=FORMULA_COLOR):
        return MathTex(tex, font_size=font_size, color=color)


class ProblemScene(PhysicsScene):
    def construct(self):
        title = self.cn_text("追及问题", font_size=40)
        self.play(Write(title))
        self.wait(1)
        self.play(FadeOut(title))
'''


def _make_mock_client(text: str):
    msg = MagicMock()
    msg.content = [MagicMock(text=text)]
    client = MagicMock()
    client.messages.create.return_value = msg
    return client


def test_generate_manim_code_returns_string():
    """generate_manim_code 应返回包含 ProblemScene 类的字符串。"""
    client = _make_mock_client(MOCK_MANIM_CODE)
    script_content = "## 开场\n[停顿0.5s]测试文案"
    problem = {"id": "必修1-001", "topic": "追及问题", "key_formula": ["s = v₀t + ½at²"]}

    from scripts.lib.manim_generator import generate_manim_code
    result = generate_manim_code(script_content, problem, client)

    assert isinstance(result, str)
    assert "ProblemScene" in result


def test_generate_manim_code_is_valid_python():
    """generate_manim_code 返回的代码应为有效的 Python 语法。"""
    client = _make_mock_client(MOCK_MANIM_CODE)

    from scripts.lib.manim_generator import generate_manim_code
    result = generate_manim_code("文案", {"id": "001", "topic": "追及", "key_formula": []}, client)

    # 不应抛出 SyntaxError
    try:
        ast.parse(result)
    except SyntaxError as e:
        pytest.fail(f"生成的代码语法错误：{e}")


def test_generate_manim_code_strips_markdown_fences():
    """generate_manim_code 应去掉 Claude 可能返回的 ```python ... ``` 围栏。"""
    fenced = f"```python\n{MOCK_MANIM_CODE}\n```"
    client = _make_mock_client(fenced)

    from scripts.lib.manim_generator import generate_manim_code
    result = generate_manim_code("文案", {"id": "001", "topic": "追及", "key_formula": []}, client)

    assert not result.startswith("```")
    assert not result.endswith("```")


def test_generate_manim_code_passes_problem_info():
    """generate_manim_code 应将题目关键信息传给 Claude。"""
    client = _make_mock_client(MOCK_MANIM_CODE)

    from scripts.lib.manim_generator import generate_manim_code
    generate_manim_code(
        "文案内容",
        {"id": "必修1-001", "topic": "追及问题UNIQUE_TOPIC", "key_formula": []},
        client,
    )

    call_str = str(client.messages.create.call_args)
    assert "UNIQUE_TOPIC" in call_str

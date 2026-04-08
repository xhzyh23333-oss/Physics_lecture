"""
Manim 场景基类，所有物理动画场景继承此类。
统一配色、字体、布局规范。
"""
from manim import *

# ── 配色规范 ──────────────────────────────────────────────
PHYSICS_BG = "#1a1a2e"        # 深蓝背景
TEXT_COLOR = WHITE            # 白色正文
FORMULA_COLOR = "#ffd700"     # 金色公式
HIGHLIGHT_COLOR = "#e94560"   # 红色强调
STEP_COLOR = "#00b4d8"        # 蓝色步骤标题
CORRECT_COLOR = "#06d6a0"     # 绿色正确答案

# ── 字体规范 ──────────────────────────────────────────────
CN_FONT = "Microsoft YaHei"   # 中文字体（Windows）
EN_FONT = "Consolas"          # 英文/数字字体


class PhysicsScene(Scene):
    """所有物理题动画的基类，统一背景色和工具方法。"""

    def setup(self):
        self.camera.background_color = PHYSICS_BG

    def cn_text(self, text: str, font_size: int = 32, color=TEXT_COLOR) -> Text:
        """创建中文 Text 对象。"""
        return Text(text, font=CN_FONT, font_size=font_size, color=color)

    def formula(self, tex: str, font_size: int = 36, color=FORMULA_COLOR) -> MathTex:
        """创建金色公式。"""
        return MathTex(tex, font_size=font_size, color=color)

    def step_title(self, text: str) -> Text:
        """创建步骤标题（蓝色，左对齐，顶部区域）。"""
        return Text(text, font=CN_FONT, font_size=28, color=STEP_COLOR)

    def pause_for_tts(self, seconds: float = 0.5):
        """插入与 TTS 停顿对应的等待时间。"""
        self.wait(seconds)

    def highlight_formula(self, mob: MathTex):
        """高亮强调一个公式（红色闪烁效果）。"""
        self.play(mob.animate.set_color(HIGHLIGHT_COLOR), run_time=0.3)
        self.wait(0.5)
        self.play(mob.animate.set_color(FORMULA_COLOR), run_time=0.3)

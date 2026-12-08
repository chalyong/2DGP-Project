from pico2d import load_font

import game_state
import tutorial
from ui_text import load_ui_font
import ui_text


class Hud:
    font = None

    def __init__(self):
        if Hud.font is None:
            Hud.font = load_ui_font(22)

    def update(self):
        pass

    def draw(self):
        amount = f"$ {game_state.money:,}"
        self.font.draw(20, 570, amount, (255, 239, 177))
        if game_state.fast_mode:
            self.font.draw(20, 540, "가속 x10", (120, 255, 160))
        tutorial.draw_panel()  # 우측 상단 튜토리얼 안내

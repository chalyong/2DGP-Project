from pico2d import load_font

import game_state
import tutorial


class Hud:
    font = None

    def __init__(self):
        if Hud.font is None:
            Hud.font = load_font(r"C:\Windows\Fonts\consolab.ttf", 22)

    def update(self):
        pass

    def draw(self):
        amount = f"$ {game_state.money:,}"
        self.font.draw(20, 570, amount, (255, 239, 177))
        if game_state.fast_mode:
            self.font.draw(20, 540, "FAST x10", (120, 255, 160))
        tutorial.draw_panel()  # 우측 상단 튜토리얼 안내

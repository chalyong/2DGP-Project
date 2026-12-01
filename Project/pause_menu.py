# 일시정지 메뉴: 하얀 반투명 판 위에 재개/종료 버튼 (ESC로 열고 닫기)
# + 메뉴 오른쪽에 엔딩까지의 목표 진행률(골드·요리 판매량) 표시
from pico2d import load_font, load_image

import camera
import game_clock
import game_state
import shop


class PauseMenu:
    """재개 = ESC 다시 누르기 또는 상단 버튼, 하단 버튼 = 'quit' 신호 (타이틀로 이동)."""

    panel = None
    buttons = None
    title_font = None
    item_font = None
    PANEL_SIZE = (386, 500)
    BUTTONS_SIZE = (326, 440)
    # 우측 목표판 (엔딩 진행률)
    GOAL_PANEL_SIZE = (190, 300)
    GOAL_PANEL_CENTER = (698, 300)

    def __init__(self):
        self.open = False
        self._was_locked = False

    def _ensure_assets(self):
        """캔버스 오픈 이후에 에셋 로드 (임포트 시점에는 renderer가 없음)."""
        if PauseMenu.panel is None:
            PauseMenu.panel = load_image("assets/ui/pause_panel.png")
            PauseMenu.buttons = load_image("assets/ui/pause_buttons.png")
            PauseMenu.title_font = load_font(r"C:\Windows\Fonts\consolab.ttf", 20)
            PauseMenu.item_font = load_font(r"C:\Windows\Fonts\consolab.ttf", 16)

    # --- lifecycle ---

    def open_menu(self, player):
        self.open = True
        self._was_locked = player.movement_locked
        player.set_movement_locked(True)
        game_clock.start_pause()

    def resume(self, player):
        self.open = False
        player.set_movement_locked(self._was_locked)
        game_clock.end_pause()

    # --- input ---

    def handle_event(self, event, player):
        """열려 있는 동안의 이벤트. 종료 버튼 클릭이면 'quit' 반환."""
        from sdl2 import SDL_MOUSEBUTTONDOWN

        if not self.open:
            return None
        if event.type == SDL_MOUSEBUTTONDOWN and getattr(event, "button", 1) == 1:
            x = event.x
            y = camera.SCREEN_HEIGHT - event.y
            bw, bh = self.BUTTONS_SIZE
            x0 = camera.SCREEN_WIDTH // 2 - bw // 2
            y0 = camera.SCREEN_HEIGHT // 2 - bh // 2
            if x0 <= x < x0 + bw and y0 <= y < y0 + bh:
                if y >= camera.SCREEN_HEIGHT // 2:
                    self.resume(player)  # 상단: 재개
                else:
                    return "quit"  # 하단: 타이틀로 이동 (play_mode가 처리)
        return None

    # --- draw ---

    def draw(self):
        if not self.open:
            return
        self._ensure_assets()
        cx = camera.SCREEN_WIDTH // 2
        cy = camera.SCREEN_HEIGHT // 2
        pw, ph = self.PANEL_SIZE
        bw, bh = self.BUTTONS_SIZE
        self.panel.draw(cx, cy, pw, ph)
        self.buttons.draw(cx, cy, bw, bh)
        self._draw_goal()

    def _draw_goal(self):
        """메뉴 오른쪽에 엔딩까지 남은 목표 (골드 + 요리 5종 판매량)."""
        pw, ph = self.GOAL_PANEL_SIZE
        cx, cy = self.GOAL_PANEL_CENTER
        self.panel.draw(cx, cy, pw, ph)
        left = cx - pw // 2 + 12
        top = cy + ph // 2
        self.title_font.draw(left, top - 34, "ENDING GOAL", (30, 110, 60))
        # 골드: 현재 / 목표
        self.item_font.draw(left, top - 66, "GOLD", (90, 90, 95))
        gold = game_state.money
        gold_color = (30, 120, 55) if gold >= game_state.ENDING_MONEY else (35, 35, 40)
        self.item_font.draw(
            left, top - 90, f"{gold:,}/{game_state.ENDING_MONEY:,}", gold_color
        )
        # 요리 5종 판매량: 아이콘 + 현재/목표
        y = top - 128
        for name, _groups in game_state.RECIPES:
            count = game_state.dish_sales.get(name, 0)
            shop.draw_item_icon(name, left + 16, y + 4, size=30, prefer_item=True)
            color = (
                (30, 120, 55)
                if count >= game_state.ENDING_DISH_COUNT
                else (35, 35, 40)
            )
            self.item_font.draw(
                left + 38, y - 4, f"{count}/{game_state.ENDING_DISH_COUNT}", color
            )
            y -= 36

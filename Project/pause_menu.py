# 일시정지 메뉴: 하얀 반투명 판 위에 재개/종료 버튼 (ESC로 열고 닫기)
from pico2d import load_image

import camera
import game_clock


class PauseMenu:
    """재개 = ESC 다시 누르기 또는 상단 버튼 클릭, 종료 = 하단 버튼 클릭만."""

    panel = None
    buttons = None
    PANEL_SIZE = (386, 500)
    BUTTONS_SIZE = (326, 440)

    def __init__(self):
        self.open = False
        self._was_locked = False

    def _ensure_assets(self):
        """캔버스 오픈 이후에 에셋 로드 (임포트 시점에는 renderer가 없음)."""
        if PauseMenu.panel is None:
            PauseMenu.panel = load_image("assets/ui/pause_panel.png")
            PauseMenu.buttons = load_image("assets/ui/pause_buttons.png")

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
                    return "quit"  # 하단: 종료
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

# 요리사 제작 메뉴 (뷔페_PRD 3.3)
# b6: 상호작용으로 메뉴 진입 (임시: 클릭 즉시 제작 — b7~b10에서 수량 설정 + 리듬게임으로 교체)
from pico2d import get_time, load_font, load_image
from sdl2 import (
    SDL_KEYDOWN,
    SDL_MOUSEBUTTONDOWN,
    SDL_MOUSEWHEEL,
    SDLK_SPACE,
)

import camera
import game_state
import shop
import sfx
from rhythm import RhythmGame
from ui_text import load_ui_font
import ui_text

TOAST_SECONDS = 3.0  # 요리 완료 월드 알림 표시 시간


class CookMenu:
    panel = None
    title_font = None
    item_font = None
    description_font = None
    detail_font = None

    ITEMS_PER_PAGE = 3
    ROW_Y0 = 360
    ROW_SPACING = 80

    def __init__(self, player, chef):
        self.player = player
        self.chef = chef
        self.open = False
        self.page = 0
        self.page_change_time = -0.2
        self.quantities = {}  # 레시피명 -> 요청 수량 (페이지를 넘어 유지)
        self.rhythm = None  # 제작 요청 시 열리는 리듬게임 (rhythm.RhythmGame)
        self.toast_lines = []  # 리듬게임 종료 요약 월드 알림
        self.toast_time = -2.0
        self.message = None
        self.message_time = -2.0
        if CookMenu.panel is None:
            CookMenu.panel = load_image("assets/ui/shop_panel.png")
        if CookMenu.title_font is None:
            CookMenu.title_font = load_ui_font(28)
        if CookMenu.item_font is None:
            CookMenu.item_font = load_ui_font(20)
        if CookMenu.description_font is None:
            CookMenu.description_font = load_ui_font(14)
        if CookMenu.detail_font is None:
            CookMenu.detail_font = load_ui_font(16)

    def handle_event(self, event):
        if self.rhythm is not None:
            self.rhythm.handle_event(event)
        if (
            event.type == SDL_KEYDOWN
            and event.key == SDLK_SPACE
            and abs(self.player.x - self.chef.x) <= 40
            and abs(self.player.y - self.chef.y) <= 40
        ):
            self.open = not self.open
            self.player.set_movement_locked(
                self.open or self.rhythm is not None
            )
            if not self.open:
                self.page = 0
                self.quantities.clear()
        elif (
            event.type == SDL_MOUSEWHEEL
            and self.open
            and get_time() - self.page_change_time >= 0.2
        ):
            page_count = self._page_count()
            if page_count <= 1:
                return
            if event.y < 0:
                self.page = min(self.page + 1, page_count - 1)
            elif event.y > 0:
                self.page = max(self.page - 1, 0)
            else:
                return
            self.page_change_time = get_time()
        elif (
            event.type == SDL_MOUSEBUTTONDOWN
            and self.open
            and getattr(event, "button", 1) == 1
        ):
            x = event.x
            y = camera.SCREEN_HEIGHT - event.y
            if 300 <= x < 520 and 110 <= y <= 150:
                self._submit()
                return
            rows = list(game_state.RECIPES)
            start = self.page * self.ITEMS_PER_PAGE
            for index, (name, groups) in enumerate(
                rows[start : start + self.ITEMS_PER_PAGE]
            ):
                row_y = self.ROW_Y0 - index * self.ROW_SPACING
                if not row_y - 40 <= y <= row_y + 20:
                    continue
                quantity = self.quantities.get(name, 0)
                if 430 <= x < 465:
                    self._set_quantity(name, quantity - 1)
                    return
                if 500 <= x < 535:
                    self._set_quantity(name, quantity + 1)
                    return
                if 545 <= x < 610:
                    self._set_quantity(name, self._max_feasible(name))
                    return

    def _recipe_groups(self, name):
        for recipe_name, groups in game_state.RECIPES:
            if recipe_name == name:
                return groups
        return ()

    def _requests_with(self, name, quantity):
        """이 요리의 수량을 quantity로 바꾼 전체 요청 목록."""
        proposed = dict(self.quantities)
        proposed[name] = quantity
        return [(n, q) for n, q in proposed.items() if q > 0]

    def _feasible(self, name, quantity):
        """다른 요리의 요청분까지 포함해 재료로 전량 공급 가능해야 수량 변경 허용."""
        return game_state.can_supply(self._requests_with(name, quantity))

    def _set_quantity(self, name, quantity):
        """수량 변경: 공급 가능할 때만 적용 — 한도에서의 +1은 무시된다."""
        sfx.play("click")
        if quantity < 0:
            return
        if self._feasible(name, quantity):
            self.quantities[name] = quantity

    def _max_feasible(self, name):
        """다른 요청분을 제외하고 이 요리에 줄 수 있는 최대 수량 (MAX 버튼)."""
        bound = None
        for group in self._recipe_groups(name):
            total = sum(
                game_state.collected_items.get(key, 0) for key in group
            )
            bound = total if bound is None else min(bound, total)
        if bound is None:
            return 0
        low = self.quantities.get(name, 0)  # 현재 값은 항상 공급 가능(불변식)
        high = bound + 1  # 항상 불가능한 쪽
        while low + 1 < high:
            mid = (low + high) // 2
            if self._feasible(name, mid):
                low = mid
            else:
                high = mid
        return low

    def _total_cost(self):
        """현재 요청의 재료별 총 소비량 (요리 간 공유 재료 반영)."""
        requests = [
            (n, q) for n, q in self.quantities.items() if q > 0
        ]
        ok, cost = game_state.simulate_consume(requests)
        return cost if ok else None

    def _draw_cost(self):
        cost = self._total_cost()
        if not cost:
            return
        parts = [
            f"{key.upper()} {value}"
            for key, value in cost.items()
            if value > 0
        ]
        lines, current = [], ""
        for part in parts:
            candidate = f"{current} · {part}" if current else part
            if len(candidate) > 58 and current:
                lines.append(current)
                current = part
            else:
                current = candidate
        if current:
            lines.append(current)
        for index, line in enumerate(lines[:2]):
            text = f"재료 {line}" if index == 0 else line
            self.detail_font.draw(110, 166 - index * 16, text, (200, 205, 215))

    def _submit(self):
        """요청 수량만큼 제작 (뷔페_PRD 3.3): 전량 검증 후 소비, 부족분은 오류 표시."""
        sfx.play("click")
        requests = [
            (name, quantity)
            for name, quantity in self.quantities.items()
            if quantity > 0
        ]
        if not requests:
            self.message = "수량을 먼저 설정하세요"
            self.message_time = get_time()
            return
        cooked = []
        failed = []
        for name, quantity in requests:
            ok, detail = game_state.consume_ingredients(name, quantity)
            if ok:
                cooked.append((name, quantity))
            elif detail not in failed:
                failed.append(detail)
        if failed:
            # 오류 상태 우선 표시 (PRD: 부족한 요리는 제작되지 않음)
            self.message = " / ".join(failed)
        else:
            self.message = "요청 " + ", ".join(
                f"{ui_text.display_name(name)} x{quantity}"
                for name, quantity in cooked
            )
        self.message_time = get_time()
        if cooked:
            # 리듬게임 판으로 이어감 (b9: 표시·낙하, b10: 판정·보상)
            # 리듬게임 중에는 레인키가 이동하지 않도록 잠금 유지
            self.rhythm = RhythmGame(cooked, failed)
            self.toast_lines = []
            self.open = False
            self.player.set_movement_locked(True)
            self.page = 0
            self.quantities.clear()

    def _page_count(self):
        return max(
            1,
            (len(game_state.RECIPES) + self.ITEMS_PER_PAGE - 1)
            // self.ITEMS_PER_PAGE,
        )

    def update(self):
        if self.message and get_time() - self.message_time >= 1.5:
            self.message = None
        if self.rhythm is not None:
            # 리듬게임 중 이동 잠금 유지 (다른 UI가 잠금을 해제해도 재적용)
            self.player.set_movement_locked(True)
            self.rhythm.update()
            if self.rhythm.done:
                self._show_toast(self.rhythm)
                self.rhythm = None
                if not self.open:
                    self.player.set_movement_locked(False)

    def _show_toast(self, rhythm):
        """리듬게임 종료 요약과 획득량을월드 알림으로 표시 (PRD 3.3)."""
        awards = ", ".join(
            f"{name} x{count}" for name, count in rhythm.awards.items()
        )
        self.toast_lines = [
            f"완성 {awards}" if awards else "요리 없음",
            rhythm.summary,
        ]
        self.toast_time = get_time()

    def draw(self):
        if self.open:
            self._draw_panel()
        if self.rhythm is not None:
            self.rhythm.draw()
        if self.toast_lines and get_time() - self.toast_time < TOAST_SECONDS:
            line1, line2 = self.toast_lines
            self.item_font.draw(
                400 - int(len(line1) * 5.5), 545, line1, (255, 224, 120)
            )
            self.detail_font.draw(
                400 - int(len(line2) * 4.5), 518, line2, (235, 235, 235)
            )

    def _draw_panel(self):
        self.page = min(self.page, self._page_count() - 1)
        self.panel.draw_to_origin(40, 100)
        self.title_font.draw(
            300,
            455,
            f"요리 만들기  {self.page + 1}/{self._page_count()}",
            (255, 239, 177),
        )

        rows = list(game_state.RECIPES)
        start = self.page * self.ITEMS_PER_PAGE
        for index, (name, groups) in enumerate(
            rows[start : start + self.ITEMS_PER_PAGE]
        ):
            y = self.ROW_Y0 - index * self.ROW_SPACING
            shop.draw_item_icon(name, 120, y, prefer_item=True)
            self.item_font.draw(
                165, y, ui_text.display_name(name), (235, 235, 235)
            )
            ingredients = " + ".join(
                "/".join(ui_text.display_name(key) for key in group)
                for group in groups
            )
            self.description_font.draw(165, y - 20, ingredients, (180, 190, 205))
            quantity = self.quantities.get(name, 0)
            quantity_color = (255, 224, 120) if quantity else (140, 150, 165)
            self.item_font.draw(440, y, "-", (235, 235, 235))
            self.item_font.draw(470, y, str(quantity), quantity_color)
            self.item_font.draw(510, y, "+", (235, 235, 235))
            self.description_font.draw(550, y, "MAX", (180, 190, 205))
            cooked = game_state.cooked_items.get(name, 0)
            self.item_font.draw(640, y, f"x {cooked}", (255, 224, 120))

        if self.message:
            self.item_font.draw(300, 430, self.message, (255, 150, 120))
        self._draw_cost()
        total = sum(self.quantities.values())
        cook_color = (255, 224, 120) if total else (140, 150, 165)
        self.item_font.draw(340, 128, f"[ 요리 x{total} ]", cook_color)
        self.detail_font.draw(110, 128, "SPACE: 닫기", (180, 190, 205))

# 우측 하단 목표 토스트: 돈 획득·요리 판매 시 진행률을 잠시 표시
import camera
import game_state
from pico2d import get_time, load_font, load_image
from ui_text import load_ui_font
import ui_text

TTL_SECONDS = 3.0
MAX_LINES = 3
PANEL_WIDTH = 240
LINE_HEIGHT = 30
PANEL_PAD = 10

_font = None
_panel = None
_lines = []  # {"kind": "gold"|"dish", "name": ..., "expires": 게임 시각}


def notify_gold():
    """돈을 얻으면 골드 목표 진행을 표시."""
    _push({"kind": "gold"})


def notify_dish(name):
    """요리가 팔리면 해당 요리의 목표 진행을 표시."""
    _push({"kind": "dish", "name": name})


def _push(item):
    global _lines

    item["expires"] = get_time() + TTL_SECONDS
    # 같은 항목은 갱신(만료 연장)하고 맨 뒤로, 최대 MAX_LINES개 유지
    _lines = [
        line
        for line in _lines
        if not (
            line["kind"] == item["kind"] and line.get("name") == item.get("name")
        )
    ]
    _lines.append(item)
    del _lines[:-MAX_LINES]


def update():
    """만료된 토스트를 제거한다."""
    global _lines

    now = get_time()
    _lines = [line for line in _lines if line["expires"] > now]


def draw():
    """우측 하단에 목표 진행 토스트를 쌓아 그린다."""
    if not _lines:
        return
    global _font, _panel
    if _font is None:
        _font = load_ui_font(16)
        _panel = load_image("assets/ui/pause_panel.png")
    height = LINE_HEIGHT * len(_lines) + PANEL_PAD * 2
    right = camera.SCREEN_WIDTH - 8
    bottom = 8
    _panel.draw(
        right - PANEL_WIDTH / 2, bottom + height / 2, PANEL_WIDTH, height
    )
    left = right - PANEL_WIDTH + PANEL_PAD
    top = bottom + height - PANEL_PAD
    for index, line in enumerate(_lines):
        baseline = top - LINE_HEIGHT + 8 - index * LINE_HEIGHT
        if line["kind"] == "gold":
            gold = game_state.money
            color = (
                (30, 120, 55)
                if gold >= game_state.ENDING_MONEY
                else (35, 35, 40)
            )
            _font.draw(
                left,
                baseline,
                f"골드  {gold:,}/{game_state.ENDING_MONEY:,}",
                color,
            )
        else:
            name = line["name"]
            count = game_state.dish_sales.get(name, 0)
            color = (
                (30, 120, 55)
                if count >= game_state.ENDING_DISH_COUNT
                else (35, 35, 40)
            )
            import shop  # 순환 import 방지 — 드로우 시점에만 연결

            shop.draw_item_icon(name, left + 14, baseline, size=24, prefer_item=True)
            _font.draw(
                left + 34,
                baseline,
                f"{count}/{game_state.ENDING_DISH_COUNT}",
                color,
            )

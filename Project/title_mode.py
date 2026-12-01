# 타이틀 화면 모드 — START/LOAD/QUIT 버튼과 로드 메뉴
# main.py는 이 모드와 play_mode 사이의 루프 전환만 담당한다.
from pico2d import (
    clear_canvas,
    get_events,
    load_font,
    load_image,
    update_canvas,
)
import pico2d.pico2d as _pico2d_core
from sdl2 import (
    SDL_KEYDOWN,
    SDL_MOUSEBUTTONDOWN,
    SDL_QUIT,
    SDLK_ESCAPE,
    SDL_RenderClear,
    SDL_SetRenderDrawColor,
)

import camera
import sfx
from save_menu import SaveMenu

quit = False  # True면 메인 루프 종료
next_mode = None  # 전환할 모드 (play_mode)

save_menu = SaveMenu()

# 버튼 클릭 영역 (x0, y0, x1, y1 — bottom-origin, 이미지 아래쪽 어두운 영역)
START_RECT = (180, 80, 320, 130)
LOAD_RECT = (340, 80, 460, 130)
QUIT_RECT = (480, 80, 610, 130)

_title_image = None
_title_font = None


def _ensure_assets():
    global _title_image, _title_font
    if _title_image is None:
        _title_image = load_image("assets/ui/title.png")
        _title_font = load_font(r"C:\Windows\Fonts\consolab.ttf", 28)


def _in_rect(rect, x, y):
    x0, y0, x1, y1 = rect
    return x0 <= x <= x1 and y0 <= y <= y1


def _start_game():
    global next_mode
    import play_mode
    play_mode.begin_new()
    next_mode = play_mode


def _on_loaded():
    """타이틀 LOAD 슬롯 클릭 성공 — 저장을 불러오고 플레이로 전환."""
    global next_mode
    import play_mode
    play_mode.begin_loaded()
    next_mode = play_mode


save_menu.on_load = _on_loaded


def handle_events():
    global quit

    for event in get_events():
        if event.type == SDL_QUIT:
            quit = True
        elif event.type == SDL_KEYDOWN and event.key == SDLK_ESCAPE:
            if save_menu.open:
                save_menu.close()
            else:
                quit = True  # 타이틀에서 ESC = 종료
        elif save_menu.open:
            save_menu.handle_event(event, None)
        elif (
            event.type == SDL_MOUSEBUTTONDOWN
            and getattr(event, "button", 1) == 1
        ):
            x = event.x
            y = camera.SCREEN_HEIGHT - event.y
            if _in_rect(START_RECT, x, y):
                sfx.play("click")
                _start_game()
            elif _in_rect(LOAD_RECT, x, y):
                sfx.play("click")
                save_menu.open_menu(None, mode="load", show_modes=False)
            elif _in_rect(QUIT_RECT, x, y):
                sfx.play("click")
                quit = True


def update():
    pass  # 타이틀에는 게임 로직이 없다


def render():
    # clear 색 = 검정(0,0,0) — 이미지 여백(letterbox)
    if _pico2d_core.renderer is not None:
        SDL_SetRenderDrawColor(_pico2d_core.renderer, 0, 0, 0, 255)
        SDL_RenderClear(_pico2d_core.renderer)
    else:
        clear_canvas()
    _ensure_assets()
    # 타이틀 이미지를 화면에 맞춰 비율 유지로맞춤
    w, h = _title_image.w, _title_image.h
    scale = min(camera.SCREEN_WIDTH / w, camera.SCREEN_HEIGHT / h)
    _title_image.draw(
        camera.SCREEN_WIDTH // 2,
        camera.SCREEN_HEIGHT // 2,
        round(w * scale),
        round(h * scale),
    )
    # 버튼 라벨
    for rect, label in (
        (START_RECT, "START"),
        (LOAD_RECT, "LOAD"),
        (QUIT_RECT, "QUIT"),
    ):
        cx = (rect[0] + rect[2]) // 2
        cy = (rect[1] + rect[3]) // 2
        _title_font.draw(cx - len(label) * 8, cy - 10, label, (255, 230, 120))
    save_menu.draw()
    update_canvas()

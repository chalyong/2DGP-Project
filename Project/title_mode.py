# 타이틀 화면 모드 — START/LOAD/QUIT 버튼과 로드 메뉴
# main.py는 이 모드와 play_mode 사이의 루프 전환만 담당한다.
from pico2d import (
    clear_canvas,
    get_events,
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

# 타이틀 이미지 안에 그려진 버튼 (이미지 좌표, top-origin) — START/LOAD/QUIT
_IMAGE_BUTTONS = (
    ("START", 628, 306, 744, 401),
    ("LOAD", 628, 425, 744, 509),
    ("QUIT", 628, 533, 744, 617),
)

_title_image = None


def _ensure_assets():
    global _title_image
    if _title_image is None:
        _title_image = load_image("assets/ui/title.png")


def _button_rects():
    """이미지 버튼을 화면 좌표(bottom-origin)로 변환 — 전체화면 맞춤 기준."""
    w, h = _title_image.w, _title_image.h
    scale = max(camera.SCREEN_WIDTH / w, camera.SCREEN_HEIGHT / h)
    rects = {}
    for name, x0, y0, x1, y1 in _IMAGE_BUTTONS:
        sx0 = (x0 - w / 2) * scale + camera.SCREEN_WIDTH / 2
        sx1 = (x1 - w / 2) * scale + camera.SCREEN_WIDTH / 2
        # 이미지 top-origin y → 화면 bottom-origin y
        sy1 = camera.SCREEN_HEIGHT / 2 - (y0 - h / 2) * scale
        sy0 = camera.SCREEN_HEIGHT / 2 - (y1 - h / 2) * scale
        rects[name] = (sx0, sy0, sx1, sy1)
    return rects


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
            for name, rect in _button_rects().items():
                if _in_rect(rect, x, y):
                    sfx.play("click")
                    if name == "START":
                        _start_game()
                    elif name == "LOAD":
                        save_menu.open_menu(None, mode="load", show_modes=False)
                    else:  # QUIT
                        quit = True
                    break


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
    # 타이틀 이미지를 화면에 꽉 차게 (비율 유지, 넘치는 부분은 크롭)
    w, h = _title_image.w, _title_image.h
    scale = max(camera.SCREEN_WIDTH / w, camera.SCREEN_HEIGHT / h)
    _title_image.draw(
        camera.SCREEN_WIDTH // 2,
        camera.SCREEN_HEIGHT // 2,
        round(w * scale),
        round(h * scale),
    )
    # 버튼은 이미지에 그려져 있으므로 그리지 않는다
    save_menu.draw()
    update_canvas()

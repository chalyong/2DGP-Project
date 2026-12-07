"""HARVEST TABLE 실행 진입점.

EXE 실행 시 에셋 경로와 세이브 경로를 다르게 처리한다.
- 에셋: PyInstaller가 추출한 sys._MEIPASS (onefile은 임시 폴더, onedir은 _internal)
- 세이브: EXE가 있는 폴더 (사용자 파일 — 임시 폴더에 두면 삭제됨)
"""
import os
import sys


def _resolve_asset_dir():
    """에셋 기준 디렉터리.

    PyInstaller는 실행 시 데이터를 sys._MEIPASS로 추출한다.
    onefile은 임시 폴더, onedir은 exe 옆 _internal 폴더가 된다.
    프로젝트 모듈과 에셋이 같은 위치에 있어야 상대경로 로드가 가능하다.
    """
    if getattr(sys, "frozen", False):
        meipass = getattr(sys, "_MEIPASS", None)
        if meipass and os.path.isdir(meipass):
            return meipass
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


# pico2d resolves asset paths relative to the current working directory.
# Keep the game runnable from the repo root, VSCode, or the Project folder.
os.chdir(_resolve_asset_dir())

import game_clock  # 일시정지 시계 — 게임 모듈 import보다 반드시 먼저 와야 한다

from pico2d import close_canvas, delay, load_music, open_canvas
import pico2d.pico2d as _pico2d_core  # 렌더러·윈도우 전역이 보관된 서브모듈
from sdl2 import (
    SDL_RenderSetLogicalSize,
    SDL_SetWindowFullscreen,
    SDL_WINDOW_FULLSCREEN_DESKTOP,
)

import camera
import title_mode
import play_mode

# 배경음악 재생 유지용 참조 (참조 없으면 GC가 음악을 해제함)
background_music = None


def setup_logical_scale():
    """논리 좌표 800×600 유지 — 윈도우/전체화면 크기와 무관하게 스케일링.

    렌더러가 화면 크기에 맞춰 알아서 확대/축소하므로 물체 비율이 그대로 유지된다.
    """
    # pico2d의 렌더러는 서브모듈(pico2d.pico2d) 전역에 존재
    if _pico2d_core.renderer is not None:
        SDL_RenderSetLogicalSize(
            _pico2d_core.renderer, camera.SCREEN_WIDTH, camera.SCREEN_HEIGHT
        )


def setup_fullscreen():
    """데스크톱 전체화면으로 전환 (해상도 모드 변경 없음 — 현재 해상도 유지).

    해상도·종횡비와 무관하게 논리 800×600 스케일링이 적용된다.
    """
    if _pico2d_core.window is not None:
        SDL_SetWindowFullscreen(
            _pico2d_core.window, SDL_WINDOW_FULLSCREEN_DESKTOP
        )


def start_background_music():
    """main_music를 배경음악으로 무한 반복 재생 (오디오 불가 환경은 무시)."""
    global background_music
    try:
        background_music = load_music("assets/music/main_music.mp3")
        background_music.set_volume(48)
        background_music.repeat_play()
    except IOError:
        print("background music unavailable")


if __name__ == "__main__":
    open_canvas()
    setup_logical_scale()
    setup_fullscreen()
    start_background_music()
    mode = title_mode
    try:
        while True:
            mode.handle_events()
            mode.update()
            mode.render()
            delay(0.01)
            if mode.quit:
                break
            if mode.next_mode is not None:
                nxt = mode.next_mode
                mode.next_mode = None
                mode = nxt
    except Exception as exc:  # 조용히 죽지 않도록 로그 남김
        import traceback

        detail = traceback.format_exc()
        print(detail)
        try:
            with open("error.log", "w", encoding="utf-8") as log:
                log.write(detail)
        except OSError:
            pass
        raise
    finally:
        close_canvas()

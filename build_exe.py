"""EXE 빌드 스크립트 (PyInstaller).

사용법:
    python build_exe.py            # 폴더 배포 (dist/HARVEST_TABLE/HARVEST_TABLE.exe)
    python build_exe.py --onefile  # 단일 파일 (dist/HARVEST_TABLE.exe)
    python build_exe.py --console  # 콘솔 표시 (디버깅 — traceback 확인용)

주의: 이 스크립트는 venv 안의 Python으로 실행해야 한다
      (venv\\Scripts\\python.exe build_exe.py)
"""
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.join(ROOT, "Project")
ENTRY = os.path.join(PROJECT, "main.py")
NAME = "HARVEST_TABLE"
BUILD_DIR = os.path.join(ROOT, "build_exe")
DIST_DIR = os.path.join(ROOT, "dist")

# 빌드에 포함할 에셋 (samples 는 게임에서 사용하지 않음)
ASSET_DIRS = (
    "Audio",
    "background",
    "buildings",
    "farm_tile",
    "item",
    "music",
    "npc",
    "player",
    "ui",
)


def _pico2d_data_dir():
    """pico2d 패키지의 data 폴더 (번들 폰트)."""
    import pico2d

    return os.path.join(os.path.dirname(pico2d.__file__), "data")


def _sdl2_dll_dir():
    """SDL2 네이티브 DLL 폴더 (pysdl2-dll)."""
    import sdl2dll

    return os.path.join(os.path.dirname(sdl2dll.__file__), "dll")


def build(onefile=False, console=False):
    if not os.path.exists(ENTRY):
        print(f"entry not found: {ENTRY}")
        return 1

    # 콘솔 빌드는 배포본을 덮어쓰지 않도록 별도 폴더로 输出
    dist_path = os.path.join(DIST_DIR, "debug") if console else DIST_DIR

    args = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--name",
        NAME,
        "--distpath",
        dist_path,
        "--workpath",
        BUILD_DIR,
        "--specpath",
        BUILD_DIR,
    ]

    if console:
        # 디버깅용 — 콘솔에 traceback이 표시된다
        args.append("--console")
    else:
        # 창 모드(콘솔 없음) — 게임 배포용
        args.append("--windowed")

    args += [
        # 숨겨진 임포트 — SDL2 서브모듈과 자동화 라이브러리
        "--hidden-import",
        "sdl2.sdlmixer",
        "--hidden-import",
        "sdl2.sdlttf",
        "--hidden-import",
        "sdl2.sdlimage",
        "--hidden-import",
        "transitions",
        # 분석 제외 (속도) — 게임이 사용하지 않는 큰 라이브러리
        "--exclude-module",
        "numpy",
        "--exclude-module",
        "matplotlib",
        "--exclude-module",
        "tkinter",
        "--exclude-module",
        "unittest",
        "--exclude-module",
        "pydoc",
        "--exclude-module",
        "doctest",
    ]

    if onefile:
        args.append("--onefile")
    else:
        args.append("--onedir")

    # 에셋 추가 (assets/<name>)
    for name in ASSET_DIRS:
        src = os.path.join(PROJECT, "assets", name)
        if not os.path.isdir(src):
            print(f"skip missing asset dir: {src}")
            continue
        args += ["--add-data", f"{src}{os.pathsep}assets/{name}"]

    # SDL2 DLL — sdl2dll/dll 폴더를 그대로 배치 (pico2d가 PYSDL2_DLL_PATH로 참조)
    dll_dir = _sdl2_dll_dir()
    if os.path.isdir(dll_dir):
        args += ["--add-data", f"{dll_dir}{os.pathsep}sdl2dll/dll"]
    else:
        print(f"warning: SDL2 dll dir missing: {dll_dir}")

    # pico2d data (번들 폰트)
    pico_data = _pico2d_data_dir()
    if os.path.isdir(pico_data):
        args += ["--add-data", f"{pico_data}{os.pathsep}pico2d/data"]

    args.append(ENTRY)

    print("running PyInstaller...")
    result = subprocess.run(args, cwd=ROOT)
    if result.returncode != 0:
        print(f"build failed: {result.returncode}")
        return result.returncode

    if onefile:
        exe = os.path.join(dist_path, f"{NAME}.exe")
    else:
        exe = os.path.join(dist_path, NAME, f"{NAME}.exe")
    if os.path.exists(exe):
        size = os.path.getsize(exe) / (1024 * 1024)
        print(f"OK -> {exe} ({size:.1f} MB)")
    else:
        print("exe not found after build")
        return 1
    return 0


def clean():
    for path in (BUILD_DIR, DIST_DIR):
        if os.path.isdir(path):
            shutil.rmtree(path)
            print(f"removed {path}")


if __name__ == "__main__":
    args = sys.argv[1:]
    if "--clean" in args:
        clean()
        sys.exit(0)
    sys.exit(
        build(
            onefile="--onefile" in args,
            console="--console" in args,
        )
    )

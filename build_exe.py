"""EXE 빌드 스크립트 (PyInstaller).

사용법:
    python build_exe.py                 # 폴더 배포 (dist/HARVEST_TABLE/HARVEST_TABLE.exe)
    python build_exe.py --onefile       # 단일 파일 (dist/HARVEST_TABLE.exe)
    python build_exe.py --console       # 콘솔 표시 (디버깅: traceback 확인용)
    python build_exe.py --zip           # 배포용 zip 생성 (dist/HARVEST_TABLE_v*.zip)
    python build_exe.py --clean         # 빌드 산출물 삭제
    python build_exe.py --smoke         # 빌드 후 실행 확인 (구동 smoke test)

주의: 이 스크립트는 venv 안의 Python으로 실행해야 한다
      (venv\\Scripts\\python.exe build_exe.py)
"""
import argparse
import datetime
import os
import shutil
import subprocess
import sys
import time
import zipfile

ROOT = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.join(ROOT, "Project")
ENTRY = os.path.join(PROJECT, "main.py")
NAME = "HARVEST_TABLE"
VERSION = "1.0.0"
BUILD_DIR = os.path.join(ROOT, "build_exe")
DIST_DIR = os.path.join(ROOT, "dist")
DEBUG_DIR = os.path.join(DIST_DIR, "debug")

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

# 게임에서 사용하지 않는 모듈 — EXE 크기 축소
# (파이프라인에 pip·setuptools 등이 대량 포함되어 빌드 크기가 불필요하게 커진다)
EXCLUDED_MODULES = (
    # 빌드 도구 — 런타임 불필요
    "pip",
    "setuptools",
    "pkg_resources",
    "PyInstaller",
    "altgraph",
    # 네트워크·문서 포맷 — 게임 미사용
    "email",
    "http",
    "xml",
    "sqlite3",
    # 개발 도구
    "test",
    "unittest",
    "pydoc",
    "doctest",
    "lib2to3",
    "distutils",
    "tkinter",
    "numpy",
    "matplotlib",
    "IPython",
    "notebook",
    # 게임 미사용 표준 라이브러리 (게임 코드에서 import 하지 않음)
    # 주의: ast·dis·tokenize·token 은 PyInstaller 런타임 훅(pyi_rth_inspect)이
    #       필요로 하므로 제외하면 안 된다
    "py_compile",
    "pprint",
    "tracemalloc",
    "statistics",
    "gettext",
    "csv",
    "socket",
    "ipaddress",
    "stringprep",
    "quopri",
    "decimal",
    "fractions",
    "difflib",
    "filecmp",
)

# 숨겨진 임포트 — 정적 분석에 잡히지 않는 SDL2 서브모듈과 자동화 라이브러리
HIDDEN_IMPORTS = (
    "sdl2.sdlmixer",
    "sdl2.sdlttf",
    "sdl2.sdlimage",
    "transitions",
)


# --- 유틸 ---

def _pico2d_data_dir():
    """pico2d 패키지의 data 폴더 (번들 폰트)."""
    import pico2d

    return os.path.join(os.path.dirname(pico2d.__file__), "data")


def _sdl2_dll_dir():
    """SDL2 네이티브 DLL 폴더 (pysdl2-dll)."""
    import sdl2dll

    return os.path.join(os.path.dirname(sdl2dll.__file__), "dll")


def _git_commit():
    """현재 커밋 해시 (git 없으면 None)."""
    try:
        out = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=10,
        )
        return out.stdout.strip() if out.returncode == 0 else None
    except (OSError, subprocess.SubprocessError):
        return None


def _pyinstaller_version():
    try:
        import PyInstaller

        return PyInstaller.__version__
    except ImportError:
        return "(미설치)"


def _write_version_file(path):
    """Windows VERSIONINFO 리소스 파일 생성 (실행 파일 속성에서 버전 확인)."""
    parts = [int(p) for p in VERSION.split(".")]
    while len(parts) < 4:
        parts.append(0)
    content = f"""VSVersionInfo(
  ffi=FixedFileInfo(
    filevers=({parts[0]}, {parts[1]}, {parts[2]}, {parts[3]}),
    prodvers=({parts[0]}, {parts[1]}, {parts[2]}, {parts[3]}),
    mask=0x3f,
    flags=0x0,
    OS=0x40004,
    fileType=0x1,
    subtype=0x0,
    date=(0, 0)
  ),
  kids=[
    StringFileInfo([
      StringTable(
        '040904B0',
        [StringStruct('CompanyName', 'HARVEST TABLE'),
         StringStruct('FileDescription', 'HARVEST TABLE - 2D 타이쿤 게임'),
         StringStruct('FileVersion', '{VERSION}'),
         StringStruct('InternalName', '{NAME}'),
         StringStruct('OriginalFilename', '{NAME}.exe'),
         StringStruct('ProductName', 'HARVEST TABLE'),
         StringStruct('ProductVersion', '{VERSION}')])
    ]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])
  ]
)
"""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    return path


def _asset_manifest():
    """에셋 폴더별 파일 수를 조사한다. 없는 폴더는 (name, None)."""
    manifest = []
    for name in ASSET_DIRS:
        src = os.path.join(PROJECT, "assets", name)
        if not os.path.isdir(src):
            manifest.append((name, None))
            continue
        count = sum(len(files) for _, _, files in os.walk(src))
        manifest.append((name, count))
    return manifest


def _write_build_info(path, exe_path, elapsed, onefile):
    """배포용 빌드 정보 파일."""
    commit = _git_commit()
    size = os.path.getsize(exe_path) / (1024 * 1024)
    lines = [
        f"{NAME} {VERSION} 빌드 정보",
        "=" * 40,
        f"빌드 시각  : {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"커밋      : {commit or '(git 정보 없음)'}",
        f"Python    : {sys.version.split()[0]}",
        f"PyInstaller: {_pyinstaller_version()}",
        f"형식      : {'단일 파일 (--onefile)' if onefile else '폴더 배포 (--onedir)'}",
        f"크기      : {size:.1f} MB",
        f"소요시간  : {elapsed:.0f}초",
        "",
        "포함 에셋",
    ]
    for name, count in _asset_manifest():
        suffix = f" ({count}개)" if count is not None else " (없음)"
        lines.append(f"  - assets/{name}{suffix}")
    lines.append("")
    # utf-8-sig — Windows 메모장에서 한글 깨짐 없이 열리도록 BOM 부착
    with open(path, "w", encoding="utf-8-sig") as f:
        f.write("\n".join(lines))


def _make_zip(source_dir, zip_path):
    """배포 폴더를 zip으로 압축."""
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for folder, _dirs, files in os.walk(source_dir):
            for file in files:
                full = os.path.join(folder, file)
                zf.write(full, os.path.relpath(full, os.path.dirname(source_dir)))
    size = os.path.getsize(zip_path) / (1024 * 1024)
    print(f"OK -> {zip_path} ({size:.1f} MB)")


# --- 빌드 ---

def build(onefile=False, console=False, make_zip=False, smoke=False):
    if not os.path.exists(ENTRY):
        print(f"entry not found: {ENTRY}")
        return 1

    # 콘솔 빌드는 배포본을 덮어쓰지 않도록 별도 폴더로 출력
    dist_path = DEBUG_DIR if console else DIST_DIR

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

    # 파일 속성(버전·제품명) — 실행 파일 속성 창에서 확인 가능
    version_file = _write_version_file(os.path.join(BUILD_DIR, "version_info.txt"))
    args += ["--version-file", version_file]

    for name in HIDDEN_IMPORTS:
        args += ["--hidden-import", name]

    for name in EXCLUDED_MODULES:
        args += ["--exclude-module", name]

    if onefile:
        args.append("--onefile")
    else:
        args.append("--onedir")

    # 에셋 추가 (assets/<name>)
    missing = []
    for name in ASSET_DIRS:
        src = os.path.join(PROJECT, "assets", name)
        if not os.path.isdir(src):
            print(f"skip missing asset dir: {src}")
            missing.append(name)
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
    start = time.time()
    result = subprocess.run(args, cwd=ROOT)
    elapsed = time.time() - start
    if result.returncode != 0:
        print(f"build failed: {result.returncode}")
        return result.returncode

    if onefile:
        exe = os.path.join(dist_path, f"{NAME}.exe")
        package_dir = dist_path
    else:
        exe = os.path.join(dist_path, NAME, f"{NAME}.exe")
        package_dir = os.path.join(dist_path, NAME)
    if not os.path.exists(exe):
        print("exe not found after build")
        return 1

    size = os.path.getsize(exe) / (1024 * 1024)
    print(f"OK -> {exe} ({size:.1f} MB, {elapsed:.0f}초)")

    info_path = os.path.join(os.path.dirname(exe), "BUILD_INFO.txt")
    _write_build_info(info_path, exe, elapsed, onefile)
    print(f"OK -> {info_path}")

    if make_zip:
        suffix = "_debug" if console else ""
        zip_path = os.path.join(DIST_DIR, f"{NAME}_v{VERSION}{suffix}.zip")
        _make_zip(package_dir, zip_path)

    if smoke and not _smoke_test(exe, console):
        return 1

    if missing:
        print(f"warning: missing asset dirs: {', '.join(missing)}")
    return 0


def _smoke_test(exe, console):
    """빌드된 실행 파일이 실제로 뜨는지 확인한다."""
    print("smoke test: launching...")
    kwargs = {}
    if console:
        kwargs = {
            "stdout": subprocess.PIPE,
            "stderr": subprocess.PIPE,
            "text": True,
            "errors": "replace",
        }
    try:
        proc = subprocess.Popen([exe], cwd=os.path.dirname(exe), **kwargs)
    except OSError as exc:
        print(f"smoke test failed to launch: {exc}")
        return False
    try:
        code = proc.wait(timeout=8)
    except subprocess.TimeoutExpired:
        # 8초 동안 살아 있으면 정상 구동 중
        proc.kill()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            pass
        print("smoke test OK (still running after 8s)")
        return True
    if console:
        out = (proc.stdout.read() if proc.stdout else "") + (
            proc.stderr.read() if proc.stderr else ""
        )
        if out.strip():
            print(out.strip()[:2000])
    if code == 0:
        print("smoke test OK (exited cleanly)")
        return True
    print(f"smoke test FAILED (exit code {code})")
    return False


def clean():
    for path in (BUILD_DIR, DIST_DIR):
        if os.path.isdir(path):
            shutil.rmtree(path)
            print(f"removed {path}")


def main(argv=None):
    # 콘솔 코드페이지(cp949 등)에서도 도움말·출력이 깨지지 않도록 UTF-8 + 대체 처리
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass

    parser = argparse.ArgumentParser(
        description="HARVEST TABLE EXE 빌드",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("--onefile", action="store_true", help="단일 파일 EXE")
    parser.add_argument("--console", action="store_true", help="콘솔 표시 (디버깅)")
    parser.add_argument("--zip", action="store_true", help="배포용 zip 생성")
    parser.add_argument("--clean", action="store_true", help="빌드 산출물 삭제")
    parser.add_argument("--smoke", action="store_true", help="빌드 후 실행 확인")
    args = parser.parse_args(argv)

    if args.clean:
        clean()
        return 0
    return build(
        onefile=args.onefile,
        console=args.console,
        make_zip=args.zip,
        smoke=args.smoke,
    )


if __name__ == "__main__":
    sys.exit(main())

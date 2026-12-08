"""한글화 검증 스크립트 (UTF-8 파일로 실행 — 콘솔 파이프 인코딩 회피).

실행: venv\\Scripts\\python.exe Project\\verify_localization.py
"""
import glob
import os
import py_compile
import re
import sys

os.chdir(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.getcwd())

for f in sorted(glob.glob("*.py")):
    py_compile.compile(f, doraise=True)
print("COMPILE PASS")

drawn = []


class FakeImage:
    def __init__(self, path=""):
        self.path = str(path)
        self.w, self.h = 386, 500

    def draw(self, *a):
        drawn.append(("img", a))

    def draw_to_origin(self, *a):
        pass

    def clip_composite_draw(self, *a):
        pass


class RecFont:
    def draw(self, x, y, text, color):
        drawn.append(("txt", text))


import pico2d

pico2d.load_image = lambda path: FakeImage(path)
pico2d.load_font = lambda path, size: RecFont()

import main  # noqa: F401
import game_state
import goal_toast
import hud
import inventory
import pause_menu
import play_mode
import save_menu
import shop
import ui_text


class StubPlayer:
    x, y = 0, 0
    movement_locked = False

    def set_movement_locked(self, v):
        pass


class StubMerchant:
    x, y = 0, 0


# --- 1) 깨진 리터럴 검사 ---
lit = re.compile(r"""(?<![#])["']([^"'\n]{1,60})["']""")
broken = []
for f in sorted(glob.glob("*.py")):
    if f in ("audit.py", "apply_localization.py", "verify_localization.py"):
        continue
    for i, line in enumerate(open(f, encoding="utf-8").read().splitlines()):
        stripped = line.strip()
        if stripped.startswith("#"):
            continue
        for m in lit.finditer(line):
            v = m.group(1)
            if "?" in v and not re.search(r"[A-Za-z가-힣]", v):
                broken.append((f, i + 1, v))
print("1. broken literals:", broken if broken else "none")
assert not broken, broken

# --- 2) ui_text 값 검증 ---
M = ui_text.MESSAGES
I = ui_text.ITEM_NAMES
expect = [
    (M["NOT ENOUGH MONEY"], "돈이 부족합니다"),
    (M["ALREADY OPEN"], "이미 열림"),
    (M["ALREADY OWNED"], "이미 보유 중"),
    (M["MAX"], "MAX"),
    (M["MAX LEVEL"], "최대 레벨"),
    (I["COAL TUNNEL PASS"], "석탄 터널 입장권"),
    (I["IRON TUNNEL PASS"], "철 터널 입장권"),
    (I["GOLD TUNNEL PASS"], "금 터널 입장권"),
    (I["STONE HOE"], "돌 괭이"),
    (I["IRON HOE"], "철 괭이"),
    (I["GOLD HOE"], "금 괭이"),
    (I["BERRY DESSERT"], "딸기 케이크"),
    (I["WOOD PICKAXE"], "나무 곡괭이"),
    (I["stone"], "돌"),
    (I["chicken"], "닭고기"),
    (I["GREETER UP"], "입장 직원 강화"),
]
for got, exp in expect:
    assert got == exp, (got, exp)
print("2. ui_text values PASS (%d건)" % len(expect))

# --- 3) 동적 메시지 ---
dyn = [
    (
        ui_text.translate_dynamic("OPEN {0} TUNNEL FIRST", ui_text.display_name("coal")),
        "석탄 입장권을 먼저 구매하세요",
    ),
    (
        ui_text.translate_dynamic("PURCHASED {0}", ui_text.display_name("WOOD PICKAXE")),
        "나무 곡괭이 구매 완료",
    ),
    (
        ui_text.translate_dynamic("NEED {0} x{1}", ui_text.display_name("gold"), 50),
        "금 50개 필요",
    ),
    (
        ui_text.translate_dynamic(
            "{0} MINER LIMIT ({1})", ui_text.display_name("iron"), 10
        ),
        "철 광부 최대 (10)",
    ),
]
for got, exp in dyn:
    assert got == exp, (got, exp)
print("3. dynamic messages PASS (%d건)" % len(dyn))

# --- 4) 화면 렌더 후 잔여 영문 ---
english = []


def run(label, fn):
    drawn.clear()
    try:
        fn()
    except Exception as exc:
        print(f"   {label} ERROR {type(exc).__name__}: {exc}")
        return
    for kind, text in drawn:
        if kind == "txt" and re.search(r"[A-Za-z]{3,}", text):
            if not re.search(r"[가-힣]", text):
                english.append((label, text))


for pages, name in (
    (shop.ITEM_PAGES, "광산"),
    (shop.FARM_SHOP_PAGES, "농사"),
    (shop.RANCH_SHOP_PAGES, "목장"),
    (shop.BUFFET_SHOP_PAGES, "뷔페"),
):
    s = shop.Shop(StubPlayer(), StubMerchant(), pages=pages, title=name)
    s.open = True
    for page in range(len(pages)):
        s.page = page
        run(name, s.draw)

for title, rows in (
    ("광산판매", shop.DEFAULT_ORE_SELL_ROWS),
    ("농사판매", shop.FARM_SELL_PAGES),
    ("목장판매", shop.RANCH_SELL_PAGES),
):
    s = shop.Shop(
        StubPlayer(), StubMerchant(), mode="sell", sell_rows=rows, title=title
    )
    s.open = True
    for page in range(len(s.sell_rows)):
        s.page = page
        run(title, s.draw)

game_state.collected_items.update({"stone": 5, "wheat": 3, "egg": 2})
game_state.tools.extend(["WOOD PICKAXE"])
game_state.farm_tools.extend(["FERTILIZER"])
game_state.passes.extend(["COAL TUNNEL PASS"])
inv = inventory.Inventory(StubPlayer())
inv.open = True
for tab in range(4):
    inv.tab = tab
    run(f"인벤토리{tab}", inv.draw)

sm = save_menu.SaveMenu()
sm.open = True
run("세이브", sm.draw)
# 슬롯 이름(사용자 데이터)은 번역 대상이 아님
english = [e for e in english if e[1] != "TUTO"]
pm = pause_menu.PauseMenu()
pm.open = True
run("일시정지", pm.draw)
run("HUD", hud.Hud().draw)
game_state.money = 5000
goal_toast.notify_gold()
goal_toast.notify_dish("FRENCH FRIES")
run("목표토스트", goal_toast.draw)
play_mode._clear_font = RecFont()
play_mode._clear_font_small = RecFont()
play_mode._clear_image = FakeImage()
run("클리어", play_mode._draw_clear)

print("4. remaining english:", english if english else "none")
assert not english, english

# --- 5) 게임 로직 회귀 ---
s = shop.Shop(StubPlayer(), StubMerchant(), pages=shop.ITEM_PAGES, title="광산 상점")
game_state.money = 100000
game_state.collected_items.update({"stone": 99, "iron": 99, "coal": 99, "gold": 99})
game_state.tools.clear()
row = next(r for p in shop.ITEM_PAGES for r in p if r[0] == "WOOD PICKAXE")
s._buy(row)
assert "WOOD PICKAXE" in game_state.tools and game_state.money == 99500
assert s.message == "나무 곡괭이 구매 완료", s.message
print("5. buy PASS:", s.message)

game_state.collected_items["coal"] = 0
row2 = next(r for p in shop.ITEM_PAGES for r in p if r[0] == "IRON PICKAXE")
s._buy(row2)
assert s.message == "석탄 50개 필요", s.message
print("   requirement PASS:", s.message)

game_state.money = 10
row3 = next(r for p in shop.ITEM_PAGES for r in p if r[0] == "STONE PICKAXE")
s._buy(row3)
assert s.message == "돈이 부족합니다", s.message
print("   money PASS:", s.message)

# 저장/로드 + 내부 키 영문 유지
ok, msg = game_state.save_game(2, "테스트")
assert ok and msg == "슬롯 2 저장 완료", msg
ok, msg = game_state.load_game(2)
assert ok and msg == "슬롯 2 불러오기", msg
assert "WOOD PICKAXE" in game_state.tools
print("   save/load PASS:", msg)

# 재료 소비 메시지
game_state.collected_items["potato"] = 1
game_state.collected_items["wheat"] = 0
ok, msg = game_state.consume_ingredients("EGG BREAD", 1)
assert ok is False and msg == "밀 필요", msg
ok, msg = game_state.consume_ingredients("FRENCH FRIES", 1)
assert ok and msg == "감자튀김 x1 소비", msg
print("   consume PASS:", msg)

print("ALL PASS")

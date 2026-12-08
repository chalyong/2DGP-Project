from pico2d import get_time, load_font, load_image
from sdl2 import (
    SDL_KEYDOWN,
    SDL_KEYUP,
    SDL_MOUSEBUTTONDOWN,
    SDL_MOUSEWHEEL,
    SDLK_LSHIFT,
    SDLK_RSHIFT,
    SDLK_SPACE,
)

import os

import camera
import game_state
import goal_toast
import auto_npc
import auto_npc
import sfx
import tutorial
from props import DiningFurniture
from ui_text import load_ui_font
import ui_text


MAX_MINERS_PER_ZONE = 10
MAX_ANIMALS_PER_ZONE = game_state.ANIMAL_LIMIT_PER_ZONE  # 목장 구역 동물 상한 (목장_PRD 3.7)

# ore selling (sell merchant): unit price, click sells 1, shift+click sells all
# 광질은 1분 30세트 기준 — 티어별 분당 이득(500/1,000/2,000/4,000원)에 맞춘 개당가
ORE_SELL_PRICES = {
    "stone": 16,  # 1티어 (500원/분)
    "coal": 33,  # 2티어 (1,000원/분)
    "iron": 66,  # 3티어 (2,000원/분)
    "gold": 133,  # 4티어 (4,000원/분)
}
SELL_PAGES = (
    ("stone", "coal", "iron"),
    ("gold",),
)

# 광산 판매 기본 행: (키, 판매가, 종류)
DEFAULT_ORE_SELL_ROWS = tuple(
    tuple((name, ORE_SELL_PRICES[name], "resource") for name in page)
    for page in SELL_PAGES
)

# 농사지 판매 (작물 — 가격 기본값, 농장_PRD 7장 결정사항)
# 농사는 1세트 25개(5x5) 3분 주기 — 티어별 분당 이득(500/1,000/2,000원)×3÷25
FARM_SELL_PAGES = (
    (
        ("wheat", 60, "resource"),  # 1티어 (500원/분)
        ("potato", 120, "resource"),  # 2티어 (1,000원/분)
        ("strawberry", 240, "resource"),  # 3티어 (2,000원/분)
    ),
)

# ?띿궗吏 ?곸젏 ?곹뭹 (F4?먯꽌 ??ぉ???쒖감 異붽?)
RANCH_SHOP_PAGES = [
    (
        ("CHICKEN", 3000, "chicken +1 (max 10)", None, "ranch_animal", "chicken"),
        ("COW", 6000, "cow +1 (max 10)", None, "ranch_animal", "cow"),
        ("PIG", 12000, "pig +1 (max 10)", None, "ranch_animal", "pig"),
    ),
    (
        ("HUNTING KNIFE", 300, "hunt: meat x min(knife, animal)", None, "knife", None),
        (
            "ANIMAL FEED",
            1500,
            "ranch cooldown -15s (max 5)",
            None,
            "animal_feed",
            None,
        ),
        ("CHICKEN MANAGER", 7000, "auto collect (max 1)", None, "manager", "chicken"),
    ),
    (
        ("COW MANAGER", 15000, "auto collect (max 1)", None, "manager", "cow"),
        ("PIG MANAGER", 30000, "auto collect (max 1)", None, "manager", "pig"),
        # 교배 전문가 = 해당 동물 가격 × 5 (닭 3,000 → 15,000 · 소 6,000 → 30,000 · 돼지 12,000 → 60,000)
        ("CHICKEN BREEDER", 15000, "breed +1 / 60s (max 1)", None, "breeder", "chicken"),
    ),
    (
        ("COW BREEDER", 30000, "breed +1 / 60s (max 1)", None, "breeder", "cow"),
        ("PIG BREEDER", 60000, "breed +1 / 60s (max 1)", None, "breeder", "pig"),
    ),
]

# 목장 판매 페이지: (키, 판매가, 종류) — 클릭 1개, shift+클릭 전체 판매
# 자원가 = 기본값(목장_PRD 7장), 동물가 = 구매가의 절반(3.7 확정)
RANCH_SELL_PAGES = (
    (
        ("egg", 100, "resource"),  # 1티어 (500원/분)
        ("milk", 200, "resource"),  # 2티어 (1,000원/분)
        ("mushroom", 400, "resource"),  # 3티어 (2,000원/분)
    ),
    (
        ("chicken", 100, "resource"),  # 고기 닭 1티어
        ("beef", 200, "resource"),  # 고기 소 2티어
        ("pork", 400, "resource"),  # 고기 돼지 3티어
    ),
    (
        ("chicken", 1500, "animal"),  # 동물 판매 = 구매가 절반 (닭 1티어)
        ("cow", 3000, "animal"),  # 소 2티어
        ("pig", 6000, "animal"),  # 돼지 3티어
    ),
)

FARM_SHOP_PAGES = [
    (
        ("STONE HOE", 1500, "wheat+2", ("stone", 50), "farm_tool", None),
        ("IRON HOE", 3000, "wheat+3, potato+2", ("iron", 50), "farm_tool", None),
        (
            "GOLD HOE",
            6000,
            "wheat+5, potato+3, strawberry+2",
            ("gold", 50),
            "farm_tool",
            None,
        ),
    ),
    (
        ("FERTILIZER", 2000, "growth time -5s (max 5)", None, "farm_tool", None),
        ("POTATO UNLOCK", 15000, "potato zone open", None, "farm_unlock", "potato"),
        (
            "STRAWBERRY UNLOCK",
            30000,
            "strawberry zone open",
            None,
            "farm_unlock",
            "strawberry",
        ),
    ),
    (
        ("WHEAT FARMER", 7000, "wheat auto harvest", None, "farmer", "wheat"),
        ("POTATO FARMER", 15000, "potato auto harvest", None, "farmer", "potato"),
        (
            "STRAWBERRY FARMER",
            30000,
            "strawberry auto harvest",
            None,
            "farmer",
            "strawberry",
        ),
    ),
]

# 뷔페 시설 상점 (뷔페_PRD 3.2) — 비용은 b3 기본값(조정 가능)
# name, price, description, required ore (name, count) or None, kind, kind target
BUFFET_SHOP_PAGES = [
    (
        (
            "CHAIR",
            1000,
            "seat +1 (max 10)",
            ("stone", 50),
            "buffet_facility",
            "chair",
        ),
        (
            "TABLE",
            3000,
            "table +1 (seats x2 per table)",
            ("iron", 50),
            "buffet_facility",
            "table",
        ),
        (
            "DECOR",
            2000,
            "decor +1 (entry & guests up)",
            ("gold", 3),
            "buffet_facility",
            "decor",
        ),
    ),
    (
        (
            "DRINK DISPENSER",
            2000,
            "+10% extra meal chance (max 4)",
            ("coal", 50),
            "buffet_facility",
            "dispenser",
        ),
        (
            "SMALL FLOWER",
            1500,
            "eat time -10% (max = tables)",
            ("gold", 50),
            "buffet_facility",
            "flower_small",
        ),
        (
            "LARGE FLOWER",
            4000,
            "payment +20% (max 10)",
            ("gold", 50),
            "buffet_facility",
            "flower_large",
        ),
    ),
    (
        (
            "GREETER",
            5000,
            "auto admit every 60s",
            ("stone", 50),
            "buffet_staff",
            "greeter",
        ),
        (
            "GREETER UP",
            2000,
            "admit interval -10s",
            None,
            "buffet_staff_upgrade",
            "greeter",
        ),
    ),
    (
        (
            "CASHIER",
            5000,
            "auto pay every 60s",
            ("iron", 5),
            "buffet_staff",
            "cashier",
        ),
        (
            "CASHIER UP",
            2000,
            "pay interval -10s",
            None,
            "buffet_staff_upgrade",
            "cashier",
        ),
    ),
]
# name, price, description, required ore (name, count) or None, kind, kind target
# 상점 가격 기준 (2026-12-01 경제 재편)
#   등급별 분당 수입: T1 500원 · T2 1,000원 · T3 2,000원 · T4 4,000원
#   광질 실수입: 돌 480 · 석탄 990 · 철 1,980 · 금 3,990 원/분
#   회수 시간 기준: 도구 3분 · 자동화 NPC 10분 · 교배자 4분 · 동물 60분
#                   입장권 0.5~0.8분 · 뷔페 시설/직원은 손님 수입 기준
ITEM_PAGES = (
    (
        ("WOOD PICKAXE", 500, "stone+2", None, "tool", None),
        ("STONE PICKAXE", 3000, "stone+3, coal+2", ("stone", 50), "tool", None),
        ("IRON PICKAXE", 6000, "stone+5, coal+3, iron+2", ("coal", 50), "tool", None),
    ),
    (
        ("GOLD PICKAXE", 12000, "stone+10, coal+5, iron+3, gold+2", ("iron", 50), "tool", None),
        ("STONE MINER", 5000, "stone miner+1", None, "miner", "stone"),
        ("COAL MINER", 10000, "coal miner+1", None, "miner", "coal"),
    ),
    (
        ("IRON MINER", 20000, "iron miner+1", None, "miner", "iron"),
        ("GOLD MINER", 40000, "gold miner+1", None, "miner", "gold"),
        # 입장권 = 이전 티어 광부 가격 × 5 (돌 5,000 → 석탄 25,000 → 철 50,000 → 금 100,000)
        ("COAL TUNNEL PASS", 25000, "coal mine open", None, "pass", "coal"),
    ),
    (
        ("IRON TUNNEL PASS", 50000, "iron mine open", None, "pass", "iron"),
        ("GOLD TUNNEL PASS", 100000, "gold mine open", None, "pass", "gold"),
    ),
)

# ?곹뭹紐?-> ?ㅻ챸 (?몃깽?좊━ ???ㅻⅨ ?붾㈃?먯꽌 ?ъ궗??
ITEM_DESCRIPTIONS = {
    item[0]: item[2]
    for pages in (ITEM_PAGES, FARM_SHOP_PAGES, RANCH_SHOP_PAGES)
    for page in pages
    for item in page
}

# ?щ∼ ?쒗듃??ready ?꾨젅??/ ?띾? idle 泥??꾨젅??
CROP_READY_CLIP = (3 * 48, 0, 48, 48)
FARMER_IDLE_CLIP = (0, 0, 64, 64)
# ?몃깽?좊━ ?묐Ъ??item ?먯뀑 (?앹꽦?섏? ?딆? ?묐Ъ? farm_tile ?щ∼ ?쒗듃濡??泥?
CROP_ITEM_ASSETS = {
    name: f"assets/item/{name}.png"
    for name in ("wheat", "potato", "strawberry")
    if os.path.exists(f"assets/item/{name}.png")
}
_icon_cache = {}
ICON_WIDTH = 42
ICON_MAX_HEIGHT = 70  # 세로 아이콘의 최대 높이 (그보다 크면 축소)
# 원본 해상도 단일행 4프레임 시트 마커 — 로드 후 이미지 폭으로 첫 프레임 계산
FIRST_FRAME_CLIP = "__first_frame__"


def item_image(name, prefer_item=False):
    # prefer_item: ???? ?? ?? ? assets/item/{??}.png ??
    # (chicken? ??=?? ??, ????=??? ??? ???)
    if prefer_item:
        item_path = f"assets/item/{name.lower().replace(' ', '_')}.png"
        if os.path.exists(item_path):
            return item_path, None
    """?곹뭹/?꾩씠?쒕챸???대떦?섎뒗 (?대?吏 寃쎈줈, ?щ∼ 醫뚰몴 or None)."""
    upper = name.upper()
    if upper.endswith("PICKAXE"):
        return "assets/item/pickaxe.png", None
    if upper.endswith("HOE"):
        return "assets/item/hoe.png", None
    if upper == "FERTILIZER":
        return "assets/item/fertilizer.png", None
    if upper == "ANIMAL FEED":
        return "assets/item/wheat.png", None
    if upper == "HUNTING KNIFE":
        return "assets/item/hunting_knife.png", None
    if upper.endswith("MANAGER"):
        return "assets/npc/ranch_manager_idle.png", (0, 0, 64, 64)
    if upper == "CHAIR":
        return "assets/buildings/buffet_chair.png", None
    if upper == "TABLE":
        return "assets/buildings/buffet_table.png", None
    if upper == "DRINK DISPENSER":
        return "assets/buildings/buffet_dispenser.png", None
    if upper == "SMALL FLOWER":
        return "assets/item/flower_pot_small.png", None
    if upper == "LARGE FLOWER":
        return "assets/item/flower_pot_large.png", None
    if upper in ("DECOR", "DECOR UP"):
        # 장식은 전용 아이콘이 없어 화분으로 표시
        return "assets/item/decor_plant.png", None
    if "GREETER" in upper:
        # 입장 직원: 계산대 위쪽(입장) 담당 — 뷔페 상인 시트로 구분 (손님_PRD 3.10)
        return "assets/npc/buffet_shopkeeper.png", FIRST_FRAME_CLIP
    if "CASHIER" in upper:
        # 결제 직원: 계산대 아래쪽(결제) 담당 — 광산 상인 시트로 구분
        return "assets/npc/mine_merchant_idle.png", FIRST_FRAME_CLIP
    if upper.endswith("BREEDER"):
        return "assets/npc/breeder_idle.png", (0, 0, 64, 64)
    if upper in ("CHICKEN", "COW", "PIG"):
        # 목장 동물 구매/판매 아이콘: 동물 시트 첫 프레임
        return f"assets/npc/animal_{upper.lower()}.png", (0, 0, 64, 64)
    if upper in ("EGG", "MILK", "MUSHROOM", "BEEF", "PORK"):
        return f"assets/item/{upper.lower()}.png", None
    if "TUNNEL PASS" in upper:
        ore = upper.split()[0].lower()
        return f"assets/item/ore_{ore}.png", None
    if "UNLOCK" in upper:
        crop = upper.split()[0].lower()
        if crop in CROP_ITEM_ASSETS:
            return CROP_ITEM_ASSETS[crop], None
        return f"assets/farm_tile/crop_{crop}.png", CROP_READY_CLIP
    if "MINER" in upper:
        return "assets/npc/mine_miner_mining.png", auto_npc.FRAMES[0]
    if "FARMER" in upper:
        return "assets/npc/farmer_idle.png", FARMER_IDLE_CLIP
    if upper.lower() in CROP_ITEM_ASSETS:
        return CROP_ITEM_ASSETS[upper.lower()], None
    if upper in ("WHEAT", "POTATO", "STRAWBERRY"):
        return f"assets/farm_tile/crop_{upper.lower()}.png", CROP_READY_CLIP
    if upper in ("STONE", "COAL", "IRON", "GOLD"):
        return f"assets/item/ore_{upper.lower()}.png", None
    return None, None


def draw_item_icon(name, x, y, size=ICON_WIDTH, prefer_item=False):
    """?곹뭹/?꾩씠???꾩씠肄섏쓣 (x, y) 以묒븰???먮낯 鍮꾩쑉 ?좎?濡?洹몃┛??

    媛濡쒕뒗 size, ?몃줈??ICON_MAX_HEIGHT ?덉뿉???먮낯 醫낇슒鍮꾨? 留욎텣??
    (?뺤궗媛??꾩씠肄섏? 洹몃?濡?sizexsize, ?몃줈濡?湲?愿묐????몃줈瑜?湲멸쾶)
    """
    path, clip = item_image(name, prefer_item)
    if path is None:
        return False
    image = _icon_cache.get(path)
    if image is None:
        image = load_image(path)
        _icon_cache[path] = image
    if clip == FIRST_FRAME_CLIP:
        # 가로 4프레임 시트에서 첫 프레임 전체를 아이콘 영역으로 사용
        cell_width = image.w // 4
        clip = (0, 0, cell_width, image.h)
    if clip is None:
        source_width, source_height = image.w, image.h
    else:
        source_width, source_height = clip[2], clip[3]
    scale = min(size / source_width, ICON_MAX_HEIGHT / source_height)
    draw_width = source_width * scale
    draw_height = source_height * scale
    if clip is None:
        image.draw(x, y, draw_width, draw_height)
    else:
        image.clip_composite_draw(*clip, 0, "", x, y, draw_width, draw_height)
    return True


# 가격 에스컬레이션 — 보유 1개마다 +20% (100 → 120 → 144 ...)
ESCALATION_RATE = 0.20


def _escalation_owned(name, kind, target):
    """가격 에스컬레이션 기준 소유 수 — 농부·광부 등은 종류별로 따로 센다."""
    if name == "FERTILIZER":
        return game_state.farm_tools.count("FERTILIZER")
    if name == "ANIMAL FEED":
        return game_state.animal_feeds
    if name == "DECOR":
        return game_state.buffet_facilities.get("decor", 0)
    if kind == "farmer":
        return game_state.npc_farmer_counts.get(target, 0)
    if kind == "miner":
        return game_state.miners.get(target, 0)
    if kind == "manager":
        return game_state.npc_manager_counts.get(target, 0)
    if kind == "breeder":
        return 1 if game_state.breeders.get(target) else 0
    return 0


def effective_price(price, name, kind, target):
    """에스컬레이션 적용 가격 — 소유 1개마다 +20% (100 → 120 → 144 ...)."""
    owned = _escalation_owned(name, kind, target)
    if owned <= 0:
        return price
    return int(price * ((1 + ESCALATION_RATE) ** owned))


def _row_limit(name, kind, target):
    """상점 행의 (소유/한도) — 갯수 제한이 있는 품목만, 없으면 None."""
    facilities = game_state.buffet_facilities
    if name == "FERTILIZER":
        return (
            game_state.farm_tools.count("FERTILIZER"),
            game_state.FERTILIZER_MAX,
        )
    if name == "ANIMAL FEED":
        return game_state.animal_feeds, game_state.ANIMAL_FEED_MAX
    if kind == "buffet_facility":
        if target == "chair":
            return facilities.get("chair", 0), DiningFurniture.MAX_CHAIRS
        if target == "table":
            return facilities.get("table", 0), DiningFurniture.MAX_TABLES
        if target == "decor":
            return facilities.get("decor", 0), game_state.DECOR_MAX
        if target == "dispenser":
            return facilities.get("dispenser", 0), 4
        if target == "flower_large":
            return facilities.get("flower_large", 0), 10
        if target == "flower_small":
            # 식탁 수만큼만 구매 가능 — 한도가 식탁 수와 함께 움직임
            tables = min(
                facilities.get("table", 0), DiningFurniture.MAX_TABLES
            )
            return facilities.get("flower_small", 0), tables
    return None


def _npc_owned(kind, target):
    """NPC 소유 수 — 종류별(농부=작물, 광부=광물, 관리인/교배자=동물)."""
    if kind == "farmer":
        return game_state.npc_farmer_counts.get(target, 0)
    if kind == "miner":
        return game_state.miners.get(target, 0)
    if kind == "manager":
        return game_state.npc_manager_counts.get(target, 0)
    if kind == "breeder":
        return 1 if game_state.breeders.get(target) else 0
    return 0


# 뷔페 시설물별 요구 광물 — 소유 1개마다 +20 (기본 20)
FACILITY_ORES = {
    "chair": "stone",
    "table": "iron",
    "dispenser": "coal",
    "flower_small": "gold",
    "flower_large": "gold",
}


# 뷔페 직원 강화비 광물 — 3강 돌 / 4강 석탄 / 5강 철 / 6강 금 (각 50개)
STAFF_UPGRADE_ORES = ("stone", "coal", "iron", "gold")


def effective_requirement(requirement, name, kind, target):
    """동적 자원 요구량 — 시설물은 소유수마다 +20, NPC는 3번째 구매부터 티어 광물.

    NPC 티어: 1~2는 돈만, 3~4는 돌 50/150, 5~6은 석탄 50/150,
    7~8은 철 50/150, 9~10은 금 50/150 (다음 티어 광물을 서서히 요구).
    뷔페 직원 강화: 1~2강 돈만, 3강 돌 50, 4강 석탄 50, 5강 철 50, 6강 금 50.
    """
    if kind == "buffet_staff_upgrade":
        level = game_state.buffet_staff.get(f"{target}_level", 0) + 1
        if level <= 2:
            return None
        ore = STAFF_UPGRADE_ORES[min(level - 3, len(STAFF_UPGRADE_ORES) - 1)]
        return (ore, 50)
    if kind == "buffet_facility" and target in FACILITY_ORES:
        owned = game_state.buffet_facilities.get(target, 0)
        return (FACILITY_ORES[target], 20 * (owned + 1))
    if kind in ("farmer", "miner", "manager", "breeder"):
        number = _npc_owned(kind, target) + 1
        if number <= 2:
            return None
        index = number - 3
        ore = ("stone", "coal", "iron", "gold")[min(index // 2, 3)]
        return (ore, 50 if index % 2 == 0 else 150)
    return requirement


class Shop:
    panel = None
    title_font = None
    item_font = None
    description_font = None
    ore_images = {}

    def __init__(self, player, merchant, mode="buy", pages=None, title=None, sell_rows=None):
        self.player = player
        self.merchant = merchant
        self.mode = mode
        self.pages = ITEM_PAGES if pages is None else pages
        # 판매 모드 행: (키, 판매가, 종류) — 기본은 광산 광물
        self.sell_rows = (
            list(sell_rows) if sell_rows is not None else list(DEFAULT_ORE_SELL_ROWS)
        )
        self.title = title or ("광산 시장" if mode == "sell" else "광산 상점")
        self.open = False
        self.page = 0
        self.page_change_time = -0.2
        self.message = None
        self.message_time = 0
        self.shift_held = False
        if Shop.panel is None:
            Shop.panel = load_image("assets/ui/shop_panel.png")
        if Shop.title_font is None:
            Shop.title_font = load_ui_font(28)
        if Shop.item_font is None:
            Shop.item_font = load_ui_font(18)
        if Shop.description_font is None:
            Shop.description_font = load_ui_font(14)
        if not Shop.ore_images:
            for name in ("stone", "coal", "iron", "gold"):
                Shop.ore_images[name] = load_image(
                    f"assets/item/ore_{name}.png"
                )

    def handle_event(self, event):
        if (
            event.type == SDL_KEYDOWN
            and event.key in (SDLK_LSHIFT, SDLK_RSHIFT)
        ):
            self.shift_held = True
            return
        if (
            event.type == SDL_KEYUP
            and event.key in (SDLK_LSHIFT, SDLK_RSHIFT)
        ):
            self.shift_held = False
            return
        if (
            event.type == SDL_KEYDOWN
            and event.key == SDLK_SPACE
            and abs(self.player.x - self.merchant.x) <= 40
            and abs(self.player.y - self.merchant.y) <= 40
        ):
            self.open = not self.open
            sfx.play("cloth")  # 패널 열기/닫기
            self.player.set_movement_locked(self.open)
            if not self.open:
                self.page = 0
        elif (
            event.type == SDL_MOUSEWHEEL
            and self.open
            and get_time() - self.page_change_time >= 0.2
        ):
            if self._page_count() == 0:
                return
            if event.y < 0:
                self.page = min(self.page + 1, self._page_count() - 1)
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
            y = camera.SCREEN_HEIGHT - event.y
            if self.mode == "sell":
                for index, (key, price, kind) in enumerate(self.sell_rows[self.page]):
                    row_y = 360 - index * 80
                    if 100 <= event.x < 700 and row_y - 40 <= y <= row_y + 20:
                        self._sell_row(key, price, kind, sell_all=self.shift_held)
                        break
            else:
                items = (
                    self.pages[self.page]
                    if self.page < len(self.pages)
                    else ()
                )
                for index, item in enumerate(items):
                    item_y = 360 - index * 80
                    if 100 <= event.x < 700 and item_y - 40 <= y <= item_y + 20:
                        self._buy(item)
                        if self.message and self.message.startswith(
                            "PURCHASED"
                        ):
                            sfx.play("click")
                        elif self.message:
                            sfx.play("latch")
                        break

    def _page_count(self):
        if self.mode == "sell":
            return len(self.sell_rows)
        return len(self.pages)

    def _buy(self, item):
        name, price, description, requirement, kind, target = item
        price = effective_price(price, name, kind, target)  # 소유수마다 +20%
        requirement = effective_requirement(
            requirement, name, kind, target
        )  # 시설 +10/개, NPC 티어 광물
        if kind == "tool" and name in game_state.tools:
            self.message = "이미 보유 중"
            self.message_time = get_time()
            return
        if kind == "miner" and not game_state.open_tunnels[target]:
            self.message = ui_text.translate_dynamic(
                "OPEN {0} TUNNEL FIRST", ui_text.display_name(target)
            )
            self.message_time = get_time()
            return
        if (
            kind == "miner"
            and game_state.miners[target] >= MAX_MINERS_PER_ZONE
        ):
            self.message = ui_text.translate_dynamic(
                "{0} MINER LIMIT ({1})",
                ui_text.display_name(target),
                MAX_MINERS_PER_ZONE,
            )
            self.message_time = get_time()
            return
        if kind == "pass" and game_state.open_tunnels[target]:
            self.message = "이미 열림"
            self.message_time = get_time()
            return
        if kind == "farm_tool":
            if name == "FERTILIZER":
                # 비료는 개별 효과 — 최대5개까지 중복 구매
                if (
                    game_state.farm_tools.count("FERTILIZER")
                    >= game_state.FERTILIZER_MAX
                ):
                    self.message = "비료 최대 (5)"
                    self.message_time = get_time()
                    return
            elif name in game_state.farm_tools:
                self.message = "이미 보유 중"
                self.message_time = get_time()
                return
            if name in game_state.HOE_LEVELS:
                position = game_state.HOE_LEVELS.index(name)
                if position > 0:
                    required = game_state.HOE_LEVELS[position - 1]
                    if required not in game_state.farm_tools:
                        self.message = ui_text.translate_dynamic(
                "BUY {0} FIRST", ui_text.display_name(required)
            )
                        self.message_time = get_time()
                        return
        if kind == "farm_unlock":
            if game_state.farm_unlocked[target]:
                self.message = "이미 열림"
                self.message_time = get_time()
                return
            if target == "strawberry" and not game_state.farm_unlocked["potato"]:
                self.message = "감자를 먼저 해금하세요"
                self.message_time = get_time()
                return
        if kind == "farmer":
            if not game_state.farm_unlocked[target]:
                self.message = ui_text.translate_dynamic(
                "UNLOCK {0} ZONE FIRST", ui_text.display_name(target)
            )
                self.message_time = get_time()
                return
            if auto_npc.at_limit(target):
                self.message = ui_text.translate_dynamic(
                    "{0} FARMER LIMIT ({1})",
                    ui_text.display_name(target),
                    auto_npc.MAX_PER_ZONE,
                )
                self.message_time = get_time()
                return
        if kind == "ranch_animal":
            if game_state.animal_counts[target] >= MAX_ANIMALS_PER_ZONE:
                self.message = ui_text.translate_dynamic(
                    "{0} LIMIT ({1})",
                    ui_text.display_name(target),
                    MAX_ANIMALS_PER_ZONE,
                )
                self.message_time = get_time()
                return
        if kind == "manager":
            if auto_npc.at_manager_limit(target):
                self.message = ui_text.translate_dynamic(
                    "{0} MANAGER LIMIT ({1})",
                    ui_text.display_name(target),
                    auto_npc.MAX_MANAGERS,
                )
                self.message_time = get_time()
                return
        if kind == "breeder":
            if game_state.breeders.get(target):
                self.message = ui_text.translate_dynamic(
                    "{0} BREEDER LIMIT ({1})",
                    ui_text.display_name(target),
                    1,
                )
                self.message_time = get_time()
                return
        if kind == "buffet_staff":
            if game_state.buffet_staff.get(target):
                self.message = ui_text.translate_dynamic(
                    "{0} LIMIT ({1})", ui_text.display_name(target), 1
                )
                self.message_time = get_time()
                return
        if kind == "buffet_staff_upgrade":
            if not game_state.buffet_staff.get(target):
                self.message = "먼저 직원을 고용하세요"
                self.message_time = get_time()
                return
            if (
                game_state.buffet_staff.get(f"{target}_level", 0)
                >= game_state.STAFF_MAX_LEVEL
            ):
                self.message = "최대 레벨"
                self.message_time = get_time()
                return
        if kind == "animal_feed":
            if game_state.animal_feeds >= game_state.ANIMAL_FEED_MAX:
                self.message = "먹이 최대 (5)"
                self.message_time = get_time()
                return
        if kind == "buffet_facility":
            # 식탁 우선 교대 구매 (뷔페_PRD 3.2): 식탁=의자 2배 확보, 의자=빈자리 존재
            chairs = game_state.buffet_facilities["chair"]
            tables = game_state.buffet_facilities["table"]
            if target == "table" and tables >= DiningFurniture.MAX_TABLES:
                self.message = ui_text.translate_dynamic(
                    "MAX TABLES ({0})", DiningFurniture.MAX_TABLES
                )
                self.message_time = get_time()
                return
            if target == "chair" and chairs >= DiningFurniture.MAX_CHAIRS:
                self.message = ui_text.translate_dynamic(
                    "MAX CHAIRS ({0})", DiningFurniture.MAX_CHAIRS
                )
                self.message_time = get_time()
                return
            if target == "table" and chairs < tables * 2:
                self.message = "의자를 2개 더 먼저 구매하세요"
                self.message_time = get_time()
                return
            if target == "chair" and chairs >= tables * 2:
                self.message = "식탁을 먼저 구매하세요"
                self.message_time = get_time()
                return
            facilities = game_state.buffet_facilities
            if target == "dispenser" and facilities.get("dispenser", 0) >= 4:
                self.message = "음료 디스펜서 최대 (4)"
                self.message_time = get_time()
                return
            if (
                target == "flower_small"
                and facilities.get("flower_small", 0) >= tables
            ):
                self.message = "작은 꽃화분 최대 (식탁 수)"
                self.message_time = get_time()
                return
            if target == "flower_large" and facilities.get("flower_large", 0) >= 10:
                self.message = "큰 꽃화분 최대 (10)"
                self.message_time = get_time()
                return
            if target == "decor" and facilities.get("decor", 0) >= game_state.DECOR_MAX:
                self.message = ui_text.translate_dynamic(
                    "MAX DECOR ({0})", game_state.DECOR_MAX
                )
                self.message_time = get_time()
                return
        if game_state.money < price:
            self.message = "돈이 부족합니다"
            self.message_time = get_time()
            return
        if requirement:
            ore, count = requirement
            if game_state.collected_items[ore] < count:
                self.message = ui_text.translate_dynamic(
                    "NEED {0} x{1}", ui_text.display_name(ore), count
                )
                self.message_time = get_time()
                return
            game_state.collected_items[ore] -= count
        game_state.money -= price
        if kind == "tool":
            game_state.tools.append(name)
            if name == "WOOD PICKAXE":
                tutorial.check_goal("pickaxe")  # 튜토리얼 T4-2 (나무 곡괭이)
        elif kind == "miner":
            game_state.miners[target] += 1
        elif kind == "pass":
            game_state.open_tunnels[target] = True
            game_state.passes.append(f"{target.upper()} TUNNEL PASS")
        elif kind == "farm_tool":
            game_state.farm_tools.append(name)
        elif kind == "farm_unlock":
            game_state.farm_unlocked[target] = True
            game_state.passes.append(f"{target.upper()} UNLOCK")
        elif kind == "farmer":
            auto_npc.hire(target)
        elif kind == "ranch_animal":
            # 동물 상태는 auto_npc의 ensure_animal_population이 다음 틱에 배치한다
            game_state.animal_counts[target] += 1
            sfx.play(target)  # 구매 동물 소리 (chicken/cow/pig)
        elif kind == "knife":
            game_state.hunting_knives += 1
            if tutorial.check_goal("knife"):  # 튜토리얼 T3-2 (칼 구매)
                tutorial.grow_tutorial_chicken()  # 닭 2마리로 잠시 늘림
        elif kind == "manager":
            auto_npc.hire_manager(target)
        elif kind == "breeder":
            game_state.breeders[target] = True
        elif kind == "buffet_facility":
            game_state.buffet_facilities[target] += 1
        elif kind == "animal_feed":
            game_state.animal_feeds += 1
        elif kind == "buffet_staff":
            game_state.buffet_staff[target] = 1
        elif kind == "buffet_staff_upgrade":
            game_state.buffet_staff[f"{target}_level"] += 1
        self.message = ui_text.translate_dynamic(
            "PURCHASED {0}", ui_text.display_name(name)
        )
        self.message_time = get_time()

    def update(self):
        if self.message and get_time() - self.message_time >= 1.5:
            self.message = None

    def draw(self):
        if not self.open:
            return
        self.panel.draw_to_origin(40, 100)
        if self.mode == "sell":
            self._draw_sell_rows(self.sell_rows[self.page])
        else:
            self._draw_buy_page()
        if self.message and get_time() - self.message_time < 1.5:
            self.item_font.draw(300, 170, self.message, (255, 150, 120))
        self.item_font.draw(150, 130, "마우스 휠: 페이지 변경", (180, 190, 205))
        self.item_font.draw(480, 130, "SPACE: 닫기", (180, 190, 205))

    def _draw_sell_rows(self, rows):
        """판매 페이지 공통 렌더: 아이콘·보유 수량·판매가 (광산/농장/목장 동일)."""
        page_count = self._page_count()
        self.title_font.draw(
            300,
            440,
            f"{self.title}  {self.page + 1}/{page_count}",
            (255, 239, 177),
        )
        for index, (key, price, kind) in enumerate(rows):
            y = 360 - index * 80
            name = (
                ui_text.display_name(key)
                if kind == "resource"
                else f"살아있는 {ui_text.display_name(key)}"
            )
            # 자원(닭고기 등)은 item 아이콘, 산 동물은 시트 프레임
            draw_item_icon(key.upper(), 120, y, prefer_item=(kind == "resource"))
            self.item_font.draw(
                165, y, ui_text.display_name(name), (235, 235, 235)
            )
            if kind == "resource":
                owned = game_state.collected_items.get(key, 0)
            else:
                owned = game_state.animal_counts.get(key, 0)
            self.item_font.draw(400, y, f"x {owned}", (255, 224, 120))
            self.item_font.draw(560, y, "판매 x1", (255, 224, 120))
            self.description_font.draw(
                520, y - 20, "SHIFT+클릭: 전부 판매", (180, 190, 205)
            )
            self.description_font.draw(
                165, y - 20, f"$ {price} / 1개", (180, 190, 205)
            )

    def _draw_buy_page(self):
        page_count = len(self.pages)
        title = f"{self.title}  {self.page + 1}/{max(page_count, 1)}"
        self.title_font.draw(260, 440, title, (255, 239, 177))
        items = self.pages[self.page] if self.page < page_count else ()
        for index, (name, price, description, requirement, kind, target) in enumerate(
            items
        ):
            y = 360 - index * 80
            draw_item_icon(name, 120, y)
            self.item_font.draw(
                165, y, ui_text.display_name(name), (235, 235, 235)
            )
            shown_price = effective_price(price, name, kind, target)
            self.item_font.draw(600, y, f"$ {shown_price:,}", (255, 224, 120))
            requirement = effective_requirement(
                requirement, name, kind, target
            )
            if requirement:
                ore, count = requirement
                image = self.ore_images[ore]
                image.draw(450, y + 6, 32, 32)
                self.item_font.draw(480, y, f"x{count}", (255, 224, 120))
            limit = _row_limit(name, kind, target)
            if limit is not None:
                # 갯수 제한 품목: 소유/한도 표시 (미달=노랑, 마감=주황)
                owned, cap = limit
                count_color = (
                    (255, 224, 120) if owned < cap else (255, 150, 120)
                )
                self.item_font.draw(530, y, f"{owned}/{cap}", count_color)
            if kind == "miner":
                owned = game_state.miners[target]
                count_color = (
                    (255, 224, 120)
                    if owned < MAX_MINERS_PER_ZONE
                    else (255, 150, 120)
                )
                self.item_font.draw(
                    520,
                    y,
                    f"{owned}/{MAX_MINERS_PER_ZONE}",
                    count_color,
                )
            if kind == "farmer":
                owned = auto_npc.count(target)
                count_color = (
                    (255, 224, 120)
                    if owned < auto_npc.MAX_PER_ZONE
                    else (255, 150, 120)
                )
                self.item_font.draw(
                    520,
                    y,
                    f"{owned}/{auto_npc.MAX_PER_ZONE}",
                    count_color,
                )
            if kind == "ranch_animal":
                owned = game_state.animal_counts[target]
                count_color = (
                    (255, 224, 120)
                    if owned < MAX_ANIMALS_PER_ZONE
                    else (255, 150, 120)
                )
                self.item_font.draw(
                    520,
                    y,
                    f"{owned}/{MAX_ANIMALS_PER_ZONE}",
                    count_color,
                )
            if kind == "knife":
                self.item_font.draw(
                    520, y, f"x {game_state.hunting_knives}", (255, 224, 120)
                )
            if kind == "manager":
                owned = auto_npc.count_managers(target)
                count_color = (
                    (255, 224, 120)
                    if owned < auto_npc.MAX_MANAGERS
                    else (255, 150, 120)
                )
                self.item_font.draw(
                    520,
                    y,
                    f"{owned}/{auto_npc.MAX_MANAGERS}",
                    count_color,
                )
            if kind == "breeder":
                owned = 1 if game_state.breeders.get(target) else 0
                count_color = (
                    (255, 224, 120) if owned < 1 else (255, 150, 120)
                )
                self.item_font.draw(
                    520, y, f"{owned}/1", count_color
                )
            if kind == "buffet_staff":
                owned = game_state.buffet_staff.get(target, 0)
                # 역할 구분 라벨 (계산대 위쪽=입장 / 아래쪽=결제 — 손님_PRD 3.9)
                role = "입장" if target == "greeter" else "결제"
                self.item_font.draw(
                    335,
                    y,
                    f"[{role}]",
                    (225, 95, 95) if target == "greeter" else (95, 110, 240),
                )
                self.item_font.draw(
                    520,
                    y,
                    f"{owned}/1",
                    (255, 150, 120) if owned else (255, 224, 120),
                )
            if kind == "buffet_staff_upgrade":
                level = game_state.buffet_staff.get(f"{target}_level", 0)
                role = "입장" if target == "greeter" else "결제"
                self.item_font.draw(
                    335,
                    y,
                    f"[{role}]",
                    (225, 95, 95) if target == "greeter" else (95, 110, 240),
                )
                self.item_font.draw(
                    520,
                    y,
                    f"Lv {level}/{game_state.STAFF_MAX_LEVEL}",
                    (
                        (255, 150, 120)
                        if level >= game_state.STAFF_MAX_LEVEL
                        else (255, 224, 120)
                    ),
                )
            if description:
                self.description_font.draw(
                    165,
                    y - 20,
                    ui_text.translate_description(description),
                    (180, 190, 205),
                )

    def _sell_row(self, key, price, kind, sell_all=False):
        """판매 공통: 클릭=1개, shift+클릭=전체 (자원·동물)."""
        if kind == "resource":
            owned = game_state.collected_items.get(key, 0)
            if owned <= 0:
                self.message = ui_text.translate_dynamic(
                    "NO {0}", ui_text.display_name(key)
                )
                self.message_time = get_time()
                return
            count = owned if sell_all else 1
            game_state.collected_items[key] = owned - count
        else:
            owned = game_state.animal_counts.get(key, 0)
            if owned <= 0:
                self.message = ui_text.translate_dynamic(
                    "NO {0}", ui_text.display_name(key)
                )
                self.message_time = get_time()
                return
            count = owned if sell_all else 1
            game_state.animal_counts[key] = owned - count
            for _ in range(count):
                auto_npc.remove_animal(key)
        total = price * count
        game_state.money += total
        game_state.stats["income"] += total
        goal_toast.notify_gold()
        self.message = ui_text.translate_dynamic(
            "SOLD {0} x{1}  +$ {2}", ui_text.display_name(key), count, total
        )
        self.message_time = get_time()
        sfx.play("coins")  # 판매 매출




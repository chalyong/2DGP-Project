from pico2d import get_time

import farm
import tutorial
import ui_text


money = 0
play_start_time = get_time()
fast_mode = False  # P 키 이동 속도 10배 가속 모드
collected_items = {
    "stone": 0,
    "coal": 0,
    "iron": 0,
    "gold": 0,
    "wheat": 0,
    "potato": 0,
    "strawberry": 0,
    "egg": 0,
    "milk": 0,
    "mushroom": 0,
    "chicken": 0,
    "beef": 0,
    "pork": 0,
}

# 요리 레시피 (PRD 6단계 — 뷔페 이전 인벤토리 제작 경로)
# 각 재료 그룹은 "그룹 중 하나"를 1개 소비: (요리명, ((소비그룹1), (소비그룹2), ...))
# 순서는 재료 해금 티어 순 — 쉽게 얻는 재료로 만드는 요리가 앞에 온다
# (계란빵=밀·달걀(T1) → 감자튀김=감자(T2) → 딸기케이크·버섯수프(T3) → 스테이크(후반))
RECIPES = (
    ("EGG BREAD", (("wheat",), ("egg",))),
    ("FRENCH FRIES", (("potato",),)),
    ("BERRY DESSERT", (("strawberry",), ("milk",))),
    ("MUSHROOM SOUP", (("mushroom",), ("milk",))),
    ("STEAK", (("chicken", "beef", "pork"), ("potato",))),
)

# 제작 완료 요리 재고 — collected_items와 같이 레시피 키를 0으로 미리 표시
cooked_items = {name: 0 for name, _ in RECIPES}

# 요리 판매가 (뷔페_PRD 3.3 표 — 손님 결제에 사용, 손님_PRD 4)
# 재료 원가 기준: 밀 60 · 달걀 100 · 감자 120 · 우유 200 · 버섯 400 · 딸기 240 · 고기 400
DISH_PRICES = {
    "FRENCH FRIES": 150,
    "EGG BREAD": 200,
    "BERRY DESSERT": 500,
    "MUSHROOM SOUP": 650,
    "STEAK": 600,
}

# 엔딩 조건 (PRD 10단계): 요리 5종 각 100개 판매 + 보유 금액 기준
ENDING_DISH_COUNT = 100
ENDING_MONEY = 250000

# 요리별 누적 판매량 (엔딩 판정 + 결과 화면 통계)
dish_sales = {name: 0 for name, _ in RECIPES}

# 누적 통계 (엔딩 결과 화면 — PRD 10단계)
stats = {
    "ore_mined": 0,
    "crops_harvested": 0,
    "ranch_items": 0,
    "income": 0,
}


def ending_reached():
    """엔딩 조건: 요리 5종 각 100개 판매 + 보유 금액 기준."""
    return money >= ENDING_MONEY and all(
        dish_sales.get(name, 0) >= ENDING_DISH_COUNT for name, _ in RECIPES
    )


def staff_count():
    """고용 직원 수 (광부·농부·관리인·교배자·뷔페 직원)."""
    return (
        sum(miners.values())
        + sum(npc_farmer_counts.values())
        + sum(npc_manager_counts.values())
        + sum(1 for owned in breeders.values() if owned)
        + buffet_staff["greeter"]
        + buffet_staff["cashier"]
    )


def income_per_minute():
    """분당 수익 (누적 매출 / 플레이 시간)."""
    elapsed_minutes = max(1.0 / 60.0, (get_time() - play_start_time) / 60.0)
    return stats["income"] / elapsed_minutes


def simulate_consume(requests):
    """요청 목록 ((이름, 수량), ...)을 현재 재료로 소비하는 시뮬레이션.

    실제 소비는 하지 않는다. (성공 여부, 재료별 총 소비량 {키: 양}) 반환.
    """
    stock = dict(collected_items)
    cost = {}
    for name, qty in requests:
        groups = None
        for recipe_name, recipe_groups in RECIPES:
            if recipe_name == name:
                groups = recipe_groups
                break
        if not groups or qty <= 0:
            continue
        for group in groups:
            if sum(stock.get(key, 0) for key in group) < qty:
                return False, None
        for group in groups:
            remaining = qty
            for key in group:
                take = min(stock.get(key, 0), remaining)
                stock[key] -= take
                cost[key] = cost.get(key, 0) + take
                remaining -= take
                if remaining == 0:
                    break
    return True, cost


def can_supply(requests):
    """요청 목록이 현재 재료로 전량 공급 가능한지 (소비하지 않음)."""
    ok, _ = simulate_consume(requests)
    return ok


def consume_ingredients(name, count=1):
    """요리 재료 count회분 소비. 전량 검증 후 소비만 하고 요리는 지급하지 않음."""
    if count <= 0:
        return False, "잘못된 수량"
    for recipe_name, groups in RECIPES:
        if recipe_name != name:
            continue
        for group in groups:
            available = sum(collected_items.get(key, 0) for key in group)
            if available < count:
                return False, f"{ui_text.display_name(group[0])} 필요"
        for group in groups:
            remaining = count
            for key in group:
                take = min(collected_items.get(key, 0), remaining)
                collected_items[key] -= take
                remaining -= take
                if remaining == 0:
                    break
        return True, f"{ui_text.display_name(name)} x{count} 소비"
    return False, "알 수 없는 레시피"


def award_dish(name, count=1):
    """리듬게임 성공분만큼 완성 요리 지급."""
    cooked_items[name] = cooked_items.get(name, 0) + count
    import tutorial

    tutorial.check_goal("cook")  # 튜토리얼 T5 (요리 1개 제작)
tools = []
open_tunnels = {
    "stone": True,
    "coal": False,
    "iron": False,
    "gold": False,
}
miners = {
    "stone": 0,
    "coal": 0,
    "iron": 0,
    "gold": 0,
}
passes = []

# 목장: 구역별 동물 마릿수 (시작 닭 1마리 — 목장_PRD 3.7)
animal_counts = {"chicken": 1, "cow": 0, "pig": 0}
# 구역별 마지막 자원 획득 시각 (2분 쿨다운)
animal_cooldowns = {}
# 구역 자동 수확 완료 이벤트 (RanchZone이 꺼내 알림으로 표시)
ranch_events = []
# 보유 사냥용 칼 (1회용 — 목장_PRD 3.4)
hunting_knives = 0
# 구역 동물 상한 (목장_PRD 3.7 확정)
ANIMAL_LIMIT_PER_ZONE = 10
# 교배 전문가 보유 여부 — 구역별 1명 (목장_PRD 3.6/3.7)
breeders = {"chicken": False, "cow": False, "pig": False}
# 고용 직원 수 — auto_npc가 고용할 때 동기화하고 로드 시 sync_hires가 복원 (PRD 9단계 직원 저장)
npc_farmer_counts = {}
npc_manager_counts = {}

# 뷔페 시설 보유 수량 (뷔페_PRD 3.2 — b5 선행 규칙의 기준)
# 시작 시설: 식탁 1, 의자 2. 식탁=보유 의자 ≥ 식탁×2, 의자=빈자리(의자 < 식탁×2) 존재
# 의자·식탁은 좌석만 늘린다 (특수 효과 제거 — 손님_PRD 3.8 재정의)
# 신규: 음료 디스펜서(추가 식사) · 작은 꽃화분(식사 속도) · 큰 화분(결제)
BUFFET_FACILITIES_START = {
    "chair": 2,
    "table": 1,
    "decor": 0,
    "dispenser": 0,
    "flower_small": 0,
    "flower_large": 0,
}
DECOR_MAX = 10  # 뷔페 장식 한도
buffet_facilities = dict(BUFFET_FACILITIES_START)

# 직원 자동화 (PRD 8단계 — 손님_PRD 3.10): 입장·결제 각 1명, 주기 업그레이드 5회
buffet_staff = {
    "greeter": 0,  # 입장 직원 보유 (0/1)
    "cashier": 0,  # 결제 직원 보유 (0/1)
    "greeter_level": 0,  # 입장 주기 업그레이드 (0~6)
    "cashier_level": 0,  # 결제 주기 업그레이드 (0~6)
}
STAFF_BASE_INTERVAL = 60.0  # 기본 자동 처리 주기(초) — 1분에 1회
STAFF_UPGRADE_STEP = 10.0  # 업그레이드당 10초 감소 (6레벨에서 1초)
STAFF_MAX_LEVEL = 6  # 총 6회 (60초 → 1초)

# 농사지: 구역 해금 상태와 심은 작물
# crop_slots 키: (작물, 칸 인덱스) -> 심은 시각(get_time())
farm_unlocked = {
    "wheat": True,
    "potato": False,
    "strawberry": False,
}
crop_slots = {}

PICKAXE_ORDER = (
    "WOOD PICKAXE",
    "STONE PICKAXE",
    "IRON PICKAXE",
    "GOLD PICKAXE",
)
PICKAXE_YIELDS = {
    "WOOD PICKAXE": {"stone": 2},
    "STONE PICKAXE": {"stone": 3, "coal": 2},
    "IRON PICKAXE": {"stone": 5, "coal": 3, "iron": 2},
    "GOLD PICKAXE": {"stone": 10, "coal": 5, "iron": 3, "gold": 2},
}


def mining_yield(ore_name):
    for pickaxe in reversed(PICKAXE_ORDER):
        if pickaxe in tools:
            return PICKAXE_YIELDS[pickaxe].get(ore_name, 1)
    return 1


# 농사지 도구: 곡괭이 등급(작물별 수확량)과 비료(성장 시간 단축)
farm_tools = []
HOE_LEVELS = ("STONE HOE", "IRON HOE", "GOLD HOE")

# 비료 — 개당 총 성장 시간 -5초, 최대 5개 (→ 최대 -25초)
FERTILIZER_MAX = 5
FERTILIZER_REDUCE_SECONDS = 5
GROWTH_STEPS = 3  # seed → sprout → growing → ready (각 STAGE_SECONDS, 총 120초)

# 동물 먹이 — 개당 재획득 쿨다운 -15초, 최대 5개 (→ 최대 -75초)
ANIMAL_FEED_MAX = 5
ANIMAL_FEED_REDUCE_SECONDS = 15
animal_feeds = 0
# 곡괭이처럼 작물별 차등 (밀 → 감자 → 딸기 순으로 감소)
HOE_YIELDS = {
    "STONE HOE": {"wheat": 2},
    "IRON HOE": {"wheat": 3, "potato": 2},
    "GOLD HOE": {"wheat": 5, "potato": 3, "strawberry": 2},
}


def harvest_yield(crop):
    """기본 1개, 보유한 최고 등급 곡괭이의 해당 작물 수확량."""
    for hoe in reversed(HOE_LEVELS):
        if hoe in farm_tools and crop in HOE_YIELDS[hoe]:
            return HOE_YIELDS[hoe][crop]
    return 1


def crop_stage_seconds(base_seconds):
    """비료1개당 총 성장 시간 -5초 (최대5개 → -25초), 단계당 최소 1초.

    튜토리얼 T2-2 진행 중에는 **총** 성장 시간을 10초로 단축한다 (튜토_PRD 3.4).
    기본값은 단계당 40초 → 총 120초, 튜토리얼은 총 10초(단계당 약 3.3초).
    """
    import tutorial

    count = min(farm_tools.count("FERTILIZER"), FERTILIZER_MAX)
    if tutorial.is_growth_shortened():
        total = tutorial.TUTORIAL_GROWTH_SECONDS
    else:
        total = base_seconds * GROWTH_STEPS
    total -= FERTILIZER_REDUCE_SECONDS * count
    return max(1.0, total / GROWTH_STEPS)


def apply_farm_work(crop, kind, index, now):
    """심기·수확 결과 적용 (농부/플레이어 공통). 성공 시 True.

    모션 종료 시점에 호출되므로 상태를 다시 검증한다.
    """
    key = (crop, index)
    stage_seconds = crop_stage_seconds(farm.STAGE_SECONDS)
    if kind == "harvest":
        slot = crop_slots.get(key)
        if slot is None:
            return False
        if farm.crop_stage(slot, now, stage_seconds) != farm.READY_STAGE:
            return False
        yield_amount = harvest_yield(crop)
        collected_items[crop] += yield_amount
        stats["crops_harvested"] += yield_amount
        slot["harvested_at"] = now
        # 재성장은 새 작물이므로 현재 성장 속도를 적용한다
        slot["stage_seconds"] = stage_seconds
        return True
    slot = crop_slots.get(key)
    if slot is not None and farm.crop_stage(slot, now, stage_seconds) is not None:
        return False
    crop_slots[key] = {
        "planted_at": now,
        "harvested_at": None,
        # 심기 시점의 성장 속도 고정 — 이후 비료·튜토리얼 설정이 바뀌어도
        # 진행도가 뒤집히거나 순간成熟하지 않는다 (튜토_PRD 3.4)
        "stage_seconds": stage_seconds,
    }
    return True


# passive income: every MINER_CYCLE_SECONDS each purchased miner yields 1 ore,
# whether or not the player is inside the tunnel
MINER_CYCLE_SECONDS = 2.0
miner_cycle_count = 0
_miner_cycle_last = get_time()


def update_miner_income():
    global miner_cycle_count, _miner_cycle_last

    current_time = get_time()
    while current_time - _miner_cycle_last >= MINER_CYCLE_SECONDS:
        _miner_cycle_last += MINER_CYCLE_SECONDS
        miner_cycle_count += 1
        for ore_name, count in miners.items():
            if count:
                collected_items[ore_name] += count


# --- 저장/불러오기 (PRD 9단계 최소 구현 — 단축키 F5/F9, 메뉴 UI는 이후 이관) ---
import json
import os
import sys
import time

SAVE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "saves")
if getattr(sys, "frozen", False):
    # EXE 실행 시에는 EXE 옆 폴더에 저장 (Program Files 등 쓰기 불가 경로 대응)
    SAVE_DIR = os.path.join(
        os.path.dirname(os.path.abspath(sys.executable)), "saves"
    )
SAVE_VERSION = 1


def _slot_path(slot):
    return os.path.join(SAVE_DIR, f"slot_{slot}.json")


def save_game(slot=1, name=""):
    """현재 상태를 JSON 슬롯에 저장. (성공, 메시지) 반환."""
    if not 1 <= slot <= 5:
        return False, "슬롯 오류"
    now = get_time()
    state = {
        "version": SAVE_VERSION,
        "name": name[:12],
        "saved_at": time.time(),  # 실제 시각 — 슬롯 목록 표시용
        "money": money,
        "collected_items": dict(collected_items),
        "cooked_items": dict(cooked_items),
        "tools": list(tools),
        "farm_tools": list(farm_tools),
        "open_tunnels": dict(open_tunnels),
        "miners": dict(miners),
        "passes": list(passes),
        "animal_counts": dict(animal_counts),
        "hunting_knives": hunting_knives,
        "animal_feeds": animal_feeds,
        "breeders": dict(breeders),
        "buffet_facilities": dict(buffet_facilities),
        "buffet_staff": dict(buffet_staff),
        "npc_farmer_counts": dict(npc_farmer_counts),
        "npc_manager_counts": dict(npc_manager_counts),
        "farm_unlocked": dict(farm_unlocked),
        # 튜토리얼 진행 단계 (구버전 저장에 키가 없으면 0으로 시작)
        "tutorial_step": tutorial.save_state(),
        # 상대시각(get_time 프로세스 기준)은 "경과 초"로 저장해 이식성 유지
        "play_elapsed": now - play_start_time,
        "animal_cooldowns": {k: v - now for k, v in animal_cooldowns.items()},
        "crop_slots": [
            [key[0], key[1],
             slot_data["planted_at"] - now,
             None if slot_data["harvested_at"] is None
             else slot_data["harvested_at"] - now,
             slot_data.get("stage_seconds")]
            for key, slot_data in crop_slots.items()
        ],
        "miner_cycle_count": miner_cycle_count,
        "dish_sales": dict(dish_sales),
        "stats": dict(stats),
    }
    try:
        os.makedirs(SAVE_DIR, exist_ok=True)
        with open(_slot_path(slot), "w", encoding="utf-8") as f:
            json.dump(state, f, ensure_ascii=False, indent=2)
    except OSError:
        return False, "저장 실패"
    return True, f"슬롯 {slot} 저장 완료"


def load_game(slot=1):
    """슬롯을 불러와 상태 복원. 실패 시 상태를 건드리지 않음. (성공, 메시지) 반환."""
    path = _slot_path(slot)
    if not os.path.exists(path):
        return False, f"슬롯 {slot} 없음"
    try:
        with open(path, encoding="utf-8") as f:
            state = json.load(f)
    except (json.JSONDecodeError, OSError):
        return False, "저장 데이터 손상"
    if not isinstance(state, dict) or state.get("version") != SAVE_VERSION:
        return False, "저장 버전 불일치"
    required = ("money", "collected_items", "tools", "animal_counts", "crop_slots")
    if any(key not in state for key in required):
        return False, "저장 데이터 없음"

    global money, play_start_time, hunting_knives, miner_cycle_count
    global _miner_cycle_last, animal_feeds
    now = get_time()
    money = state["money"]
    collected_items.clear()
    collected_items.update(state["collected_items"])
    cooked_items.clear()
    cooked_items.update(state.get("cooked_items", {}))
    for name, _ in RECIPES:  # 구버전 저장에도 레시피 키를 유지한다
        cooked_items.setdefault(name, 0)
    tools[:] = state["tools"]
    farm_tools[:] = state.get("farm_tools", [])
    open_tunnels.clear()
    open_tunnels.update(state.get("open_tunnels", open_tunnels))
    miners.clear()
    miners.update(state.get("miners", miners))
    passes[:] = state.get("passes", [])
    animal_counts.clear()
    animal_counts.update(state["animal_counts"])
    hunting_knives = state.get("hunting_knives", 0)
    animal_feeds = state.get("animal_feeds", 0)
    breeders.clear()
    breeders.update(state.get("breeders", breeders))
    buffet_facilities.clear()
    buffet_facilities.update(
        state.get("buffet_facilities") or BUFFET_FACILITIES_START
    )
    for key in BUFFET_FACILITIES_START:  # 구버전 저장에 신규 시설 키 보완
        buffet_facilities.setdefault(key, 0)
    buffet_staff.clear()
    buffet_staff.update(state.get("buffet_staff", {}))
    for key in ("greeter", "cashier", "greeter_level", "cashier_level"):
        buffet_staff.setdefault(key, 0)
    npc_farmer_counts.clear()
    npc_farmer_counts.update(state.get("npc_farmer_counts", {}))
    npc_manager_counts.clear()
    npc_manager_counts.update(state.get("npc_manager_counts", {}))
    farm_unlocked.clear()
    farm_unlocked.update(state.get("farm_unlocked", farm_unlocked))
    tutorial.load_state(state.get("tutorial_step", 0))  # 튜토리얼 진행 복원
    play_start_time = now - state.get("play_elapsed", 0)
    animal_cooldowns.clear()
    animal_cooldowns.update(
        {k: now + v for k, v in state.get("animal_cooldowns", {}).items()}
    )
    crop_slots.clear()
    for entry in state["crop_slots"]:
        crop, index, planted, harvested = entry[:4]
        # 구버전 저장(4원소)에는 심기 시점 속도가 없으므로 현재 설정으로 채운다
        speed = entry[4] if len(entry) > 4 else None
        crop_slots[(crop, index)] = {
            "planted_at": now + planted,
            "harvested_at": None if harvested is None else now + harvested,
            "stage_seconds": speed if speed else crop_stage_seconds(farm.STAGE_SECONDS),
        }
    miner_cycle_count = state.get("miner_cycle_count", 0)
    dish_sales.clear()
    dish_sales.update(state.get("dish_sales", {}))
    for name, _ in RECIPES:  # 구버전 저장에도 레시피 키를 유지한다
        dish_sales.setdefault(name, 0)
    stats.clear()
    stats.update(state.get("stats", {}))
    for key in ("ore_mined", "crops_harvested", "ranch_items", "income"):
        stats.setdefault(key, 0)
    # 타이틀 체류 후 로드 시 수동 소급 방지 — 경과 시간만큼은 지급하지 않는다
    _miner_cycle_last = get_time()
    return True, f"슬롯 {slot} 불러오기"


def list_saves():
    """슬롯 목록 조회. [(slot, name_or_None), ...] — 5슬롯 전체."""
    result = []
    for slot in range(1, 6):
        path = _slot_path(slot)
        name = None
        if os.path.exists(path):
            try:
                with open(path, encoding="utf-8") as f:
                    data = json.load(f)
                name = data.get("name") or "이름 없음" if isinstance(data, dict) else None
            except (json.JSONDecodeError, OSError):
                name = "(CORRUPT)"
        result.append((slot, name))
    return result


def delete_save(slot):
    """슬롯 삭제. (성공, 메시지) 반환."""
    path = _slot_path(slot)
    if not os.path.exists(path):
        return False, f"슬롯 {slot} 없음"
    try:
        os.remove(path)
    except OSError:
        return False, "삭제 실패"
    return True, f"슬롯 {slot} 삭제"


def save_previews():
    """슬롯 목록 + 표시용 부가 정보 (저장 시각·플레이 시간). {slot: dict}."""
    result = {}
    for slot in range(1, 6):
        path = _slot_path(slot)
        if not os.path.exists(path):
            continue
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
        except (json.JSONDecodeError, OSError):
            result[slot] = {"name": "(CORRUPT)"}
            continue
        if not isinstance(data, dict):
            continue
        result[slot] = {
            "name": data.get("name") or "이름 없음",
            "saved_at": data.get("saved_at"),
            "play_elapsed": data.get("play_elapsed"),
        }
    return result

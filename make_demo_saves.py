"""데모용 세이브 슬롯 생성기.

슬롯 4: 전 재료/음식 100개 + 100만원, 상점 구매 없음
슬롯 5: 엔딩 직전 상태 — 자동화 NPC 전원 구비, 요리 판매량(감자튀김 99·나머지 100),
        전 재료 100개, 200만원

실행: python make_demo_saves.py
출력: Project/saves/slot_4.json, Project/saves/slot_5.json
"""
import json
import os
import time

SAVE_DIR = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "Project", "saves"
)

MATERIALS = (
    "stone", "coal", "iron", "gold",
    "wheat", "potato", "strawberry",
    "egg", "milk", "mushroom",
    "chicken", "beef", "pork",
)
DISHES = (
    "FRENCH FRIES",
    "EGG BREAD",
    "BERRY DESSERT",
    "MUSHROOM SOUP",
    "STEAK",
)
PICKAXES = ("WOOD PICKAXE", "STONE PICKAXE", "IRON PICKAXE", "GOLD PICKAXE")
PASSES = ("COAL TUNNEL PASS", "IRON TUNNEL PASS", "GOLD TUNNEL PASS")


def base_state(name, money):
    """슬롯 공통 골격 — 수집품과 요리는 100개씩."""
    return {
        "version": 1,
        "name": name,
        "saved_at": time.time(),
        "money": money,
        "collected_items": {item: 100 for item in MATERIALS},
        "cooked_items": {dish: 100 for dish in DISHES},
        "tools": [],
        "farm_tools": [],
        "open_tunnels": {
            "stone": True,
            "coal": False,
            "iron": False,
            "gold": False,
        },
        "miners": {"stone": 0, "coal": 0, "iron": 0, "gold": 0},
        "passes": [],
        "animal_counts": {"chicken": 1, "cow": 0, "pig": 0},
        "hunting_knives": 0,
        "animal_feeds": 0,
        "breeders": {"chicken": False, "cow": False, "pig": False},
        "buffet_facilities": {
            "chair": 2,
            "table": 1,
            "decor": 0,
            "dispenser": 0,
            "flower_small": 0,
            "flower_large": 0,
        },
        "buffet_staff": {
            "greeter": 0,
            "cashier": 0,
            "greeter_level": 0,
            "cashier_level": 0,
        },
        "npc_farmer_counts": {},
        "npc_manager_counts": {},
        "farm_unlocked": {"wheat": True, "potato": False, "strawberry": False},
        "play_elapsed": 0.0,
        "animal_cooldowns": {},
        "crop_slots": [],
        "miner_cycle_count": 0,
        "dish_sales": {dish: 0 for dish in DISHES},
        "stats": {
            "ore_mined": 0,
            "crops_harvested": 0,
            "ranch_items": 0,
            "income": 0,
        },
    }


def slot4_state():
    """4번 — 상점 구매 없음, 전 재료/음식 100개, 100만원."""
    state = base_state("구매없음", 1_000_000)
    state["stats"]["income"] = 900_000
    return state


def slot5_state():
    """5번 — 엔딩 직전: 자동화 NPC 전원 + 요리 판매량 + 200만원."""
    state = base_state("엔딩직전", 2_000_000)
    state["tools"] = list(PICKAXES)
    state["farm_tools"] = ["GOLD HOE"] + ["FERTILIZER"] * 5
    state["open_tunnels"] = {
        "stone": True,
        "coal": True,
        "iron": True,
        "gold": True,
    }
    state["miners"] = {"stone": 10, "coal": 10, "iron": 10, "gold": 10}
    state["passes"] = list(PASSES)
    state["animal_counts"] = {"chicken": 10, "cow": 10, "pig": 10}
    state["hunting_knives"] = 3
    state["animal_feeds"] = 5
    state["breeders"] = {"chicken": True, "cow": True, "pig": True}
    state["buffet_facilities"] = {
        "chair": 10,
        "table": 5,
        "decor": 10,
        "dispenser": 4,
        "flower_small": 5,
        "flower_large": 10,
    }
    state["buffet_staff"] = {
        "greeter": 1,
        "cashier": 1,
        "greeter_level": 6,
        "cashier_level": 6,
    }
    state["npc_farmer_counts"] = {"wheat": 3, "potato": 3, "strawberry": 3}
    state["npc_manager_counts"] = {"chicken": 1, "cow": 1, "pig": 1}
    state["farm_unlocked"] = {"wheat": True, "potato": True, "strawberry": True}
    state["play_elapsed"] = 3600.0
    state["dish_sales"] = {
        "FRENCH FRIES": 99,
        "EGG BREAD": 100,
        "BERRY DESSERT": 100,
        "MUSHROOM SOUP": 100,
        "STEAK": 100,
    }
    state["stats"] = {
        "ore_mined": 1200,
        "crops_harvested": 800,
        "ranch_items": 600,
        "income": 1_900_000,
    }
    return state


def write_slot(slot, state):
    os.makedirs(SAVE_DIR, exist_ok=True)
    path = os.path.join(SAVE_DIR, f"slot_{slot}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)
    print(f"WROTE {path}")


if __name__ == "__main__":
    write_slot(4, slot4_state())
    write_slot(5, slot5_state())

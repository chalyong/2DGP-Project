# 플레이 모드 — 게임 로직 전체 (씬 전환·이벤트·업데이트·엔딩/클리어 화면)
# main.py는 이 모드와 title_mode 사이의 루프 전환만 담당한다.
import importlib

import game_clock  # 일시정지 시계 — 게임 모듈 import보다 먼저 와야 한다

from pico2d import (
    clear_canvas,
    get_events,
    get_time,
    load_font,
    load_image,
    update_canvas,
)
import pico2d.pico2d as _pico2d_core  # 렌더러·윈도우 전역이 보관된 서브모듈
from sdl2 import (
    SDL_KEYDOWN,
    SDL_MOUSEBUTTONDOWN,
    SDL_QUIT,
    SDLK_ESCAPE,
    SDLK_F5,
    SDLK_F9,
    SDLK_SPACE,
    SDL_RenderClear,
    SDL_SetRenderDrawColor,
)

import game_world
import game_state
import camera
import farm
import ranch
import buffet
import auto_npc
import guest
import goal_toast
import sfx
import tutorial
from background import Background
from props import (
    Breeder,
    Building,
    BuffetChef,
    BuffetDecor,
    BuffetExit,
    BuffetShopkeeper,
    DiningFurniture,
    FarmExit,
    FarmMerchant,
    KitchenDishes,
    MineExit,
    MineMerchant,
    RanchExit,
    RanchMerchant,
    TunnelExit,
)
from mine_entrance import MineEntrance
from tunnel_ore import TunnelOre
from auto_npc import Miner
from farm import FarmZone
from player import Player, WORLD_PATH_Y
from hud import Hud
from shop import (
    BUFFET_SHOP_PAGES,
    FARM_SELL_PAGES,
    FARM_SHOP_PAGES,
    RANCH_SELL_PAGES,
    RANCH_SHOP_PAGES,
    Shop,
)
from inventory import Inventory
from cook_menu import CookMenu
from save_menu import SaveMenu
from pause_menu import PauseMenu
from ui_text import load_ui_font
import ui_text


quit = False  # True면 메인 루프 종료
next_mode = None  # 전환할 모드 (title_mode)
clear_open = False  # 엔딩 클리어 화면 표시 중
endless = False  # 엔딩 후 무한 모드 (클리어 계속 선택 시 True, 재발동 없음)
in_mine = False
in_tunnel = False
in_farm = False
in_ranch = False
in_buffet = False
current_tunnel = None
player = None
background = None
inventory = None
save_menu = SaveMenu()
pause_menu = PauseMenu()

ENTRANCES = (
    (486, "stone"),
    (786, "coal"),
    (1086, "iron"),
    (1396, "gold"),
)
ENTRANCE_X = dict((ore_name, x) for x, ore_name in ENTRANCES)

MINE_MERCHANT_X = 320  # 광산 구매 상인 위치 (튜토리얼 T4-1 방문 판정에도 사용)

# purchased miners: fixed slots centered on the tunnel, x grows per purchase
MINER_SLOT_SPACING = 60
MINER_SLOT_CENTER_X = 800
MINER_SLOT_Y = 150


def miner_slot_x(index):
    return MINER_SLOT_CENTER_X + (index - 4.5) * MINER_SLOT_SPACING


def reload_current_scene():
    """불러오기 후 현재 씬을 재구성한다 (상점·동물·작물 상태 반영)."""
    if in_tunnel:
        enter_tunnel(current_tunnel)
    elif in_mine:
        enter_mine()
    elif in_farm:
        enter_farm()
    elif in_ranch:
        enter_ranch()
    elif in_buffet:
        enter_buffet()
    else:
        reset_world()
    # 동물 카운트를 저장값에 맞춘다 (초과분 제거 + 부족분 배치)
    for animal in game_state.animal_counts:
        while auto_npc.count_animals(animal) > game_state.animal_counts[animal]:
            auto_npc.remove_animal(animal)
    auto_npc.ensure_animal_population()
    # 고용 직원(농부·목장 관리인)도 저장값과 맞춘다
    auto_npc.sync_hires()
    # 손님은 저장하지 않으므로 로드 시 초기화 후 재유입 (손님_PRD 3.10)
    guest.clear()


# 저장 메뉴 로드 성공 시 현재 씬 재구성
save_menu.on_load = reload_current_scene


def begin_new():
    """타이틀 START — 상태를 기본값으로 초기화하고 새 게임을 시작한다."""
    global clear_open, endless

    importlib.reload(game_state)  # money·창고·통계 등 기본값으로
    clear_open = False
    endless = False
    if pause_menu.open:
        pause_menu.resume(player)
    if save_menu.open:
        save_menu.close(player)
    game_clock.end_pause()
    reset_world()
    guest.clear()


def begin_loaded():
    """타이틀 LOAD — 저장을 불러와 현재 씬을 재구성한다."""
    global clear_open, endless

    clear_open = False
    endless = False
    if pause_menu.open:
        pause_menu.resume(player)
    reload_current_scene()


# --- 엔딩 클리어 화면 ---
# 버튼은 clear.png에 그려진 이미지를 그대로 사용 (TITLE = 타이틀로 / NEXT = 계속 진행)
# 좌표는 clear.png 원본 픽셀 (1532x840) 기준 — 화면 배율에 맞춰 변환해 클릭 영역 계산
CLEAR_TITLE_BTN = (578, 385, 750, 570)  # 초록 TITLE 버튼
CLEAR_NEXT_BTN = (783, 385, 955, 570)  # 어두운 NEXT 버튼
_clear_image = None
_clear_font = None
_clear_font_small = None


def _ensure_clear_assets():
    """클리어 화면 에셋 로드 (캔버스 오픈 후)."""
    global _clear_image, _clear_font, _clear_font_small
    if _clear_image is None:
        _clear_image = load_image("assets/ui/clear.png")
        _clear_font = load_ui_font(20)
        _clear_font_small = load_ui_font(16)


def _clear_button_rect(box):
    """clear.png 버튼 영역(원본 픽셀) → 화면 좌표 (좌상단, 우하단)."""
    _ensure_clear_assets()
    w, h = _clear_image.w, _clear_image.h
    scale = min(camera.SCREEN_WIDTH / w, camera.SCREEN_HEIGHT / h)
    dw, dh = round(w * scale), round(h * scale)
    left = camera.SCREEN_WIDTH // 2 - dw // 2
    top = camera.SCREEN_HEIGHT // 2 - dh // 2
    x0 = left + round(box[0] * scale)
    y0 = top + round(box[1] * scale)
    x1 = left + round(box[2] * scale)
    y1 = top + round(box[3] * scale)
    return (x0, camera.SCREEN_HEIGHT - y1, x1, camera.SCREEN_HEIGHT - y0)


def _in_rect(rect, x, y):
    x0, y0, x1, y1 = rect
    return x0 <= x <= x1 and y0 <= y <= y1


def _goto_title():
    global next_mode
    import title_mode
    next_mode = title_mode


def _open_clear():
    """엔딩 조건 달성 — 클리어 화면으로 전환하고 위쪽 오버레이를 정리."""
    global clear_open
    clear_open = True
    if save_menu.open:
        save_menu.close(player)


def _continue_endless():
    """엔딩 후 무한 모드 — 클리어 화면을 닫고 계속 플레이 (엔딩 재발동 없음)."""
    global clear_open, endless

    clear_open = False
    endless = True


def _draw_clear():
    """클리어 화면: clear 이미지(TITLE/NEXT 버튼 포함) + 플레이 통계."""
    _ensure_clear_assets()
    # 배경 이미지를 화면에 맞춰 비율 유지로맞춤 (검은 여백)
    w, h = _clear_image.w, _clear_image.h
    scale = min(camera.SCREEN_WIDTH / w, camera.SCREEN_HEIGHT / h)
    _clear_image.draw(
        camera.SCREEN_WIDTH // 2,
        camera.SCREEN_HEIGHT // 2,
        round(w * scale),
        round(h * scale),
    )
    # 좌측 여백: 요리 판매량 (엔딩 달성 근거)
    _clear_font.draw(20, 470, "요리 판매량", (30, 110, 60))
    y = 440
    for name, _groups in game_state.RECIPES:
        count = game_state.dish_sales.get(name, 0)
        _clear_font_small.draw(
                24, y, f"{ui_text.display_name(name)}  {count}", (25, 25, 25)
            )
        y -= 26
    # 우측 여백: 플레이 통계 (PRD 10단계)
    elapsed = max(0, get_time() - game_state.play_start_time)
    lines = (
        ("플레이 시간", f"{int(elapsed) // 60:02d}:{int(elapsed) % 60:02d}"),
        ("소지금", f"${game_state.money:,}"),
        ("분당 수입", f"${game_state.income_per_minute():,.0f}"),
        ("채굴 광석", f"{game_state.stats['ore_mined']:,}"),
        ("수확 작물", f"{game_state.stats['crops_harvested']:,}"),
        ("목장 산출", f"{game_state.stats['ranch_items']:,}"),
        ("고용 직원", f"{game_state.staff_count()}"),
    )
    y = 470
    for label, value in lines:
        _clear_font_small.draw(565, y, f"{label:<11} {value}", (70, 70, 70))
        y -= 26


def handle_events():
    global quit, next_mode

    for event in get_events():
        if event.type == SDL_QUIT:
            quit = True
        elif clear_open:
            # 엔딩 클리어 화면: clear.png의 이미지 버튼만 처리
            #   TITLE → 타이틀 모드 / NEXT → 게임 계속 진행
            if (
                event.type == SDL_MOUSEBUTTONDOWN
                and getattr(event, "button", 1) == 1
            ):
                x = event.x
                y = camera.SCREEN_HEIGHT - event.y
                if _in_rect(_clear_button_rect(CLEAR_TITLE_BTN), x, y):
                    sfx.play("click")
                    _goto_title()
                elif _in_rect(_clear_button_rect(CLEAR_NEXT_BTN), x, y):
                    sfx.play("click")
                    _continue_endless()
        elif event.type == SDL_KEYDOWN and event.key == SDLK_ESCAPE:
            if save_menu.open:
                save_menu.close(player)
            elif pause_menu.open:
                pause_menu.resume(player)  # ESC 다시 누르기 → 재개
            else:
                pause_menu.open_menu(player)
        elif pause_menu.open:
            # 일시정지 중에는 메뉴 입력만 처리 (종료 버튼 → 타이틀 화면으로)
            if pause_menu.handle_event(event, player) == "quit":
                pause_menu.resume(player)  # 잠금 해제·게임 시계 재개
                _goto_title()
        elif save_menu.open:
            save_menu.handle_event(event, player)
        elif event.type == SDL_KEYDOWN and event.key == SDLK_F5:
            ok, msg = game_state.save_game(1)
            print(msg)
        elif event.type == SDL_KEYDOWN and event.key == SDLK_F9:
            ok, msg = game_state.load_game(1)
            print(msg)
            if ok:
                reload_current_scene()
        elif inventory.open:
            game_world.handle_event(event)
        elif (
            event.type == SDL_KEYDOWN
            and event.key == SDLK_SPACE
            and in_tunnel
            and abs(player.x - 64) <= 50
            and abs(player.y - 150) <= 80
        ):
            leave_tunnel()
        elif (
            event.type == SDL_KEYDOWN
            and event.key == SDLK_SPACE
            and in_mine
            and not in_tunnel
            and abs(player.x - 64) <= 50
            and abs(player.y - 150) <= 80
        ):
            leave_mine()
        elif (
            event.type == SDL_KEYDOWN
            and event.key == SDLK_SPACE
            and in_mine
            and not in_tunnel
        ):
            for x, ore_name in ENTRANCES:
                if (
                    game_state.open_tunnels[ore_name]
                    and abs(player.x - x) <= 50
                    and abs(player.y - 180) <= 80
                ):
                    enter_tunnel(ore_name)
                    break
            else:
                game_world.handle_event(event)
        elif (
            event.type == SDL_KEYDOWN
            and event.key == SDLK_SPACE
            and in_farm
            and abs(player.x - farm.EXIT[0]) <= 90
            and player.y >= farm.EXIT[1] - 140
        ):
            leave_farm()
        elif (
            event.type == SDL_KEYDOWN
            and event.key == SDLK_SPACE
            and in_ranch
            and abs(player.x - ranch.EXIT[0]) <= 90
            and player.y >= ranch.EXIT[1] - 140
        ):
            leave_ranch()
        elif (
            event.type == SDL_KEYDOWN
            and event.key == SDLK_SPACE
            and in_buffet
            and abs(player.x - buffet.EXIT[0]) <= 90
            and player.y <= buffet.EXIT[1] + 140
        ):
            leave_buffet()
        elif (
            event.type == SDL_KEYDOWN
            and event.key == SDLK_SPACE
            and in_buffet
            and not player.movement_locked
            and 180 <= player.x <= 300
            and 458 <= player.y <= 590
        ):
            # 계산대 위쪽=입장, 아래쪽=결제 (손님_PRD 3.9 — 상인·요리사와 배타)
            guest.handle_space(player)
        elif (
            event.type == SDL_KEYDOWN
            and event.key == SDLK_SPACE
            and not in_mine
            and not in_farm
            and not in_ranch
            and not in_buffet
            and not in_tunnel
            and abs(player.x - 160) <= 50
        ):
            # 집 앞: 저장·불러오기 메뉴 (PRD 9단계)
            save_menu.open_menu(player)
        elif (
            event.type == SDL_KEYDOWN
            and event.key == SDLK_SPACE
            and not in_mine
            and not in_farm
            and not in_ranch
            and not in_buffet
            and abs(player.x - 480) <= 50
        ):
            tutorial.check_goal("farm")  # 튜토리얼 T1 완료
            enter_farm()
        elif (
            event.type == SDL_KEYDOWN
            and event.key == SDLK_SPACE
            and not in_mine
            and not in_farm
            and not in_ranch
            and not in_buffet
            and abs(player.x - 800) <= 50
        ):
            enter_ranch()
        elif (
            event.type == SDL_KEYDOWN
            and event.key == SDLK_SPACE
            and not in_mine
            and not in_buffet
            and abs(player.x - 1440) <= 50
        ):
            enter_mine()
        elif (
            event.type == SDL_KEYDOWN
            and event.key == SDLK_SPACE
            and not in_mine
            and not in_farm
            and not in_ranch
            and not in_buffet
            and abs(player.x - 1120) <= 50
        ):
            enter_buffet()
        else:
            game_world.handle_event(event)


def update_world():
    game_state.update_miner_income()
    auto_npc.update()
    guest.update()
    previous_position = (player.x, player.y)
    game_world.update()
    _check_tutorial_growth()
    _check_tutorial_miner_shop()
    if in_farm and _sprinkler_blocked(player.x, player.y):
        player.x, player.y = previous_position
    if in_ranch and ranch.fence_blocked(player.x, player.y):
        # 울타리 통과 불가 (하단 중앙 게이트만 허용)
        player.x, player.y = previous_position
    if in_buffet:
        # 입구가 설치된 y좌표보다 아래로 내려갈 수 없음 (뷔페_PRD 3.1 하단 입구)
        if player.y < buffet.EXIT[1]:
            player.y = buffet.EXIT[1]
        camera.follow_2d(player.x, player.y)
    elif in_farm or in_ranch:
        # 출구가 설치된 y좌표보다 위로 올라갈 수 없음
        exit_y = farm.EXIT[1] if in_farm else ranch.EXIT[1]
        if player.y > exit_y:
            player.y = exit_y
        camera.follow_2d(player.x, player.y)
    else:
        camera.follow(player.x)


def _sprinkler_blocked(x, y):
    return any(farm.is_sprinkler_hit(crop, x, y) for crop in farm.ZONES)


def _check_tutorial_growth():
    """튜토리얼 T2-2 (성장 확인) — 심은 칸이 ready에 도달하면 완료."""
    goal_info = tutorial.current_goal()
    if goal_info is None or goal_info[1] != "grow":
        return
    now = get_time()
    stage_seconds = game_state.crop_stage_seconds(farm.STAGE_SECONDS)
    for (crop, _index), slot in game_state.crop_slots.items():
        if slot.get("harvested_at") is not None:
            continue
        if farm.crop_stage(slot, now, stage_seconds) == farm.READY_STAGE:
            tutorial.check_goal("grow")
            return


def _check_tutorial_miner_shop():
    """튜토리얼 T4-1 (광산 상인 방문) — 상인 근처 도달 시 완료."""
    goal_info = tutorial.current_goal()
    if goal_info is None or goal_info[1] != "shop":
        return
    if not in_mine or in_tunnel:
        return
    if abs(player.x - MINE_MERCHANT_X) <= 120 and abs(player.y - 150) <= 120:
        tutorial.check_goal("shop")


def update():
    """모드 루프에서 호출 — 일시정지/클리어 중엔 로직을 멈춘다."""
    if pause_menu.open or clear_open:
        return
    update_world()
    goal_toast.update()
    if not endless and game_state.ending_reached():
        _open_clear()


def reset_world():
    global background, player, inventory, in_mine, in_tunnel, in_farm, in_ranch, in_buffet

    sfx.stop_all()  # 지역 이동 — 남은 효과음 종료
    tutorial.current_region = "world"
    in_mine = False
    in_tunnel = False
    in_farm = False
    in_ranch = False
    auto_npc.in_ranch = False
    auto_npc.in_farm = False
    in_buffet = False
    game_world.clear()
    camera.restore_world()
    camera.reset()
    background = Background()
    game_world.add_object(background, depth=0)
    game_world.add_object(Hud(), depth=9)
    buildings = [
        Building("assets/buildings/house_exterior.png", 160),
        Building("assets/buildings/farm_exterior.png", 480),
        Building("assets/buildings/ranch_exterior.png", 800),
        Building("assets/buildings/buffet_exterior.png", 1120),
        Building("assets/buildings/mine_exterior.png", 1440),
    ]
    game_world.add_objects(buildings, depth=1)
    game_world.add_object(BuffetDecor(), depth=1)  # 장식품 — 뷔페 건물 근처
    game_world.add_object(guest.GuestLayer("ext"), depth=1)
    player = Player()
    game_world.add_object(player, depth=2)
    inventory = Inventory(player)
    game_world.add_object(inventory, depth=8)


def enter_mine():
    global in_mine, in_tunnel

    sfx.stop_all()
    sfx.play("door")
    tutorial.current_region = "mine"
    tutorial.check_goal("travel_mine")  # ????: ?? ??
    in_mine = True
    in_tunnel = False
    game_world.clear()
    background.use_mine_map()
    player.x = 64
    player.y = 150
    player.pressed_keys.clear()
    if player.state == "RUN":
        player.stop_running()
    game_world.add_object(background, depth=0)
    game_world.add_object(Hud(), depth=9)
    game_world.add_object(MineExit(64, 150), depth=1)
    for x, ore_name in ENTRANCES:
        game_world.add_object(
            MineEntrance(
                x,
                180,
                f"assets/item/ore_{ore_name}.png",
                ore_name,
            ),
            depth=1,
        )
    merchant = MineMerchant(MINE_MERCHANT_X, 150)
    sell_merchant = MineMerchant(240, 150)
    game_world.add_object(merchant, depth=1)
    game_world.add_object(sell_merchant, depth=1)
    game_world.add_object(player, depth=2)
    game_world.add_object(Shop(player, merchant), depth=8)
    game_world.add_object(Shop(player, sell_merchant, mode="sell"), depth=8)
    game_world.add_object(Inventory(player), depth=8)
    camera.reset()


def enter_tunnel(ore_name):
    global in_tunnel, current_tunnel

    sfx.stop_all()
    in_tunnel = True
    current_tunnel = ore_name
    game_world.clear()
    background.use_tunnel_map()
    player.x = 64
    player.y = 150
    player.pressed_keys.clear()
    if player.state == "RUN":
        player.stop_running()
    game_world.add_object(background, depth=0)
    game_world.add_object(Hud(), depth=9)
    game_world.add_object(TunnelExit(64, 150), depth=1)
    game_world.add_object(
        TunnelOre(
            800,
            350,
            f"assets/item/ore_{ore_name}.png",
            player,
            ore_name,
        ),
        depth=1,
    )
    for index in range(game_state.miners[ore_name]):
        game_world.add_object(
            Miner(miner_slot_x(index), MINER_SLOT_Y, ore_name),
            depth=1,
        )
    game_world.add_object(player, depth=2)
    game_world.add_object(Inventory(player), depth=8)
    camera.reset()


def enter_farm():
    global in_farm

    sfx.stop_all()
    sfx.play("door")
    tutorial.current_region = "farm"
    in_farm = True
    auto_npc.in_farm = True
    game_world.clear()
    camera.reset()
    camera.set_world(farm.SIZE, farm.SIZE)
    background.use_farm_map()
    player.top_view = True
    player.x = farm.PLAYER_SPAWN[0]
    player.y = farm.PLAYER_SPAWN[1]
    player.pressed_keys.clear()
    if player.state == "RUN":
        player.stop_running()
    game_world.add_object(background, depth=0)
    game_world.add_object(Hud(), depth=9)
    game_world.add_object(FarmExit(*farm.EXIT), depth=1)
    merchant = FarmMerchant(*farm.MERCHANT)
    game_world.add_object(merchant, depth=1)
    for crop in farm.ZONES:
        game_world.add_object(FarmZone(crop, player), depth=1)
    game_world.add_object(player, depth=2)
    game_world.add_object(
        Shop(player, merchant, pages=FARM_SHOP_PAGES, title="농사 상점"),
        depth=8,
    )
    sell_merchant = FarmMerchant(*farm.SELL_MERCHANT)
    game_world.add_object(sell_merchant, depth=1)
    game_world.add_object(
        Shop(
            player,
            sell_merchant,
            mode="sell",
            sell_rows=FARM_SELL_PAGES,
            title="농사 시장",
        ),
        depth=8,
    )
    game_world.add_object(Inventory(player), depth=8)


def leave_farm():
    sfx.play("door")
    reset_world()
    player.x = 480
    player.y = WORLD_PATH_Y
    camera.follow(player.x)


def enter_ranch():
    global in_ranch

    sfx.stop_all()
    sfx.play("door")
    tutorial.current_region = "ranch"
    tutorial.check_goal("travel_ranch")  # ????: ?? ??
    in_ranch = True
    auto_npc.in_ranch = True
    game_world.clear()
    camera.reset()
    camera.set_world(ranch.SIZE, ranch.SIZE)
    background.use_ranch_map()
    player.top_view = True
    player.x = ranch.PLAYER_SPAWN[0]
    player.y = ranch.PLAYER_SPAWN[1]
    player.pressed_keys.clear()
    if player.state == "RUN":
        player.stop_running()
    game_world.add_object(background, depth=0)
    game_world.add_object(Hud(), depth=9)
    game_world.add_object(RanchExit(*ranch.EXIT), depth=1)
    merchant = RanchMerchant(*ranch.MERCHANT)
    game_world.add_object(merchant, depth=1)
    for animal in ranch.ZONES:
        game_world.add_object(ranch.RanchZone(animal, player), depth=1)
        game_world.add_object(
            Breeder(animal, *ranch.breeder_position(animal)), depth=1
        )
    game_world.add_object(player, depth=2)
    game_world.add_object(
        Shop(player, merchant, pages=RANCH_SHOP_PAGES, title="목장 상점"),
        depth=8,
    )
    sell_merchant = RanchMerchant(*ranch.SELL_MERCHANT)
    game_world.add_object(sell_merchant, depth=1)
    game_world.add_object(
        Shop(
            player,
            sell_merchant,
            mode="sell",
            sell_rows=RANCH_SELL_PAGES,
            title="목장 시장",
        ),
        depth=8,
    )
    game_world.add_object(Inventory(player), depth=8)


def leave_ranch():
    sfx.play("door")
    reset_world()
    player.x = 800
    player.y = WORLD_PATH_Y
    camera.follow(player.x)


def enter_buffet():
    global in_buffet

    sfx.stop_all()
    sfx.play("door")
    tutorial.current_region = "buffet"
    tutorial.check_goal("travel_buffet")  # ????: ?? ??
    in_buffet = True
    game_world.clear()
    camera.reset()
    camera.set_world(buffet.SIZE, buffet.SIZE)
    background.use_buffet_map()
    player.top_view = True
    player.x = buffet.PLAYER_SPAWN[0]
    player.y = buffet.PLAYER_SPAWN[1]
    player.pressed_keys.clear()
    if player.state == "RUN":
        player.stop_running()
    game_world.add_object(background, depth=0)
    game_world.add_object(Hud(), depth=9)
    game_world.add_object(BuffetExit(*buffet.EXIT), depth=1)
    shopkeeper = BuffetShopkeeper(620, 540)  # 계산대 구역 (뷔페_PRD 3.1)
    game_world.add_object(shopkeeper, depth=1)
    chef = BuffetChef(350, 700)  # 주방 구역 (뷔페_PRD 3.1)
    game_world.add_object(chef, depth=1)
    game_world.add_object(KitchenDishes(), depth=1)
    game_world.add_object(DiningFurniture(), depth=1)
    game_world.add_object(guest.GuestLayer("interior"), depth=1)
    game_world.add_object(player, depth=2)
    game_world.add_object(
        Shop(player, shopkeeper, pages=BUFFET_SHOP_PAGES, title="뷔페 상점"),
        depth=8,
    )
    game_world.add_object(CookMenu(player, chef), depth=8)
    game_world.add_object(Inventory(player), depth=8)


def leave_buffet():
    sfx.play("door")
    reset_world()
    player.x = 1120
    player.y = WORLD_PATH_Y
    camera.follow(player.x)


def leave_tunnel():
    global current_tunnel

    sfx.play("door")
    entrance_x = ENTRANCE_X[current_tunnel]
    current_tunnel = None
    enter_mine()
    player.x = entrance_x
    player.y = 150
    camera.follow(player.x)


def leave_mine():
    sfx.play("door")
    reset_world()
    player.x = 1440
    player.y = WORLD_PATH_Y
    camera.follow(player.x)


def render():
    # clear 색 = 검정(0,0,0) — 전체화면 여백(letterbox)과 빈 영역 바탕색
    if _pico2d_core.renderer is not None:
        SDL_SetRenderDrawColor(_pico2d_core.renderer, 0, 0, 0, 255)
        SDL_RenderClear(_pico2d_core.renderer)
    else:
        clear_canvas()
    game_world.render()
    if not pause_menu.open and not clear_open:
        goal_toast.draw()  # 우측 하단 목표 토스트
    save_menu.draw()
    pause_menu.draw()
    if clear_open:
        _draw_clear()
    update_canvas()


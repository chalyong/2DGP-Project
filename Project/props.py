"""장면 장식 오브젝트: 건물 외관·출입구·상인 (이미지 + 좌표 드로우)."""
from pico2d import get_time, load_font, load_image

import buffet
import camera
import game_state
from ui_text import load_ui_font

# --- 원본 해상도 NPC 시트 렌더 -------------------------------------------------
# 재생성된 시트는 다운샘플링하지 않은 원본 픽셀이다. 파일은 그대로 두고
# 렌더링 단계에서만 작게 그려 기존 화면 크기를 유지한다.
NATIVE_STRIP_MIN_HEIGHT = 128  # 이보다 높으면 원본 해상도 단일행 4프레임 시트
FIGURE_SCREEN_HEIGHT = 54  # 화면상 인물 높이 (기존 통일 규격 유지)
LEGACY_CELL_SIZE = 64  # 구형 정사각 프레임 및 발 기준선 오프셋


def draw_character_frame(image, index, x, y, flip=""):
    """캐릭터 시트 프레임을 화면 크기에 맞춰 그린다.

    원본 고해상도 단일행 4프레임 시트(h>NATIVE_STRIP_MIN_HEIGHT): 파일은 그대로 두고
    렌더링할 때만 축소한다. 목표 높이 FIGURE_SCREEN_HEIGHT로 스케일하고,
    하단선이 기존 64셀과 동일한 위치(중심에서 반칸 아래)에 오도록 배치한다.
    구형 정사각 셀 시트: 기존처럼 셀 전체를 원크기로 그린다.
    """
    if image.h <= NATIVE_STRIP_MIN_HEIGHT:
        cell = min(LEGACY_CELL_SIZE, image.h)
        image.clip_composite_draw(
            index * cell, 0, cell, cell, 0, flip, x, y, cell, cell
        )
        return
    cell_w = image.w // 4  # 재생성 NPC 시트는 모두 가로 4프레임
    scale = FIGURE_SCREEN_HEIGHT / image.h
    draw_w = round(cell_w * scale)
    draw_h = FIGURE_SCREEN_HEIGHT
    # 기존 셀은 중심 기준 위아래 32px, 발바닥은 아래쪽 경계선(-32)에 있었다.
    center_y = y - LEGACY_CELL_SIZE // 2 + draw_h // 2
    image.clip_composite_draw(
        index * cell_w,
        0,
        cell_w,
        image.h,
        0,
        flip,
        x,
        center_y,
        draw_w,
        draw_h,
    )


class Building:
    def __init__(self, image_path, x, y=267):
        # 콘텐츠 하단이 기본 맵 도로 상단(y=198)에 닿도록 중심 y=267
        self.image = load_image(image_path)
        self.x = x
        self.y = y

    def update(self):
        pass

    def draw(self):
        self.image.draw(self.x - camera.x, self.y - camera.y)


class MineExit:
    image = None

    def __init__(self, x, y):
        self.x = x
        self.y = y
        if MineExit.image is None:
            MineExit.image = load_image("assets/buildings/mine_exit.png")

    def update(self):
        pass

    def draw(self):
        self.image.draw(self.x - camera.x, self.y - camera.y)


class TunnelExit:
    image = None

    def __init__(self, x, y):
        self.x = x
        self.y = y
        if TunnelExit.image is None:
            TunnelExit.image = load_image("assets/buildings/tunnel_exit.png")

    def update(self):
        pass

    def draw(self):
        self.image.draw(self.x - camera.x, self.y - camera.y)


FARM_EXIT_DRAW = (300, 158)


class FarmExit:
    image = None

    def __init__(self, x, y):
        self.x = x
        self.y = y
        if FarmExit.image is None:
            FarmExit.image = load_image("assets/buildings/farm_exit.png")
        self.image = FarmExit.image

    def update(self):
        pass

    def draw(self):
        self.image.draw(
            self.x - camera.x,
            self.y - camera.y,
            *FARM_EXIT_DRAW,
        )


class MineMerchant:
    image = None

    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.frame = 0
        self.frame_timer = 0
        if MineMerchant.image is None:
            MineMerchant.image = load_image(
                "assets/npc/mine_merchant_idle.png"
            )

    def update(self):
        self.frame_timer += 1
        if self.frame_timer >= 12:
            self.frame = (self.frame + 1) % 4
            self.frame_timer = 0

    def draw(self):
        # 원본 해상도 시트는 렌더링 단계에서만 화면 크기로 축소
        draw_character_frame(
            self.image,
            self.frame,
            self.x - camera.x,
            self.y - camera.y,
        )


class RanchExit:
    image = None

    def __init__(self, x, y):
        self.x = x
        self.y = y
        if RanchExit.image is None:
            RanchExit.image = load_image("assets/buildings/ranch_exit.png")

    def update(self):
        pass

    def draw(self):
        self.image.draw(self.x - camera.x, self.y - camera.y)


class BuffetExit:
    image = None

    def __init__(self, x, y):
        self.x = x
        self.y = y
        if BuffetExit.image is None:
            BuffetExit.image = load_image("assets/buildings/buffet_exit.png")

    def update(self):
        pass

    def draw(self):
        self.image.draw(self.x - camera.x, self.y - camera.y)


# 상인 공통: 균일 4프레임 64x64 아이들 시트 (목장·뷔페 공용)
MERCHANT_IDLE_FRAMES = (
    (0, 0, 64, 64),
    (64, 0, 64, 64),
    (128, 0, 64, 64),
    (192, 0, 64, 64),
)
MERCHANT_IDLE_FRAME_DURATION = 0.25


class RanchMerchant:
    image = None

    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.frame = 0
        self.frame_timer = 0.0
        self.last_update_time = get_time()
        if RanchMerchant.image is None:
            RanchMerchant.image = load_image("assets/npc/ranch_shopkeeper.png")
        self.image = RanchMerchant.image

    def update(self):
        current_time = get_time()
        delta_time = max(0.0, current_time - self.last_update_time)
        self.last_update_time = current_time
        self.frame_timer += delta_time
        while self.frame_timer >= MERCHANT_IDLE_FRAME_DURATION:
            self.frame = (self.frame + 1) % len(MERCHANT_IDLE_FRAMES)
            self.frame_timer -= MERCHANT_IDLE_FRAME_DURATION

    def draw(self):
        # 원본 해상도 시트는 렌더링 단계에서만 화면 크기로 축소 (파일은 원본 유지)
        draw_character_frame(
            self.image, self.frame, self.x - camera.x, self.y - camera.y
        )


class BuffetShopkeeper:
    image = None

    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.frame = 0
        self.frame_timer = 0.0
        self.last_update_time = get_time()
        if BuffetShopkeeper.image is None:
            BuffetShopkeeper.image = load_image("assets/npc/buffet_shopkeeper.png")
        self.image = BuffetShopkeeper.image

    def update(self):
        current_time = get_time()
        delta_time = max(0.0, current_time - self.last_update_time)
        self.last_update_time = current_time
        self.frame_timer += delta_time
        while self.frame_timer >= MERCHANT_IDLE_FRAME_DURATION:
            self.frame = (self.frame + 1) % len(MERCHANT_IDLE_FRAMES)
            self.frame_timer -= MERCHANT_IDLE_FRAME_DURATION

    def draw(self):
        # 원본 해상도 시트는 렌더링 단계에서만 화면 크기로 축소 (파일은 원본 유지)
        draw_character_frame(
            self.image, self.frame, self.x - camera.x, self.y - camera.y
        )


# buffet_chef.png: 균일 4프레임 아이들 시트 (상인과 동일 레이아웃)
class BuffetChef:
    image = None

    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.frame = 0
        self.frame_timer = 0.0
        self.last_update_time = get_time()
        if BuffetChef.image is None:
            BuffetChef.image = load_image("assets/npc/buffet_chef.png")
        self.image = BuffetChef.image

    def update(self):
        current_time = get_time()
        delta_time = max(0.0, current_time - self.last_update_time)
        self.last_update_time = current_time
        self.frame_timer += delta_time
        while self.frame_timer >= MERCHANT_IDLE_FRAME_DURATION:
            self.frame = (self.frame + 1) % len(MERCHANT_IDLE_FRAMES)
            self.frame_timer -= MERCHANT_IDLE_FRAME_DURATION

    def draw(self):
        # 원본 해상도 시트는 렌더링 단계에서만 화면 크기로 축소 (파일은 원본 유지)
        draw_character_frame(
            self.image, self.frame, self.x - camera.x, self.y - camera.y
        )



class KitchenDishes:
    """주방 요리 공간: 제작 성공분을 아이콘+수량으로 진열 (뷔페_PRD 3.3).

    진열 순서는 `game_state.RECIPES` 순서(=재료 티어 순)를 따른다.
    위치는 요리사(좌측 x=350) 오른쪽에 한 줄로 배치한다.
    """

    SPOTS = ((420, 650), (500, 650), (580, 650), (660, 650), (740, 650))
    ICON_SIZE = 48

    count_font = None

    def __init__(self):
        if KitchenDishes.count_font is None:
            KitchenDishes.count_font = load_ui_font(16)

    def update(self):
        pass

    def draw(self):
        import shop

        for (name, _), (x, y) in zip(game_state.RECIPES, self.SPOTS):
            count = game_state.cooked_items.get(name, 0)
            if count <= 0:
                continue
            shop.draw_item_icon(
                name,
                x - camera.x,
                y - camera.y,
                size=self.ICON_SIZE,
                prefer_item=True,
            )
            KitchenDishes.count_font.draw(
                x - camera.x + 26,
                y - camera.y - 30,
                f"x {count}",
                (255, 224, 120),
            )


class DiningFurniture:
    """식사 공간: 구매한 식탁·의자를 맵에 배치 (뷔페_PRD 3.2).

    식탁당 의자 2개를 좌우에 붙인다 (식탁 구매 규칙상 항상 식탁이 먼저 확보된다).
    """

    TABLE_SPOTS = ((200, 350), (440, 350), (680, 350), (320, 210), (560, 210))
    CHAIR_OFFSET = 56
    MAX_TABLES = len(TABLE_SPOTS)
    MAX_CHAIRS = MAX_TABLES * 2

    table_image = None
    chair_image = None
    dispenser_image = None
    flower_small_image = None
    flower_large_image = None

    def __init__(self):
        if DiningFurniture.table_image is None:
            DiningFurniture.table_image = load_image(
                "assets/buildings/buffet_table.png"
            )
        if DiningFurniture.chair_image is None:
            DiningFurniture.chair_image = load_image(
                "assets/buildings/buffet_chair.png"
            )
        if DiningFurniture.dispenser_image is None:
            DiningFurniture.dispenser_image = load_image(
                "assets/buildings/buffet_dispenser.png"
            )
        if DiningFurniture.flower_small_image is None:
            DiningFurniture.flower_small_image = load_image(
                "assets/item/flower_pot_small.png"
            )
        if DiningFurniture.flower_large_image is None:
            DiningFurniture.flower_large_image = load_image(
                "assets/item/flower_pot_large.png"
            )

    def update(self):
        pass

    def draw(self):
        facilities = game_state.buffet_facilities
        tables = min(facilities.get("table", 0), self.MAX_TABLES)
        chairs = min(facilities.get("chair", 0), self.MAX_CHAIRS)
        for index in range(tables):
            tx, ty = self.TABLE_SPOTS[index]
            DiningFurniture.table_image.draw(tx - camera.x, ty - camera.y)
        for chair_index in range(chairs):
            table_index = chair_index // 2
            tx, ty = self.TABLE_SPOTS[table_index]
            side = -1 if chair_index % 2 == 0 else 1
            DiningFurniture.chair_image.draw(
                tx + side * self.CHAIR_OFFSET - camera.x,
                ty - camera.y,
            )
        # 음료 디스펜서 —뷔페 곳곳 (최대 4)
        for index in range(
            min(facilities.get("dispenser", 0), len(buffet.DISPENSER_SPOTS))
        ):
            dx, dy = buffet.DISPENSER_SPOTS[index]
            DiningFurniture.dispenser_image.draw(
                dx - camera.x, dy - camera.y, 48, 64
            )
        # 큰 화분 — 벽 라인 (최대 10)
        for index in range(
            min(facilities.get("flower_large", 0), len(buffet.WALL_POT_SPOTS))
        ):
            px, py = buffet.WALL_POT_SPOTS[index]
            DiningFurniture.flower_large_image.draw(
                px - camera.x, py - camera.y, 44, 86
            )
        # 작은 꽃화분 — 식탁 위 (식탁 수만큼)
        for index in range(min(facilities.get("flower_small", 0), tables)):
            tx, ty = self.TABLE_SPOTS[index]
            DiningFurniture.flower_small_image.draw(
                tx - camera.x, ty + 6 - camera.y, 26, 42
            )


# 기본 맵 뷔페 건물 근처 장식 (decor1개당 1개, 최대 10 — 장식 효과 재설계)
class BuffetDecor:
    """기본 맵에서 장식품 구매 수만큼 뷔페 건물 좌우에 설치해 표시한다."""

    # 뷔페 건물(center x=1120, 하단 y=198) 좌우 배치 — 쌍으로 자라도록 배열
    SPOTS = (
        (1005, 210), (1235, 210),
        (1005, 250), (1235, 250),
        (985, 230), (1255, 230),
        (1005, 290), (1235, 290),
        (985, 270), (1255, 270),
    )
    image = None

    def __init__(self):
        if BuffetDecor.image is None:
            BuffetDecor.image = load_image("assets/item/decor_plant.png")

    def update(self):
        pass

    def draw(self):
        count = min(
            game_state.buffet_facilities.get("decor", 0),
            game_state.DECOR_MAX,
            len(self.SPOTS),
        )
        for index in range(count):
            x, y = self.SPOTS[index]
            BuffetDecor.image.draw(x - camera.x, y - camera.y)


# 교배 전문가 (breeder_idle.png 균일 4프레임 64x64 — 보유 시에만 표시)
class Breeder:
    image = None

    def __init__(self, animal, x, y):
        self.animal = animal
        self.x = x
        self.y = y
        self.frame = 0
        self.frame_timer = 0.0
        self.last_update_time = get_time()
        if Breeder.image is None:
            Breeder.image = load_image("assets/npc/breeder_idle.png")
        self.image = Breeder.image

    def update(self):
        if not game_state.breeders.get(self.animal):
            return
        current_time = get_time()
        delta_time = max(0.0, current_time - self.last_update_time)
        self.last_update_time = current_time
        self.frame_timer += delta_time
        while self.frame_timer >= 0.25:
            self.frame = (self.frame + 1) % 4
            self.frame_timer -= 0.25

    def draw(self):
        if not game_state.breeders.get(self.animal):
            return
        self.image.clip_composite_draw(
            self.frame * 64,
            0,
            64,
            64,
            0,
            "",
            self.x - camera.x,
            self.y - camera.y,
            64,
            64,
        )


# farm_merchant_idle.png 4프레임 아이들 시트 (left, bottom, width, height)
FARM_MERCHANT_FRAMES = (
    (0, 0, 161, 230),
    (169, 0, 156, 230),
    (331, 0, 154, 230),
    (493, 0, 156, 230),
)
FARM_MERCHANT_FRAME_DURATION = 0.25
FARM_MERCHANT_DRAW_HEIGHT = 90


class FarmMerchant:
    image = None

    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.frame = 0
        self.frame_timer = 0.0
        self.last_update_time = get_time()
        if FarmMerchant.image is None:
            FarmMerchant.image = load_image("assets/npc/farm_merchant_idle.png")
        self.image = FarmMerchant.image

    def update(self):
        current_time = get_time()
        delta_time = max(0.0, current_time - self.last_update_time)
        self.last_update_time = current_time
        self.frame_timer += delta_time
        while self.frame_timer >= FARM_MERCHANT_FRAME_DURATION:
            self.frame = (self.frame + 1) % len(FARM_MERCHANT_FRAMES)
            self.frame_timer -= FARM_MERCHANT_FRAME_DURATION

    def draw(self):
        left, bottom, width, height = FARM_MERCHANT_FRAMES[self.frame]
        self.image.clip_composite_draw(
            left,
            bottom,
            width,
            height,
            0,
            "",
            self.x - camera.x,
            self.y - camera.y,
            width * FARM_MERCHANT_DRAW_HEIGHT / height,
            FARM_MERCHANT_DRAW_HEIGHT,
        )

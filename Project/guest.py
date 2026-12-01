# 손님 시스템 (손님_PRD.md 7단계)
# g1: 외곽 단방향 유입·뷔페 앞 1회 입장 판정·내부 대기줄·인내 퇴장과 기본 맵 소환
# g2: 계산대 위쪽 Space 입장 처리와 요리 선택(재고 감소)
import math
import random

from pico2d import get_time, load_font, load_image

import auto_npc
import camera
import game_state
import goal_toast
import shop
import sfx
import props
from props import DiningFurniture

# --- 상수 (손님_PRD 4. 데이터 구조) ---
EXT_MAX = 5  # 기본 맵 외곽 최대 인원
QUEUE_MAX = 5  # 계산대 앞 대기줄 최대
EXT_SPAWN_SECONDS = 8.0  # 외곽 생성 주기
ENTRY_BASE_CHANCE = 0.30  # 기본 입장 확률 (g5에서 장식 가산)
ENTRY_ZONE = (1060, 1180)  # 뷔페 앞 구역 (건물 x=1120) — 구역 안에서만 판정, y 조건 없음
ENTRY_ROLL_SECONDS = 0.5  # 구역 내 입장 판정 간격 (재시도)
QUEUE_PATIENCE_SECONDS = 30.0  # 입장 대기 인내 — 만료 시 실망 퇴장
ORDER_WAIT_SECONDS = 10.0  # 재고 0 주문 대기 (g2)
EAT_BASE_SECONDS = 6.0  # 식사 시간 — g5에서 식탁 효과로 단축
REFILL_SECONDS = 1.0  # 추가 주문 리필 공백 (기존 음식 제거 → 1초 → 새 음식)
ENTRY_SPOT = (240, 545)  # 계산대 위쪽 (g2부터 사용)
PAY_SPOT = (240, 490)  # 계산대 아래쪽 (g4부터 사용)
QUEUE_SPOTS = (  # 계산대 앞 대기줄 (y 560 — 계산대 위쪽)
    (340, 560), (380, 560), (420, 560), (460, 560), (500, 560),
)
PAY_QUEUE_SPOTS = (  # g4부터 사용
    (320, 480), (360, 480), (400, 480), (440, 480), (480, 480),
)
EXIT_DOOR = (440, 40)
BUFFET_DOOR = (1120, 150)  # 기본 맵 뷔페 위치(도로 위) — 퇴장 소환 지점
EXT_Y_RANGE = (125, 175)  # 기본 맵 도로 위 (하단 손님 발이 길 위에 오도록)
ANIM_FRAME_SECONDS = 0.15
STAFF_POSITIONS = {"greeter": ENTRY_SPOT, "cashier": PAY_SPOT}  # SPACE 힌트 위치
# 상점 아이콘(item_image)과 동일한 시트를 쓰도록 통일해 판매물과 실물을 매칭한다
STAFF_IMAGES = {
    "greeter": "assets/npc/buffet_shopkeeper.png",   # 입장 담당 (계산대 위쪽)
    "cashier": "assets/npc/mine_merchant_idle.png",  # 결제 담당 (계산대 아래쪽)
}
# 머리 위 역할 라벨: 입장(ADMIT)은 빨강, 결제(PAY)는 파랑
STAFF_LABELS = {
    "greeter": ("ADMIT", (240, 96, 76)),
    "cashier": ("PAY", (96, 132, 222)),
}
STAFF_FRAME_SECONDS = 0.25
# 손님/직원 렌더는 props.draw_character_frame이 원본 시트를 화면 크기로 축소해 그린다

ext_guests = []  # 기본 맵 외곽 손님
guests = []  # 뷔페 내부 손님
_last_tick = 0.0
_ext_spawn_elapsed = 0.0
_pay_seq = 0  # 결제줄 입장 순서
staff_elapsed = {"greeter": 0.0, "cashier": 0.0}  # 직원 자동 처리 경과 (비저장)


def _next_pay_seq():
    global _pay_seq
    _pay_seq += 1
    return _pay_seq


def _chair_count():
    return min(
        game_state.buffet_facilities.get("chair", 0),
        DiningFurniture.MAX_CHAIRS,
    )


def _table_count():
    return min(
        game_state.buffet_facilities.get("table", 0),
        DiningFurniture.MAX_TABLES,
    )


def _decor_count():
    return max(0, game_state.buffet_facilities.get("decor", 0))


def _dispenser_count():
    """음료 디스펜서 (최대 4 — 추가 식사 확률)."""
    return min(max(0, game_state.buffet_facilities.get("dispenser", 0)), 4)


def _flower_small_count():
    """작은 꽃화분 — 식탁 수만큼 (식사 속도)."""
    return min(
        max(0, game_state.buffet_facilities.get("flower_small", 0)),
        _table_count(),
    )


def _flower_large_count():
    """큰 화분 — 최대 10 (결제 금액)."""
    return min(max(0, game_state.buffet_facilities.get("flower_large", 0)), 10)


def _seat_count():
    """착석 한도 — 의자 수(최대 10), 식탁당 2석 (손님_PRD 3.5)."""
    return min(_chair_count(), _table_count() * 2)


def _eat_seconds():
    """식사 시간 — 작은 꽃화분 +1마다 ×0.9, 최소 2초 (식탁 효과는 제거)."""
    return max(2.0, EAT_BASE_SECONDS * (0.9 ** _flower_small_count()))


def _entry_chance():
    """입장 확률 — 장식 +1마다 +4%, 상한 90% (최대 10개 → 70%)."""
    return min(0.90, ENTRY_BASE_CHANCE + 0.04 * _decor_count())


def _max_orders():
    """총 주문 횟수 — 기본 1~3, 음료 디스펜서당 추가 식사 확률 +10% (최대 5)."""
    orders = 1 + random.randint(0, 2)
    for _ in range(_dispenser_count()):
        if random.random() < 0.10:
            orders += 1
    return min(5, orders)


def _pay_total(bills):
    """결제 금액 — Σ판매가 × (1 + 0.2 × 큰 화분), 버림 (장식 효과는 제거)."""
    raw = sum(game_state.DISH_PRICES.get(name, 0) for name in bills)
    return int(raw * (1 + 0.20 * _flower_large_count()))


def _ext_max():
    """기본 맵 외곽 최대 인원 — 장식 +1마다 +1 (최대 10개 → 15)."""
    return EXT_MAX + _decor_count()


def _seat_position(index):
    """좌석 k → 식탁 k//2, 좌우 (tx ± 56, ty) (DiningFurniture 배치 규칙)."""
    tx, ty = DiningFurniture.TABLE_SPOTS[index // 2]
    side = -1 if index % 2 == 0 else 1
    return (tx + side * DiningFurniture.CHAIR_OFFSET, ty)


def _free_seat():
    occupied = {
        g["seat"] for g in guests if g.get("seat") is not None
    }
    for index in range(_seat_count()):
        if index not in occupied:
            return index
    return None


def _assign_pay_spots():
    members = sorted(
        (g for g in guests if g["state"] in ("TO_PAY", "PAY_READY")),
        key=lambda g: g.get("pay_seq", 0),
    )
    for index, guest in enumerate(members):
        slot = min(index, len(PAY_QUEUE_SPOTS) - 1)
        guest["target"] = PAY_QUEUE_SPOTS[slot]


def _spawn_ext(x, y, direction, appearance=None):
    ext_guests.append(
        {
            "x": x,
            "y": y,
            "dir": direction,
            "appearance": appearance or random.randint(1, 5),
            "facing": "left" if direction < 0 else "right",
            "frame": 0,
            "frame_timer": 0.0,
            "next_roll": 0.0,
        }
    )


def _try_spawn_exterior():
    """좌우 끝 중 하나에서 단방향으로 생성 (손님_PRD 3.2)."""
    if len(ext_guests) >= _ext_max():
        return
    if random.randrange(2):
        _spawn_ext(0, random.uniform(*EXT_Y_RANGE), 1)
    else:
        _spawn_ext(
            camera.DEFAULT_WORLD_WIDTH, random.uniform(*EXT_Y_RANGE), -1
        )


def _queue_count():
    return sum(1 for g in guests if g["state"] == "QUEUE")


def _arrived_queue_guests():
    """계산대 앞 대기 슬롯에 도착한 손님 — 도착 전에는 입장·힌트 비활성."""
    result = []
    for g in guests:
        if g["state"] != "QUEUE":
            continue
        tx, ty = g["target"]
        if abs(g["x"] - tx) <= 8 and abs(g["y"] - ty) <= 8:
            result.append(g)
    return result


def _enter_from_exterior(appearance=1):
    """외곽 손님 입장 성공 → 같은 외관으로 입구 앞 대기줄에 소환."""
    guests.append(
        {
            "state": "QUEUE",
            "appearance": appearance,
            "x": EXIT_DOOR[0],
            "y": EXIT_DOOR[1],
            "target": QUEUE_SPOTS[0],
            "facing": "right",
            "moving": False,
            "frame": 0,
            "frame_timer": 0.0,
            "since": get_time(),
        }
    )


def _update_exterior(now, dt):
    global _ext_spawn_elapsed

    _ext_spawn_elapsed += dt
    if _ext_spawn_elapsed >= EXT_SPAWN_SECONDS:
        _ext_spawn_elapsed = 0.0
        _try_spawn_exterior()
    speed = auto_npc.speed()
    for guest in list(ext_guests):
        guest["x"] += guest["dir"] * speed * dt
        guest["frame_timer"] += dt
        while guest["frame_timer"] >= ANIM_FRAME_SECONDS:
            guest["frame"] = (guest["frame"] + 1) % 4
            guest["frame_timer"] -= ANIM_FRAME_SECONDS
        x = guest["x"]
        if x < -32 or x > camera.DEFAULT_WORLD_WIDTH + 32:
            ext_guests.remove(guest)
            continue
        zone_x0, zone_x1 = ENTRY_ZONE
        if not (zone_x0 <= x <= zone_x1):
            continue
        # 뷔페 앞 구역에서만 판정 — 0.5초 간격으로 재시도 (y 조건 없음, x 구역만)
        if now < guest.get("next_roll", 0.0):
            continue
        guest["next_roll"] = now + ENTRY_ROLL_SECONDS
        if _queue_count() >= QUEUE_MAX:
            continue  # 대기줄 가득 → 이번만 건너뛰고 다음 간격에 재시도
        if random.random() < _entry_chance():
            _enter_from_exterior(guest.get("appearance", 1))
            ext_guests.remove(guest)


def _assign_queue_spots():
    members = [g for g in guests if g["state"] == "QUEUE"]
    for index, guest in enumerate(members[:QUEUE_MAX]):
        guest["target"] = QUEUE_SPOTS[index]


def _move_toward(guest, dt):
    """target으로 이동, 도달하면 True."""
    target = guest.get("target")
    if target is None:
        return False
    dx = target[0] - guest["x"]
    dy = target[1] - guest["y"]
    distance = math.hypot(dx, dy)
    step = auto_npc.speed() * dt
    if distance <= step:
        guest["x"], guest["y"] = target
        guest["moving"] = False
        return True
    guest["x"] += dx / distance * step
    guest["y"] += dy / distance * step
    guest["facing"] = "left" if dx < 0 else "right"
    guest["moving"] = True
    return False


def _return_to_world(guest):
    """입구 도달 — 기본 맵 뷔페 위치에 소환(랜덤 방향) 후 제거 (손님_PRD 3.1/결정 사항)."""
    guests.remove(guest)
    _spawn_ext(
        BUFFET_DOOR[0],
        BUFFET_DOOR[1] + random.uniform(-20, 20),
        random.choice((-1, 1)),
        guest.get("appearance", 1),
    )


def _admitted_count():
    """입장 대기줄·퇴장 중을 제외한 내부 손님 수 (최대 인원 판정 기준)."""
    return sum(
        1
        for g in guests
        if g["state"] not in ("QUEUE", "LEAVE", "EXITING")
    )


def _try_admit():
    """대기 손님 1명 입장 — Space와 입장 직원이 공용 (손님_PRD 3.3/3.10)."""
    arrived = _arrived_queue_guests()
    if not arrived:
        return False  # 계산대 앞 도착 손님부터 입장 허용 (도착 전 비활성)
    if _admitted_count() >= _seat_count():
        return False  # 결제 대기 + 식사(주문) 중 최대치 = 의자 수 (손님_PRD 3.3)
    member = arrived[0]
    if sum(game_state.cooked_items.values()) <= 0:
        # 음식이 없으면 입장 즉시 퇴장 — 자리 잡지 않고 그냥 감 (LEAVE는 인원 미포함)
        member["state"] = "LEAVE"
        member["target"] = EXIT_DOOR
        member["since"] = get_time()
        member["bills"] = []
        member["orders_done"] = 0
        return True
    member["state"] = "TO_ORDER"
    member["target"] = ENTRY_SPOT
    member["since"] = get_time()
    # 총 주문 횟수 확정 (손님_PRD 3.6 — 의자 효과 포함)
    member["orders_done"] = 0
    member["max_orders"] = _max_orders()
    member["bills"] = []
    return True


def _try_pay():
    """결제줄 앞 손님 계산 — Space와 결제 직원이 공용 (손님_PRD 3.7/3.10)."""
    ready = [g for g in guests if g["state"] == "PAY_READY"]
    if not ready:
        return False
    target = min(ready, key=lambda g: g.get("pay_seq", 0))
    pay = _pay_total(target["bills"])
    game_state.money += pay
    game_state.stats["income"] += pay
    for dish in target["bills"]:
        game_state.dish_sales[dish] = game_state.dish_sales.get(dish, 0) + 1
    if pay > 0:
        goal_toast.notify_gold()
    for dish in dict.fromkeys(target["bills"]):  # 중복 제거·순서 유지
        goal_toast.notify_dish(dish)
    sfx.play("coins")  # 결제 매출 (수동 Space·자동 직원 공용)
    target["state"] = "EXITING"
    target["target"] = EXIT_DOOR
    target["since"] = get_time()
    return True


def handle_space(player):
    """계산대 `Space` 상호작용 — 위쪽=입장, 아래쪽=결제.

    위치 필터(x/y 범위·이동 잠금)는 main.py의 뷔페 Space 분기가 수행한다.
    """
    if player.y >= 524:  # 계산대 위쪽 — 입장 처리 (Space 1회 = 1명)
        return _try_admit()
    # 계산대 아래쪽 — 결제 처리 (손님_PRD 3.7)
    return _try_pay()


def _staff_interval(kind):
    """직원 자동 처리 주기 — 업그레이드당 10초 감소, 6레벨에서 1초 (손님_PRD 3.10)."""
    level = game_state.buffet_staff.get(f"{kind}_level", 0)
    return max(
        1.0,
        game_state.STAFF_BASE_INTERVAL
        - game_state.STAFF_UPGRADE_STEP * level,
    )


def _update_staff(dt):
    """고용된 직원이 주기마다 자동 처리 (PRD 8단계 — 1분에 1회)."""
    for kind, action in (("greeter", _try_admit), ("cashier", _try_pay)):
        if not game_state.buffet_staff.get(kind):
            continue
        staff_elapsed[kind] += dt
        if staff_elapsed[kind] >= _staff_interval(kind):
            staff_elapsed[kind] = 0.0
            action()


def _finish_to_pay(guest, now):
    """식사 종료 — 좌석 해제 후 결제줄로 전이."""
    guest["dish"] = None
    guest["seat"] = None
    guest["pay_seq"] = _next_pay_seq()
    guest["state"] = "TO_PAY"
    guest["since"] = now


def _update_interior(guest, now, dt):
    state = guest["state"]
    if state == "QUEUE":
        if now - guest["since"] >= QUEUE_PATIENCE_SECONDS:
            guest["state"] = "LEAVE"
            guest["target"] = EXIT_DOOR
            guest["since"] = now
            return
        _move_toward(guest, dt)
    elif state == "LEAVE" or state == "EXITING":
        if _move_toward(guest, dt):
            _return_to_world(guest)
    elif state == "TO_ORDER":
        # 계산대로 이동 → 도달 시 주문 시작
        if _move_toward(guest, dt):
            guest["state"] = "ORDERING"
            guest["since"] = now
    elif state == "ORDERING":
        # 재고 있는 요리 중 1개 선택·감소 (손님_PRD 3.4)
        available = [
            name
            for name, _ in game_state.RECIPES
            if game_state.cooked_items.get(name, 0) > 0
        ]
        if available:
            guest["dish"] = random.choice(available)
            game_state.cooked_items[guest["dish"]] -= 1
            guest.setdefault("bills", []).append(guest["dish"])
            guest["orders_done"] = guest.get("orders_done", 0) + 1
            guest["state"] = "WAIT_SEAT"
            guest["since"] = now
        elif now - guest["since"] >= ORDER_WAIT_SECONDS:
            guest["state"] = "LEAVE"  # 실망 퇴장
            guest["target"] = EXIT_DOOR
            guest["since"] = now
    elif state == "WAIT_SEAT":
        # 빈 좌석 발생 시 배정 (만석이면 계속 대기 — 손님_PRD 3.5)
        seat = _free_seat()
        if seat is not None:
            guest["seat"] = seat
            guest["target"] = _seat_position(seat)
            guest["state"] = "TO_TABLE"
            guest["since"] = now
    elif state == "TO_TABLE":
        if _move_toward(guest, dt):
            guest["facing"] = "right" if guest["seat"] % 2 == 0 else "left"
            guest["state"] = "EATING"
            guest["since"] = now
    elif state == "EATING":
        if guest.get("dish") is None:
            # 리필 공백(1초) 종료 → 새 음식 소환 (손님_PRD 3.6)
            if now - guest["since"] >= REFILL_SECONDS:
                available = [
                    name
                    for name, _ in game_state.RECIPES
                    if game_state.cooked_items.get(name, 0) > 0
                ]
                if available:
                    dish = random.choice(available)
                    game_state.cooked_items[dish] -= 1
                    guest.setdefault("bills", []).append(dish)
                    guest["dish"] = dish
                    guest["orders_done"] += 1
                    guest["since"] = now  # 새 접시 식사 시작
                else:
                    _finish_to_pay(guest, now)  # 리필 중 재고 소진 → 결제줄
            return
        if now - guest["since"] >= _eat_seconds():
            # 추가 주문이 남으면 기존 음식 제거 → 1초 빈 공간 → 새 음식
            if guest.get("orders_done", 1) < guest.get("max_orders", 1):
                guest["dish"] = None
                guest["since"] = now
                return
            _finish_to_pay(guest, now)
    elif state == "TO_PAY":
        if _move_toward(guest, dt):
            guest["state"] = "PAY_READY"
            guest["since"] = now
    # g4에서 PAY_READY 결제 처리가 추가된다


def _animate(guest, dt):
    if guest["moving"]:
        guest["frame_timer"] += dt
        while guest["frame_timer"] >= ANIM_FRAME_SECONDS:
            guest["frame"] = (guest["frame"] + 1) % 4
            guest["frame_timer"] -= ANIM_FRAME_SECONDS
    else:
        guest["frame"] = 0


def update():
    """장면과 무관하게 항상 진행 (auto_npc 패턴)."""
    global _last_tick

    now = get_time()
    dt = 0.0 if _last_tick == 0.0 else max(0.0, now - _last_tick)
    _last_tick = now
    _update_exterior(now, dt)
    _assign_queue_spots()
    _assign_pay_spots()
    _update_staff(dt)
    for guest in list(guests):
        _update_interior(guest, now, dt)
        if guest in guests:  # 퇴장으로 제거된 경우 애니메이션 생략
            _animate(guest, dt)


def clear():
    """로드 후 초기화 (손님_PRD 3.11)."""
    ext_guests.clear()
    guests.clear()
    staff_elapsed["greeter"] = 0.0
    staff_elapsed["cashier"] = 0.0


class GuestLayer:
    """손님 렌더 레이어 (scene: "ext"=기본 맵 / "interior"=뷔페 내부)."""

    images = {}
    font = None
    staff_images = {}

    @classmethod
    def image_for(cls, appearance):
        appearance = min(5, max(1, int(appearance)))
        if appearance not in cls.images:
            cls.images[appearance] = load_image(
                f"assets/npc/guest_{appearance}.png"
            )
        return cls.images[appearance]

    def __init__(self, scene):
        self.scene = scene
        if GuestLayer.font is None:
            GuestLayer.font = load_font(
                r"C:\Windows\Fonts\consolab.ttf", 14
            )

    def update(self):
        pass

    def draw(self):
        members = ext_guests if self.scene == "ext" else guests
        for guest in members:
            flip = "h" if guest["facing"] == "left" else ""
            sx = guest["x"] - camera.x
            sy = guest["y"] - camera.y
            image = self.image_for(guest.get("appearance", 1))
            # 원본 해상도 손님 시트는 렌더링 단계에서만 축소
            props.draw_character_frame(
                image,
                guest["frame"],
                sx,
                sy,
                flip=flip,
            )
            if guest.get("state") == "PAY_READY":
                # 결제 대기 표시 (손님_PRD g6)
                GuestLayer.font.draw(
                    int(sx) - 4, int(sy) + 52, "$", (255, 224, 120)
                )
            elif guest.get("state") == "QUEUE":
                # 남은 대기시간(초) 표시 (손님_PRD 3.3)
                remain = QUEUE_PATIENCE_SECONDS - (
                    get_time() - guest["since"]
                )
                text = str(int(remain + 0.999)) if remain > 0 else "0"
                color = (
                    (255, 120, 120) if remain < 10 else (235, 235, 235)
                )
                GuestLayer.font.draw(
                    int(sx) - 6, int(sy) + 52, text, color
                )
            if guest.get("state") == "EATING" and guest.get("dish"):
                # 식탁 위 작은 음식 — 리필 공백(1초) 중에는 미표시 (손님_PRD 3.6)
                seat = guest.get("seat")
                if seat is not None:
                    tx, ty = DiningFurniture.TABLE_SPOTS[seat // 2]
                    side = -1 if seat % 2 == 0 else 1
                    shop.draw_item_icon(
                        guest["dish"],
                        tx + side * 14 - camera.x,
                        ty - camera.y,
                        size=24,
                        prefer_item=True,
                    )
        if self.scene == "interior":
            self._draw_staff()
            self._draw_hints()

    def _draw_staff(self):
        """고용된 직원 표시 (손님_PRD 3.10)."""
        for kind, (x, y) in STAFF_POSITIONS.items():
            if not game_state.buffet_staff.get(kind):
                continue
            image = GuestLayer.staff_images.get(kind)
            if image is None:
                image = load_image(STAFF_IMAGES[kind])
                GuestLayer.staff_images[kind] = image
            frame = int(get_time() / STAFF_FRAME_SECONDS) % 4
            sx, sy = x - camera.x, y - camera.y
            props.draw_character_frame(image, frame, sx, sy)
            label, color = STAFF_LABELS[kind]
            # SPACE 힌트(y+48)와 겹치지 않도록 라벨을 그 위에 표시
            GuestLayer.font.draw(
                int(sx - len(label) * 4),
                int(sy) + 72,
                label,
                color,
            )

    def _draw_hints(self):
        """실행 가능한 상호작용 지점 힌트 (손님_PRD g6). 바닥과 겹치지 않는 노란색."""
        if _arrived_queue_guests():  # 계산대 앞 도착 손님부터 표시
            x, y = ENTRY_SPOT
            GuestLayer.font.draw(
                int(x - camera.x) - 16,
                int(y - camera.y) + 48,
                "SPACE",
                (255, 224, 120),
            )
        if any(g["state"] == "PAY_READY" for g in guests):
            x, y = PAY_SPOT
            GuestLayer.font.draw(
                int(x - camera.x) - 16,
                int(y - camera.y) + 48,
                "SPACE",
                (255, 224, 120),
            )

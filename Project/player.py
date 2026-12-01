from pico2d import get_time, load_image
from sdl2 import (
    SDL_KEYDOWN,
    SDL_KEYUP,
    SDLK_a,
    SDLK_d,
    SDLK_DOWN,
    SDLK_LEFT,
    SDLK_p,
    SDLK_RIGHT,
    SDLK_s,
    SDLK_UP,
    SDLK_w,
)
from transitions import Machine
import camera
import game_state
import sfx

SPRITE_FRAME_SIZE = 108
WALK_FRAME_COUNT = 8
MINING_FRAME_COUNT = 9
FARM_WORK_FRAME_COUNT = 9
# 기본 맵 도로 밴드 (world_background 모래길 실측, bottom-origin 월드 y 87~198)
# 발이 길 위에 오도록 중심만 이 범위로 제한한다 (탑뷰 씬은 제외)
WORLD_PATH_Y = 170
WORLD_PATH_Y_MIN = 135
WORLD_PATH_Y_MAX = 190
PLAYER_SCALE = 1.5
SPRITE_DRAW_WIDTH = round(56 * PLAYER_SCALE)
SPRITE_DRAW_HEIGHT = round(64 * PLAYER_SCALE)
PLAYER_DRAW_Y_OFFSET = (SPRITE_DRAW_HEIGHT - 64) // 2
PLAYER_HEIGHT_METERS = SPRITE_DRAW_HEIGHT * camera.METERS_PER_PIXEL
WALK_SPEED_KMH = 10
SPRITE_TRAVEL_METERS = 1.2
RUN_FRAME_COUNT = 4
WALK_SPEED_METERS_PER_SECOND = WALK_SPEED_KMH / 3.6
WALK_SPEED_PIXELS_PER_SECOND = (
    WALK_SPEED_METERS_PER_SECOND * camera.PIXELS_PER_METER
)
FAST_SPEED_MULTIPLIER = 10  # P 키 가속 모드 배수
RUN_FRAME_DURATION_SECONDS = (
    SPRITE_TRAVEL_METERS
    / WALK_SPEED_METERS_PER_SECOND
    / RUN_FRAME_COUNT
)
IDLE_FRAME_DURATION_SECONDS = 0.12
MINING_DURATION_SECONDS = 1.0
MINING_FRAME_DURATION_SECONDS = MINING_DURATION_SECONDS / MINING_FRAME_COUNT


class Player:
    idle_image = None
    run_image = None
    mining_image = None
    farm_work_images = {}

    def __init__(self):
        self.x = 64
        self.y = WORLD_PATH_Y
        self.speed = WALK_SPEED_PIXELS_PER_SECOND * (
            FAST_SPEED_MULTIPLIER if game_state.fast_mode else 1
        )
        self.frame = 0
        self.frame_timer = 0.0
        self.last_update_time = get_time()
        self.direction = "right"
        self.pressed_keys = set()
        self.movement_locked = False
        self.top_view = False
        if Player.idle_image is None:
            Player.idle_image = load_image("assets/player/player_idle_right.png")
        if Player.run_image is None:
            Player.run_image = load_image("assets/player/player_walk_right.png")
        if Player.mining_image is None:
            Player.mining_image = load_image(
                "assets/player/player_mining_right.png"
            )
        self.idle_image = Player.idle_image
        self.run_image = Player.run_image
        self.mining_image = Player.mining_image
        self.mining_frame_width = self.mining_image.w // MINING_FRAME_COUNT
        self.mining = False
        self.mining_frame = 0
        self.mining_frame_timer = 0.0
        self.farm_work = False
        self.farm_work_frame = 0
        self.farm_work_timer = 0.0
        self.farm_work_duration = 0.0
        self.farm_work_kind = "harvest"
        self.farm_work_frames = tuple(
            (index * SPRITE_FRAME_SIZE, SPRITE_FRAME_SIZE)
            for index in range(FARM_WORK_FRAME_COUNT)
        )
        self.farm_work_image_height = SPRITE_FRAME_SIZE
        self.machine = Machine(
            model=self,
            states=["IDLE", "RUN"],
            initial="IDLE",
            auto_transitions=False,
        )
        self.machine.add_transition("start_running", "IDLE", "RUN")
        self.machine.add_transition("stop_running", "RUN", "IDLE")

    def handle_event(self, event):
        if event.type == SDL_KEYDOWN and event.key == SDLK_p:
            self.toggle_fast_mode()
            return
        if self.movement_locked:
            self.pressed_keys.clear()
            self._update_state()
            return

        if event.type == SDL_KEYDOWN:
            if event.key in self._move_keys():
                self.pressed_keys.add(event.key)
        elif event.type == SDL_KEYUP:
            if event.key in self._move_keys():
                self.pressed_keys.discard(event.key)

        self._update_state()

    def _move_keys(self):
        keys = (SDLK_LEFT, SDLK_RIGHT, SDLK_a, SDLK_d)
        if self.top_view:
            keys += (SDLK_UP, SDLK_DOWN, SDLK_w, SDLK_s)
        return keys

    def _held(self, *keys):
        return any(key in self.pressed_keys for key in keys)

    def toggle_fast_mode(self):
        """P 키 — 이동 속도 10배 가속 모드 토글 (테스트·이동 편의)."""
        game_state.fast_mode = not game_state.fast_mode
        self.speed = WALK_SPEED_PIXELS_PER_SECOND * (
            FAST_SPEED_MULTIPLIER if game_state.fast_mode else 1
        )

    def start_mining(self):
        if self.mining:
            return
        self.mining = True
        sfx.play("pick")  # 스프라이트 표시 동안만 재생 (update에서 종료 시 stop)
        self.mining_frame = 0
        self.mining_frame_timer = 0.0
        self.pressed_keys.clear()
        self._update_state()

    def start_farm_work(self, duration, kind="harvest"):
        """농사 모션 시작. kind는 harvest, plant 또는 collect."""
        if self.farm_work or self.mining:
            return False
        self.farm_work_kind = kind if kind in ("harvest", "plant", "collect") else "harvest"
        if self.farm_work_kind not in Player.farm_work_images:
            Player.farm_work_images[self.farm_work_kind] = load_image(
                f"assets/player/player_{self.farm_work_kind}.png"
            )
        self.farm_work_image = Player.farm_work_images[self.farm_work_kind]
        self.farm_work = True
        self.farm_work_frame = 0
        self.farm_work_timer = 0.0
        self.farm_work_duration = duration
        self.pressed_keys.clear()
        self._update_state()
        return True

    def _update_state(self):
        is_running = bool(self.pressed_keys)
        if is_running and self.state == "IDLE":
            self.start_running()
        elif not is_running and self.state == "RUN":
            self.stop_running()

    def update(self):
        current_time = get_time()
        delta_time = max(0.0, current_time - self.last_update_time)
        self.last_update_time = current_time

        if self.movement_locked:
            self.pressed_keys.clear()
            self._update_state()

        # 기본 맵에서는 도로 밴드 안만 이동 (탑뷰 씬은 원래 좌표 유지)
        if not self.top_view:
            if self.y < WORLD_PATH_Y_MIN:
                self.y = WORLD_PATH_Y_MIN
            elif self.y > WORLD_PATH_Y_MAX:
                self.y = WORLD_PATH_Y_MAX

        if self.mining:
            self.mining_frame_timer += delta_time
            while (
                self.mining
                and self.mining_frame_timer >= MINING_FRAME_DURATION_SECONDS
            ):
                self.mining_frame += 1
                self.mining_frame_timer -= MINING_FRAME_DURATION_SECONDS
                if self.mining_frame >= MINING_FRAME_COUNT:
                    self.mining = False
                    self.mining_frame = 0
                    sfx.stop("pick")  # 애니메이션 종료와 함께 소리 중지
            return

        if self.farm_work:
            self.farm_work_timer += delta_time
            if self.farm_work_timer >= self.farm_work_duration:
                self.farm_work = False
                self.farm_work_timer = 0.0
                self.farm_work_frame = 0
            else:
                frame_duration = self.farm_work_duration / len(
                    self.farm_work_frames
                )
                self.farm_work_frame = min(
                    len(self.farm_work_frames) - 1,
                    int(self.farm_work_timer / frame_duration),
                )
            return

        if self.state == "RUN":
            sfx.play("footstep", cooldown=0.35)
            if self._held(SDLK_LEFT, SDLK_a):
                self.x = max(32, self.x - self.speed * delta_time)
                self.direction = "left"
            elif self._held(SDLK_RIGHT, SDLK_d):
                self.x = min(
                    camera.WORLD_WIDTH - 32, self.x + self.speed * delta_time
                )
                self.direction = "right"
            if self.top_view:
                if self._held(SDLK_UP, SDLK_w):
                    self.y = min(
                        camera.WORLD_HEIGHT - 32, self.y + self.speed * delta_time
                    )
                elif self._held(SDLK_DOWN, SDLK_s):
                    self.y = max(32, self.y - self.speed * delta_time)

        self.frame_timer += delta_time
        frame_duration = (
            RUN_FRAME_DURATION_SECONDS
            if self.state == "RUN"
            else IDLE_FRAME_DURATION_SECONDS
        )
        frame_count = WALK_FRAME_COUNT if self.state == "RUN" else 4
        while self.frame_timer >= frame_duration:
            self.frame = (self.frame + 1) % frame_count
            self.frame_timer -= frame_duration

    def set_movement_locked(self, locked):
        self.movement_locked = locked
        if locked:
            self.pressed_keys.clear()
            self._update_state()

    def draw(self):
        if self.farm_work:
            left, width = self.farm_work_frames[self.farm_work_frame]
            frame_height = self.farm_work_image_height
            draw_width = SPRITE_DRAW_HEIGHT * width / frame_height
            self.farm_work_image.clip_composite_draw(
                left,
                0,
                width,
                frame_height,
                0,
                "h" if self.direction == "left" else "",
                self.x - camera.x,
                self.y - camera.y + PLAYER_DRAW_Y_OFFSET,
                draw_width,
                SPRITE_DRAW_HEIGHT,
            )
            return

        if self.mining:
            # 채굴 스프라이트도 이동/대기와 같은 크기·같은 위치로 그린다 (셀 108 → 84×96)
            self.mining_image.clip_composite_draw(
                self.mining_frame * self.mining_frame_width,
                0,
                self.mining_frame_width,
                self.mining_image.h,
                0,
                "h" if self.direction == "left" else "",
                self.x - camera.x,
                self.y - camera.y,
                SPRITE_DRAW_WIDTH,
                SPRITE_DRAW_HEIGHT,
            )
            return

        image = self.run_image if self.state == "RUN" else self.idle_image
        frame_index = (
            self.frame % WALK_FRAME_COUNT if self.state == "RUN" else self.frame % 4
        )
        flip = "h" if self.direction == "left" else ""
        image.clip_composite_draw(
            frame_index * SPRITE_FRAME_SIZE,
            0,
            SPRITE_FRAME_SIZE,
            SPRITE_FRAME_SIZE,
            0,
            flip,
            self.x - camera.x,
            self.y - camera.y,
            SPRITE_DRAW_WIDTH,
            SPRITE_DRAW_HEIGHT,
        )

# 효과음 중앙 모듈 (사운드 등록 목록 — 2026-11-30)
# pico2d 대신 sdl2.mixer 직접 사용: 재생 채널을 알 수 있어 정지(stop) 가능,
# 무디오 환경·로드 실패는 조용히 무시한다 (배경음악 start_background_music 패턴).
import os
import random

from pico2d import get_time
from sdl2.sdlmixer import (
    Mix_AllocateChannels,
    Mix_HaltChannel,
    Mix_LoadWAV,
    Mix_PlayChannel,
)

import pico2d.pico2d as _core

AUDIO_DIR = "assets/Audio"

# 키 -> 파일 그룹 (여러 파일이면 랜덤 1개 선택)
GROUPS = {
    "footstep": ("footstep04.ogg", "footstep06.ogg"),  # 발소리 (쿨다운 필요)
    "door": ("doorClose_4.ogg",),  # 건물 입장/퇴장
    "pick": ("Pick Hitting Rock.wav",),  # 채굴 타격
    "harvest": ("cutting-crop.mp3",),  # 수확/심기 (동작 시간만 재생)
    "chicken": ("chicken-noise.mp3",),  # 닭 — 달걀 획득/구매/교배
    "cow": ("cow-moo.mp3",),  # 소 — 우유 획득/구매/교배
    "pig": ("pig-oink.mp3", "pig-grunt.mp3"),  # 돼지
    "knife": ("knife-killing-sound.mp3",),  # 사냥(칼 사용)
    "coins": ("handleCoins.ogg",),  # 결제/판매 매출
    "click": ("metalClick.ogg",),  # 구매 성공/수량 클릭/제출
    "latch": ("metalLatch.ogg",),  # 구매 차단/저장·삭제
    "cloth": ("cloth2.ogg", "cloth3.ogg", "cloth4.ogg"),  # 패널 열기/닫기
    "rhythm": ("rhythm-click.mp3",),  # 리듬 레인키 입력
    "rhythm_miss": ("rhythm-miss.mp3",),  # 리듬 MISS 발생
}

_chunks = {}  # 파일명 -> Mix_Chunk
_channels = {}  # 키 -> 마지막 재생 채널 (정지용)
_last_play = {}  # 키 -> 마지막 재생 시각 (쿨다운용)
_ready = False


def _ensure():
    global _ready
    if _ready:
        return True
    if not getattr(_core, "audio_on", False):
        return False  # 캔버스 미오픈/오디오 불가
    Mix_AllocateChannels(16)  # 효과음 동시 재생 채널 확보
    _ready = True
    return True


def _chunk(filename):
    if filename in _chunks:
        return _chunks[filename]
    chunk = Mix_LoadWAV(os.path.join(AUDIO_DIR, filename).encode("utf-8"))
    if not chunk:
        return None
    _chunks[filename] = chunk
    return chunk


def play(key, cooldown=0.0):
    """효과음 재생. 키 미등록·무디오·로드 실패는 무시.

    cooldown 초과 시에만 재생한다 (발소리 등 반복 입력용).
    """
    try:
        if key not in GROUPS:
            return
        if not _ensure():
            return
        now = get_time()
        if cooldown and now - _last_play.get(key, -1e9) < cooldown:
            return
        chunk = _chunk(random.choice(GROUPS[key]))
        if chunk is None:
            return
        channel = Mix_PlayChannel(-1, chunk, 0)
        if channel >= 0:
            _channels[key] = channel
        _last_play[key] = now
    except Exception:
        return  # 오디오 오류로 게임이 멈추지 않도록


def stop(key):
    """해당 키의 마지막 재생을 정지한다 (동작 종료 시 — harvest 등)."""
    try:
        channel = _channels.pop(key, None)
        if channel is not None:
            Mix_HaltChannel(channel)
    except Exception:
        return


def stop_all():
    """모든 효과음을 정지한다 (지역 이동 시 — 잔향 제거)."""
    try:
        _channels.clear()
        Mix_HaltChannel(-1)  # 전체 채널 정지
    except Exception:
        return

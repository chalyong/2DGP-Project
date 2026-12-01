# 일시정지용 게임 시계 — 반드시 다른 게임 모듈보다 먼저 import되어야 한다.
# (모듈들은 `from pico2d import get_time`로 여기서 교체한 함수를 바인딩한다)
import pico2d as _pico2d

_real_get_time = _pico2d.get_time
_paused_total = 0.0
_pause_started = None


def get_time():
    # 일시정지 동안의 경과 시간은 빼서 게임 시간이 멈추게 한다
    # (진행 중인 일시정지도 즉시 반영해야 재개 시점에 점프가 없다)
    now = _real_get_time()
    paused = _paused_total
    if _pause_started is not None:
        paused += now - _pause_started
    return now - paused


def start_pause():
    global _pause_started
    if _pause_started is None:
        _pause_started = _real_get_time()


def end_pause():
    global _paused_total, _pause_started
    if _pause_started is not None:
        _paused_total += _real_get_time() - _pause_started
        _pause_started = None


_pico2d.get_time = get_time

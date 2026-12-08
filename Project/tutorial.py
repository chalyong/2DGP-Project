"""튜토리얼 시스템 (튜토_PRD).

진행 순서: 기본 맵 → 농장 → 목장 → 광산 → 뷔페.
각 단계는 하나의 목표만 안내하고, 목표가 충족되면 다음 단계로 넘어간다.
미션이 끝나도 강제 이동하지 않는다 — 플레이어가 직접 이동할 때까지 안내만 유지한다.
"""
import camera
from pico2d import load_font, load_image

# 단계 정의: region(수행 씬) · goal(완료 판정 키) · text(안내 문구)
# 지역 사이마다 "이동" 단계가 있어 각 지역을 순서대로 안내한다.
STEP_LIST = (
    {"region": "world", "goal": "farm", "text": "농장으로 이동하세요"},
    {"region": "farm", "goal": "plant", "text": "씨앗을 심으세요"},
    {"region": "farm", "goal": "grow", "text": "자라는 모습을 확인하세요"},
    {"region": "farm", "goal": "harvest", "text": "밀을 수확하세요"},
    {"region": "world", "goal": "travel_ranch", "text": "목장으로 가세요"},
    {"region": "ranch", "goal": "collect", "text": "달걀을 채집하세요"},
    {"region": "ranch", "goal": "knife", "text": "사냥용 칼을 구매하세요"},
    {"region": "ranch", "goal": "hunt", "text": "닭을 사냥하세요"},
    {"region": "world", "goal": "travel_mine", "text": "광산으로 가세요"},
    {"region": "mine", "goal": "shop", "text": "광산 상인을 찾아가세요"},
    {"region": "mine", "goal": "pickaxe", "text": "나무 곡괭이를 구매하세요"},
    {"region": "mine", "goal": "dig", "text": "돌을 채집하세요"},
    {"region": "world", "goal": "travel_buffet", "text": "뷔페로 가세요"},
    {"region": "buffet", "goal": "cook", "text": "요리를 만들어 보세요"},
)

current_step = 0  # 0~len(STEP_LIST) — 완료 시 len(STEP_LIST)
completed = False  # 전체 종료 여부 (패널 자동 숨김)
current_region = "world"  # 현재 씬 (world/farm/ranch/mine/buffet)

# 성장 시간 축소 (튜토리얼 T2-2 한정) — 심기부터 수확 가능까지 총 10초
TUTORIAL_GROWTH_SECONDS = 10


def is_growth_shortened():
    """성장 시간 축소 적용 여부 — 튜토리얼이 농장 단계(T2)인 동안 True.

    심기(T2-1)부터 수확(T2-3)까지 계속 적용해야 심기 시점에 10초 속도가
    심어진다. 농장 단계를 벗어나면(목장 T3부터) 원래 속도로 복귀한다.
    """
    goal_info = current_goal()
    if goal_info is None:
        return False
    return goal_info[0] == "farm"


def current_goal():
    """현재 단계의 (region, goal, text). 완료 시 None."""
    if completed or current_step >= len(STEP_LIST):
        return None
    step = STEP_LIST[current_step]
    return step["region"], step["goal"], step["text"]


def advance():
    """현재 단계를 완료 처리하고 다음 단계로 이동."""
    global current_step, completed
    if current_step >= len(STEP_LIST):
        return
    current_step += 1
    if current_step >= len(STEP_LIST):
        current_step = len(STEP_LIST)
        completed = True
        return
    _grant_for_goal(STEP_LIST[current_step]["goal"])


def _item_price(name):
    """상점 목록에서 품목 가격을 찾는다 (없으면 0)."""
    import shop

    for pages in (
        shop.ITEM_PAGES,
        shop.FARM_SHOP_PAGES,
        shop.RANCH_SHOP_PAGES,
        shop.BUFFET_SHOP_PAGES,
    ):
        for page in pages:
            for item in page:
                if item[0] == name:
                    return item[1]
    return 0


def _grant_for_goal(goal):
    """퀘스트가 시작될 때 즉시 수행할 수 있도록 자원을 지급한다.

    - 칼/곡괭이 구매 단계: 해당 가격만큼 돈 지급 → 바로 구매 가능
    - 요리 단계: 밀·달걀 1개씩 지급 → 바로 요리 가능
    """
    import game_state

    if goal == "knife":
        game_state.money += _item_price("HUNTING KNIFE")
    elif goal == "pickaxe":
        game_state.money += _item_price("WOOD PICKAXE")
    elif goal == "cook":
        game_state.collected_items["wheat"] += 1
        game_state.collected_items["egg"] += 1


def check_goal(goal):
    """각 시스템에서 호출 — 현재 단계의 목표와 일치할 때만 advance()."""
    goal_info = current_goal()
    if goal_info is None:
        return False
    if goal_info[1] != goal:
        return False
    advance()
    return True


def reset():
    """튜토리얼 초기화 (새 게임)."""
    global current_step, completed, current_region
    current_step = 0
    completed = False
    current_region = "world"


def save_state():
    """세이브에 기록할 진행 단계 번호."""
    return current_step


def load_state(step):
    """세이브에서 복원. 구버전(키 없음)은 0으로 시작."""
    global current_step, completed
    current_step = step if isinstance(step, int) and step >= 0 else 0
    if current_step > len(STEP_LIST):
        current_step = len(STEP_LIST)
    completed = current_step >= len(STEP_LIST)


def restore_tutorial_chicken():
    """튜토리얼 T3-3 사냥 후 닭을 1마리로 복귀 (튜토_PRD 3.3-T3)."""
    import game_state

    if game_state.animal_counts.get("chicken", 0) > 1:
        game_state.animal_counts["chicken"] = 1
        import auto_npc

        auto_npc.ensure_animal_population()


def grow_tutorial_chicken():
    """튜토리얼 T3-2 칼 구매 시 닭을 잠시 2마리로 늘림 (튜토_PRD 3.3-T3)."""
    import game_state

    game_state.animal_counts["chicken"] = 2
    import auto_npc

    auto_npc.ensure_animal_population()


# --- HUD 패널 (우측 상단) ---

PANEL_WIDTH = 220
PANEL_HEIGHT = 54
PANEL_RIGHT_MARGIN = 8
PANEL_BOTTOM_MARGIN = 8
TEXT_MAX_CHARS = 13  # 16px 한글 전각 ≈ 14.9px → 13자(194px)가 패널 폭(208px)에 들어감

_font = None
_panel = None


def _clip(text):
    """안내 문구 길이 제한 — 초과 시 말줄임."""
    if len(text) <= TEXT_MAX_CHARS:
        return text
    return text[: TEXT_MAX_CHARS - 1] + "…"


def draw_panel():
    """우측 상단 튜토리얼 패널 (카운터 + 현재 목표).

    모든 씬에서 표시한다 — 어느 지역에 있든 현재 목표와 진행도를 확인할 수 있다.
    튜토리얼이 끝나면(완료) 아무것도 그리지 않는다.
    """
    goal_info = current_goal()
    if goal_info is None:
        return
    _region, _goal, text = goal_info
    global _font, _panel
    if _font is None:
        # 한글 안내문 — Consolas 글리프가 없는 consolab.ttf 대신
        # Consolas+맑은고딕 병합 폰트 사용 (픽셀 스타일 유지)
        _font = load_font("assets/ui/ConsolaMalgun.ttf", 16)
        _panel = load_image("assets/ui/pause_panel.png")
    right = camera.SCREEN_WIDTH - PANEL_RIGHT_MARGIN
    top = camera.SCREEN_HEIGHT - PANEL_BOTTOM_MARGIN
    _panel.draw(
        right - PANEL_WIDTH / 2, top - PANEL_HEIGHT / 2, PANEL_WIDTH, PANEL_HEIGHT
    )
    left = right - PANEL_WIDTH + 12
    _font.draw(left, top - 22, f"튜토리얼 {current_step}/{len(STEP_LIST)}", (40, 90, 150))
    _font.draw(left, top - 44, _clip(text), (25, 25, 25))

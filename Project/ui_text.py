"""UI 텍스트 한글화 모듈.

- load_ui_font(): 한글 글리프를 가진 폰트 로더 (Consolas+맑은고딕 병합)
- display_name(): 내부 키(영문)를 화면 표시용 한글명으로 변환
  (저장 키·로직 비교는 원래 영문 키를 유지한다)
- translate_message(): 상점/시스템 메시지 한글 변환
- translate_description(): 상점 품목 설명 한글 변환
"""
from pico2d import load_font

UI_FONT_PATH = "assets/ui/ConsolaMalgun.ttf"


def load_ui_font(size):
    """한글 표시 가능 폰트 로드 (consolab.ttf는 한글 글리프가 없음)."""
    return load_font(UI_FONT_PATH, size)


# --- 물품·자원 표시명 (내부 키 -> 한글) ---

ITEM_NAMES = {
    # 광산 도구
    "WOOD PICKAXE": "나무 곡괭이",
    "STONE PICKAXE": "돌 곡괭이",
    "IRON PICKAXE": "철 곡괭이",
    "GOLD PICKAXE": "금 곡괭이",
    # 광산 자동화
    "STONE MINER": "돌 광부",
    "COAL MINER": "석탄 광부",
    "IRON MINER": "철 광부",
    "GOLD MINER": "금 광부",
    # 터널 입장권
    "COAL TUNNEL PASS": "석탄 터널 입장권",
    "IRON TUNNEL PASS": "철 터널 입장권",
    "GOLD TUNNEL PASS": "금 터널 입장권",
    # 농사 도구
    "STONE HOE": "돌 괭이",
    "IRON HOE": "철 괭이",
    "GOLD HOE": "금 괭이",
    "FERTILIZER": "비료",
    "POTATO UNLOCK": "감자 해금",
    "STRAWBERRY UNLOCK": "딸기 해금",
    "WHEAT FARMER": "밀 농부",
    "POTATO FARMER": "감자 농부",
    "STRAWBERRY FARMER": "딸기 농부",
    # 목장
    "CHICKEN": "닭",
    "COW": "소",
    "PIG": "돼지",
    "HUNTING KNIFE": "사냥용 칼",
    "ANIMAL FEED": "동물 먹이",
    "CHICKEN MANAGER": "닭 관리인",
    "COW MANAGER": "소 관리인",
    "PIG MANAGER": "돼지 관리인",
    "CHICKEN BREEDER": "닭 교배 전문가",
    "COW BREEDER": "소 교배 전문가",
    "PIG BREEDER": "돼지 교배 전문가",
    # 뷔페 시설·직원
    "CHAIR": "의자",
    "TABLE": "식탁",
    "DECOR": "장식",
    "DRINK DISPENSER": "음료 디스펜서",
    "SMALL FLOWER": "작은 꽃화분",
    "LARGE FLOWER": "큰 꽃화분",
    "GREETER": "입장 직원",
    "GREETER UP": "입장 직원 강화",
    "CASHIER": "결제 직원",
    "CASHIER UP": "결제 직원 강화",
    # 자원
    "stone": "돌",
    "coal": "석탄",
    "iron": "철",
    "gold": "금",
    "wheat": "밀",
    "potato": "감자",
    "strawberry": "딸기",
    "egg": "달걀",
    "milk": "우유",
    "mushroom": "버섯",
    "chicken": "닭고기",
    "beef": "소고기",
    "pork": "돼지고기",
    # 요리
    "FRENCH FRIES": "감자튀김",
    "EGG BREAD": "계란빵",
    "BERRY DESSERT": "딸기 케이크",
    "MUSHROOM SOUP": "버섯 수프",
    "STEAK": "스테이크",
}


def display_name(name):
    """내부 키 -> 화면 표시용 한글명. 등록되지 않은 키는 원문 그대로."""
    if not name:
        return name
    if name in ITEM_NAMES:
        return ITEM_NAMES[name]
    upper = name.upper()
    if upper in ITEM_NAMES:
        return ITEM_NAMES[upper]
    return name


# --- 상점 품목 설명 (영문 -> 한글) ---

DESCRIPTIONS = {
    # 광산 도구
    "stone+2": "돌 +2",
    "stone+3, coal+2": "돌 +3, 석탄 +2",
    "stone+5, coal+3, iron+2": "돌 +5, 석탄 +3, 철 +2",
    "stone+10, coal+5, iron+3, gold+2": "돌 +10, 석탄 +5, 철 +3, 금 +2",
    # 광산 자동화
    "stone miner+1": "돌 광부 +1",
    "coal miner+1": "석탄 광부 +1",
    "iron miner+1": "철 광부 +1",
    "gold miner+1": "금 광부 +1",
    # 터널 입장권
    "coal mine open": "석탄 광산 개장",
    "iron mine open": "철 광산 개장",
    "gold mine open": "금 광산 개장",
    # 농사
    "wheat+2": "밀 +2",
    "wheat+3, potato+2": "밀 +3, 감자 +2",
    "wheat+5, potato+3, strawberry+2": "밀 +5, 감자 +3, 딸기 +2",
    "growth time -5s (max 5)": "성장 시간 -5초 (최대 5)",
    "potato zone open": "감자 구역 개방",
    "strawberry zone open": "딸기 구역 개방",
    "wheat auto harvest": "밀 자동 수확",
    "potato auto harvest": "감자 자동 수확",
    "strawberry auto harvest": "딸기 자동 수확",
    # 목장
    "chicken +1 (max 10)": "닭 +1 (최대 10)",
    "cow +1 (max 10)": "소 +1 (최대 10)",
    "pig +1 (max 10)": "돼지 +1 (최대 10)",
    "hunt: meat x min(knife, animal)": "사냥: 고기 x min(칼, 동물)",
    "ranch cooldown -15s (max 5)": "목장 쿨다운 -15초 (최대 5)",
    "auto collect (max 1)": "자동 수확 (최대 1)",
    "breed +1 / 60s (max 1)": "교배 +1 / 60초 (최대 1)",
    # 뷔페
    "seat +1 (max 10)": "좌석 +1 (최대 10)",
    "table +1 (seats x2 per table)": "식탁 +1 (식탁당 좌석 x2)",
    "decor +1 (entry & guests up)": "장식 +1 (입장·손님 증가)",
    "+10% extra meal chance (max 4)": "추가 식사 확률 +10% (최대 4)",
    "eat time -10% (max = tables)": "식사 시간 -10% (최대 = 식탁 수)",
    "payment +20% (max 10)": "결제 금액 +20% (최대 10)",
    "auto admit every 60s": "60초마다 입장 응대",
    "admit interval -10s": "입장 주기 -10초",
    "auto pay every 60s": "60초마다 결제 응대",
    "pay interval -10s": "결제 주기 -10초",
}


def translate_description(text):
    """상점 품목 설명 영문 -> 한글."""
    if not text:
        return text
    return DESCRIPTIONS.get(text, text)


# --- 정적 메시지 (영문 -> 한글) ---

MESSAGES = {
    "ALREADY OWNED": "이미 보유 중",
    "ALREADY OPEN": "이미 열림",
    "MAX FERTILIZER (5)": "비료 최대 (5)",
    "UNLOCK POTATO FIRST": "감자를 먼저 해금하세요",
    "HIRE STAFF FIRST": "먼저 직원을 고용하세요",
    "MAX LEVEL": "최대 레벨",
    "MAX FEED (5)": "먹이 최대 (5)",
    "BUY 2 MORE CHAIRS FIRST": "의자를 2개 더 먼저 구매하세요",
    "BUY TABLE FIRST": "식탁을 먼저 구매하세요",
    "MAX DISPENSERS (4)": "음료 디스펜서 최대 (4)",
    "MAX FLOWERS (TABLES)": "작은 꽃화분 최대 (식탁 수)",
    "MAX POTS (10)": "큰 꽃화분 최대 (10)",
    "NOT ENOUGH MONEY": "돈이 부족합니다",
    "MOUSE WHEEL: CHANGE PAGE": "마우스 휠: 페이지 변경",
    "SPACE: CLOSE": "SPACE: 닫기",
    "E: CLOSE": "E: 닫기",
    "INVENTORY": "인벤토리",
    "SAVE / LOAD": "저장 / 불러오기",
    "ENDING GOAL": "엔딩 목표",
    "GOLD": "골드",
    "EMPTY": "빈 슬롯",
    "NO TOOLS": "보유 도구 없음",
    "NO PASSES": "보유 패스 없음",
    "FAST x10": "가속 x10",
    "DISH SALES": "요리 판매량",
    "PLAY TIME": "플레이 시간",
    "MONEY": "소지금",
    "INCOME/MIN": "분당 수입",
    "ORE MINED": "채굴 광석",
    "CROPS": "수확 작물",
    "RANCH": "목장 산출",
    "STAFF": "고용 직원",
    "MAX": "MAX",
    "sell x1": "판매 x1",
    "COOK": "요리",
    "TUTORIAL": "튜토리얼",
    "ADMIT": "입장",
    "PAY": "결제",
}


def translate_message(text):
    """정적 메시지 영문 -> 한글. 매칭 안 되면 원문 반환."""
    if not text:
        return text
    if text in MESSAGES:
        return MESSAGES[text]
    return text


# --- 동적 메시지 (패턴 치환) ---

_DYNAMIC_PATTERNS = (
    ("OPEN {0} TUNNEL FIRST", "{0} 입장권을 먼저 구매하세요"),
    ("BUY {0} FIRST", "{0}을(를) 먼저 구매하세요"),
    ("UNLOCK {0} ZONE FIRST", "{0} 구역을 먼저 해금하세요"),
    ("{0} MINER LIMIT ({1})", "{0} 광부 최대 ({1})"),
    ("{0} FARMER LIMIT ({1})", "{0} 농부 최대 ({1})"),
    ("{0} MANAGER LIMIT ({1})", "{0} 관리인 최대 ({1})"),
    ("{0} BREEDER LIMIT ({1})", "{0} 교배 전문가 최대 ({1})"),
    ("{0} LIMIT ({1})", "{0} 최대 ({1})"),
    ("MAX TABLES ({0})", "식탁 최대 ({0})"),
    ("MAX CHAIRS ({0})", "의자 최대 ({0})"),
    ("MAX DECOR ({0})", "장식 최대 ({0})"),
    ("NEED {0} x{1}", "{0} {1}개 필요"),
    ("PURCHASED {0}", "{0} 구매 완료"),
    ("NO {0}", "{0} 없음"),
    ("SOLD {0} x{1}  +$ {2}", "{0} {1}개 판매  +$ {2:,}"),
)


def translate_dynamic(text, *args):
    """동적 메시지 영문 -> 한글.

    인자는 이미 한글 표시명으로 변환되어 들어온다.
    """
    if not text:
        return text
    for pattern, korean in _DYNAMIC_PATTERNS:
        if pattern == text:
            try:
                return korean.format(*args)
            except (IndexError, KeyError):
                return text
    return text


def ore_display(ore):
    """광물 키 -> 한글 표시명."""
    return display_name(ore)

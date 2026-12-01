"""3차 발표 PPTX 생성 스크립트.

기반 템플릿: Project/Read_File/2차 발표.pptx (Google Slides 내보내기, 10 x 5.625in)
슬라이드 구성:
    1p. 제목 + 학번/이름
    2p. 게임 소개
    3p. Git 개발 통계
    4p. 게임 시연 안내 (가운데 정렬)

사용법 (저장소 루트에서):
    python make_presentation.py
"""
import os
import sys

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

REPO = os.path.dirname(os.path.abspath(__file__))
READ_FILE = os.path.join(REPO, "Project", "Read_File")
TEMPLATE = os.path.join(READ_FILE, "2차 발표.pptx")
OUTPUT = os.path.join(READ_FILE, "3차 발표.pptx")
CHART = os.path.join(READ_FILE, "git_daily_commits.png")

TITLE_TEXT = "HARVEST TABLE"
SUBTITLE_TEXT = "2023180010  차하롱"

# ── 발표 시점 고정 통계 ────────────────────────────────────
# 개발이 계속 진행되므로 총 커밋 수/활동일은 발표 시점 값으로 고정한다.
# (그래프는 make_presentation_chart.py 가 실제 git 로그에서 생성)
FROZEN_TOTAL = 280        # 발표 시점 총 커밋 수
FROZEN_ACTIVITY = 14      # 발표 시점 활동일 수

# 색상 (2차 발표 템플릿 테마: dk2 = 158158)
INK = RGBColor(0x1A, 0x1A, 0x1A)
GREEN = RGBColor(0x15, 0x81, 0x58)
MUTED = RGBColor(0x66, 0x6E, 0x7A)
BLUE = RGBColor(0x1A, 0x5F, 0xB4)
CARD_BG = RGBColor(0xF3, 0xF6, 0xF9)
CARD_LINE = RGBColor(0xD8, 0xE0, 0xEC)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

FONT = "Malgun Gothic"


def set_run(run, size, bold=False, color=INK, font=FONT):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    run.font.name = font
    # 한글 폰트 적용 (east asian)
    rPr = run._r.get_or_add_rPr()
    for tag in ("a:latin", "a:ea", "a:cs"):
        el = rPr.find(
            "{http://schemas.openxmlformats.org/drawingml/2006/main}" + tag.split(":")[1]
        )
        if el is None:
            from lxml import etree
            el = etree.SubElement(
                rPr, "{http://schemas.openxmlformats.org/drawingml/2006/main}" + tag.split(":")[1]
            )
        el.set("typeface", font)


def add_textbox(slide, left, top, width, height, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    box = slide.shapes.add_textbox(left, top, width, height)
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Emu(0)
    tf.margin_top = tf.margin_bottom = Emu(0)
    tf.paragraphs[0].alignment = align
    return box, tf


def put_text(tf, text, size, bold=False, color=INK, align=PP_ALIGN.LEFT,
             space_after=0, space_before=0, first=False, line_spacing=None):
    para = tf.paragraphs[0] if first else tf.add_paragraph()
    para.alignment = align
    para.space_after = Pt(space_after)
    para.space_before = Pt(space_before)
    if line_spacing:
        para.line_spacing = line_spacing
    run = para.add_run()
    run.text = text
    set_run(run, size, bold, color)
    return para


def add_rect(slide, left, top, width, height, fill=CARD_BG, line=CARD_LINE, radius=None):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE
    sh = slide.shapes.add_shape(shape_type, left, top, width, height)
    if radius is not None:
        sh.adjustments[0] = radius
    if fill is None:
        sh.fill.background()
    else:
        sh.fill.solid()
        sh.fill.fore_color.rgb = fill
    if line is None:
        sh.line.fill.background()
    else:
        sh.line.color.rgb = line
        sh.line.width = Pt(1)
    sh.shadow.inherit = False
    sh.text_frame.text = ""
    return sh


def blank_slide(prs):
    return prs.slides.add_slide(prs.slide_layouts[10])  # BLANK


def slide_title(slide, text, sub=None):
    """모든 슬라이드 상단 공통 타이틀 바."""
    add_rect(slide, 0, 0, Inches(10), Inches(0.72), fill=GREEN, line=None)
    box, tf = add_textbox(slide, Inches(0.42), Inches(0.10), Inches(9.16), Inches(0.52),
                          anchor=MSO_ANCHOR.MIDDLE)
    put_text(tf, text, 22, True, WHITE, first=True)
    if sub:
        b2, t2 = add_textbox(slide, Inches(0.42), Inches(0.80), Inches(9.16), Inches(0.28))
        put_text(t2, sub, 11, False, MUTED, first=True)


# ---------------------------------------------------------------- 1페이지
def slide_1_title(prs):
    st = git_stats()
    slide = blank_slide(prs)
    add_rect(slide, 0, 0, Inches(10), Inches(5.625), fill=WHITE, line=None)
    # 상단 강조 띠
    add_rect(slide, 0, 0, Inches(10), Inches(0.34), fill=GREEN, line=None)

    box, tf = add_textbox(slide, Inches(0.6), Inches(1.30), Inches(8.8), Inches(1.10),
                          align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    put_text(tf, TITLE_TEXT, 48, True, GREEN, align=PP_ALIGN.CENTER, first=True)

    box, tf = add_textbox(slide, Inches(0.6), Inches(2.42), Inches(8.8), Inches(0.42),
                          align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    put_text(tf, "2D게임프로그래밍  ·  3차 프로젝트 발표", 16, False, MUTED,
             align=PP_ALIGN.CENTER, first=True)

    # 구분선
    add_rect(slide, Inches(3.9), Inches(3.10), Inches(2.2), Inches(0.035),
             fill=BLUE, line=None)

    box, tf = add_textbox(slide, Inches(0.6), Inches(3.38), Inches(8.8), Inches(0.44),
                          align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    put_text(tf, SUBTITLE_TEXT, 24, True, INK, align=PP_ALIGN.CENTER, first=True)

    # 하단 3개 요약 칩
    chips = [("2D 위드 파밍 + 뷔페 경영", 0.60), ("Python · pico2d", 3.72),
             (f"{st['period']}일 · {st['total']} 커밋", 6.72)]
    for text, left in chips:
        add_rect(slide, Inches(left), Inches(4.32), Inches(2.68), Inches(0.52),
                 fill=CARD_BG, line=CARD_LINE, radius=0.22)
        b, t = add_textbox(slide, Inches(left), Inches(4.32), Inches(2.68), Inches(0.52),
                           align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        put_text(t, text, 12, True, GREEN, align=PP_ALIGN.CENTER, first=True)

    box, tf = add_textbox(slide, Inches(0.6), Inches(5.02), Inches(8.8), Inches(0.30),
                          align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    put_text(tf, st["remote"].replace("https://github.com/", "github.com/"), 12, False, MUTED,
             align=PP_ALIGN.CENTER, first=True)
    return slide


# ---------------------------------------------------------------- 2페이지
def slide_2_game(prs):
    slide = blank_slide(prs)
    slide_title(slide, "게임 소개", "HARVEST TABLE — 2D 위드 파밍 + 뷔페 경영 시뮬레이션")

    # ── 왼쪽: 게임 루프 3단계 ─────────────────────────────
    add_rect(slide, Inches(0.42), Inches(1.18), Inches(5.30), Inches(0.40),
             fill=RGBColor(0xE8, 0xF1, 0xEC), line=None, radius=0.18)
    b, t = add_textbox(slide, Inches(0.42), Inches(1.18), Inches(5.30), Inches(0.40),
                       align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    put_text(t, "게임 루프", 14, True, GREEN, align=PP_ALIGN.CENTER, first=True)

    steps = [
        ("1", "생산", "광산 채굴 · 농사 재배 · 목장 축육", BLUE),
        ("2", "요리", "재료 조합 + 4레인 리듬게임(D/F/J/K)", GREEN),
        ("3", "판매", "뷔페 손님 서비스 → 수익 · 자동화 투자", RGBColor(0xC0, 0x53, 0x21)),
    ]
    y = 1.68
    for num, name, desc, color in steps:
        add_rect(slide, Inches(0.42), Inches(y), Inches(5.30), Inches(0.72),
                 fill=CARD_BG, line=CARD_LINE, radius=0.14)
        add_rect(slide, Inches(0.58), Inches(y + 0.14), Inches(0.44), Inches(0.44),
                 fill=color, line=None, radius=0.5)
        b, t = add_textbox(slide, Inches(0.58), Inches(y + 0.14), Inches(0.44), Inches(0.44),
                           align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        put_text(t, num, 15, True, WHITE, align=PP_ALIGN.CENTER, first=True)
        b, t = add_textbox(slide, Inches(1.16), Inches(y + 0.08), Inches(1.0), Inches(0.26))
        put_text(t, name, 14, True, INK, first=True)
        b, t = add_textbox(slide, Inches(1.16), Inches(y + 0.37), Inches(4.40), Inches(0.26))
        put_text(t, desc, 11.5, False, MUTED, first=True)
        y += 0.82

    # 클리어 조건
    add_rect(slide, Inches(0.42), Inches(y + 0.02), Inches(5.30), Inches(0.54),
             fill=RGBColor(0xFD, 0xF3, 0xE3), line=RGBColor(0xE8, 0xC9, 0x8A), radius=0.16)
    b, t = add_textbox(slide, Inches(0.60), Inches(y + 0.02), Inches(4.98), Inches(0.54),
                       anchor=MSO_ANCHOR.MIDDLE)
    put_text(t, "★ 클리어 조건", 10.5, True, RGBColor(0x8A, 0x5A, 0x0A), first=True)
    put_text(t, "메뉴 5종 각 100개 판매 + 현금 1,000,000", 11, True,
             RGBColor(0x8A, 0x5A, 0x0A))

    # ── 오른쪽: 핵심 규칙 / 조작법 ─────────────────────────
    add_rect(slide, Inches(6.00), Inches(1.18), Inches(3.58), Inches(0.40),
             fill=RGBColor(0xE8, 0xF1, 0xEC), line=None, radius=0.18)
    b, t = add_textbox(slide, Inches(6.00), Inches(1.18), Inches(3.58), Inches(0.40),
                       align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    put_text(t, "핵심 규칙", 14, True, GREEN, align=PP_ALIGN.CENTER, first=True)

    rules = [
        "4개 지역(광산·농사·목장·뷔페) 자유 이동",
        "직원 NPC 고용으로 자동 생산 (레벨 5단계)",
        "재료 3단계 등급 — 단가 100 → 1,000 → 10,000",
        "5슬롯 저장 · ESC 일시정지 · 엔딩 후 무한 모드",
    ]
    y = 1.66
    for text in rules:
        add_rect(slide, Inches(6.00), Inches(y + 0.09), Inches(0.09), Inches(0.09),
                 fill=BLUE, line=None, radius=0.5)
        b, t = add_textbox(slide, Inches(6.20), Inches(y), Inches(3.38), Inches(0.44))
        put_text(t, text, 11.5, False, INK, first=True, line_spacing=1.15)
        y += 0.45

    # 조작법
    add_rect(slide, Inches(6.00), Inches(3.50), Inches(3.58), Inches(0.38),
             fill=RGBColor(0xE8, 0xF1, 0xEC), line=None, radius=0.18)
    b, t = add_textbox(slide, Inches(6.00), Inches(3.50), Inches(3.58), Inches(0.38),
                       align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    put_text(t, "핵심 조작법", 14, True, GREEN, align=PP_ALIGN.CENTER, first=True)

    keys = [("W A S D", "이동"), ("Space", "행동"), ("E", "인벤토리"),
            ("ESC", "일시정지"), ("D F J K", "리듬게임"), ("마우스", "상점 / UI")]
    y = 3.96
    for i, (key, desc) in enumerate(keys):
        col = i % 2
        row = i // 2
        lx = 6.00 + col * 1.83
        ly = y + row * 0.40
        add_rect(slide, Inches(lx), Inches(ly), Inches(1.10), Inches(0.32),
                 fill=WHITE, line=CARD_LINE, radius=0.24)
        b, t = add_textbox(slide, Inches(lx), Inches(ly), Inches(1.10), Inches(0.32),
                           align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        put_text(t, key, 10, True, BLUE, align=PP_ALIGN.CENTER, first=True)
        b, t = add_textbox(slide, Inches(lx + 1.14), Inches(ly), Inches(0.68), Inches(0.32),
                           anchor=MSO_ANCHOR.MIDDLE)
        put_text(t, desc, 9.5, False, MUTED, first=True)

    # 하단 기술 스택 (전체 폭)
    add_rect(slide, Inches(0.42), Inches(5.18), Inches(9.16), Inches(0.36),
             fill=RGBColor(0xF7, 0xF7, 0xF7), line=CARD_LINE, radius=0.14)
    b, t = add_textbox(slide, Inches(0.62), Inches(5.18), Inches(8.8), Inches(0.36),
                       anchor=MSO_ANCHOR.MIDDLE)
    put_text(t, "개발 환경: Python 3.13 · pico2d 1.5.1 (SDL2) · transitions 0.9.3   |   "
                "코드 27개 모듈 · 약 5,600줄 · 스프라이트 200+ · 효과음 26종",
             10.5, False, MUTED, first=True)
    return slide


# ---------------------------------------------------------------- 3페이지
def git_stats():
    """저장소에서 직접 읽어 통계 계산 (값이 실제 커밋 내역과 항상 일치하도록).

    주의: 총 커밋 수는 개발 진행에 따라 계속 증가하므로 발표 시점 값을
    FROZEN_TOTAL / FROZEN_ACTIVITY 로 고정한다. 나머지(기간·활동일·최고일)
    는 항상 실제 값에서 계산한다.
    """
    import subprocess
    from collections import Counter

    def run(*args):
        return subprocess.run(
            ["git", "-C", REPO, *args], text=True, encoding="utf-8",
            errors="replace", capture_output=True, check=True,
        ).stdout

    raw = run("log", "HEAD", "--date=format:%Y-%m-%d", "--pretty=format:%ad")
    counts = Counter(line.strip() for line in raw.splitlines() if line.strip())
    dates = sorted(counts)
    first, last = dates[0], dates[-1]
    total = sum(counts.values())
    import datetime
    d0 = datetime.date.fromisoformat(first)
    d1 = datetime.date.fromisoformat(last)
    period = (d1 - d0).days + 1
    peak_date = max(counts, key=counts.get)
    remote = run("remote", "get-url", "origin").strip()
    remote = remote.replace("git@github.com:", "https://github.com/").removesuffix(".git")
    return {
        "first": first, "last": last, "period": period,
        "total": FROZEN_TOTAL,
        "actual_total": total,
        "active_days": FROZEN_ACTIVITY,
        "actual_active_days": len(counts),
        "peak_date": peak_date,
        "peak_count": counts[peak_date],
        "daily_average": round(FROZEN_TOTAL / period, 2),
        "active_average": round(FROZEN_TOTAL / FROZEN_ACTIVITY, 1),
        "activity_rate": round(FROZEN_ACTIVITY / period * 100, 1),
        "remote": remote,
        "second": sorted(counts.items(), key=lambda kv: -kv[1])[1],
    }


def slide_3_git(prs):
    st = git_stats()
    slide = blank_slide(prs)
    slide_title(slide, "Git 개발 통계",
                "audit.py 자동 생성 보고서 (git-audit-report.html) · "
                f"{st['last'].replace('-', '.')} 기준")

    # ── 상단 카드 4개 ────────────────────────────────────
    cards = [
        ("첫 커밋", st["first"].replace("-", "."), "개발 시작일", BLUE, 20),
        ("개발 기간", f"{st['period']}일",
         f"{st['first'].replace('-', '.')} ~ {st['last'][5:].replace('-', '.')}",
         GREEN, 25),
        ("총 커밋", f"{st['total']}회", f"일평균 {st['daily_average']}회",
         RGBColor(0xC0, 0x53, 0x21), 25),
        ("활동일", f"{st['active_days']}일", f"활동률 {st['activity_rate']}%",
         RGBColor(0x7A, 0x3E, 0x9D), 25),
    ]
    x = 0.42
    for label, value, note, color, vsize in cards:
        add_rect(slide, Inches(x), Inches(1.16), Inches(2.22), Inches(0.92),
                 fill=WHITE, line=CARD_LINE, radius=0.10)
        add_rect(slide, Inches(x), Inches(1.16), Inches(2.22), Inches(0.055),
                 fill=color, line=None)
        b, t = add_textbox(slide, Inches(x + 0.16), Inches(1.28), Inches(1.9), Inches(0.22))
        put_text(t, label, 11, True, MUTED, first=True)
        b, t = add_textbox(slide, Inches(x + 0.16), Inches(1.52), Inches(1.9), Inches(0.34),
                           anchor=MSO_ANCHOR.MIDDLE)
        put_text(t, value, vsize, True, color, first=True)
        b, t = add_textbox(slide, Inches(x + 0.16), Inches(1.88), Inches(1.9), Inches(0.18))
        put_text(t, note, 9.5, False, MUTED, first=True)
        x += 2.31

    # ── 그래프 (좌측) ────────────────────────────────────
    add_rect(slide, Inches(0.42), Inches(2.22), Inches(6.10), Inches(2.86),
             fill=WHITE, line=CARD_LINE, radius=0.06)
    if os.path.exists(CHART):
        slide.shapes.add_picture(CHART, Inches(0.54), Inches(2.34), width=Inches(5.86))
    else:
        b, t = add_textbox(slide, Inches(0.54), Inches(2.34), Inches(5.86), Inches(2.6),
                           align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        put_text(t, "git_daily_commits.png 없음\n(python make_presentation_chart.py 로 생성)",
                 13, False, MUTED, align=PP_ALIGN.CENTER, first=True)

    # ── 요약 (우측) ──────────────────────────────────────
    add_rect(slide, Inches(6.66), Inches(2.22), Inches(2.92), Inches(2.86),
             fill=CARD_BG, line=CARD_LINE, radius=0.08)
    b, t = add_textbox(slide, Inches(6.84), Inches(2.38), Inches(2.6), Inches(0.26))
    put_text(t, "활동 요약", 13, True, GREEN, first=True)

    rows = [
        ("최다 활동일", f"{st['peak_date'].replace('-', '.')} ({st['peak_count']}회)"),
        ("2차 활동일", f"{st['second'][0].replace('-', '.')} ({st['second'][1]}회)"),
        ("활동일 평균", f"{st['active_average']}회 / 일"),
        ("기여자", "chalyong (100%)"),
        ("브랜치", "main"),
        ("불규칙 타임스탬프", "0건"),
    ]
    y = 2.70
    for label, value in rows:
        b, t = add_textbox(slide, Inches(6.84), Inches(y), Inches(1.16), Inches(0.24))
        put_text(t, label, 10.5, False, MUTED, first=True)
        b, t = add_textbox(slide, Inches(8.00), Inches(y), Inches(1.44), Inches(0.24),
                           align=PP_ALIGN.RIGHT)
        put_text(t, value, 10.5, True, INK, align=PP_ALIGN.RIGHT, first=True)
        y += 0.375

    # ── 하단: 저장소 링크 ────────────────────────────────
    add_rect(slide, Inches(0.42), Inches(5.16), Inches(9.16), Inches(0.34),
             fill=RGBColor(0xE8, 0xF1, 0xEC), line=None, radius=0.14)
    b, t = add_textbox(slide, Inches(0.42), Inches(5.16), Inches(9.16), Inches(0.34),
                       align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    put_text(t, f"{st['remote']}   ·   "
                "보고서: git-audit-report.html (저장소 루트 포함)",
             11, True, GREEN, align=PP_ALIGN.CENTER, first=True)
    return slide


# ---------------------------------------------------------------- 4페이지
def slide_4_demo(prs):
    slide = blank_slide(prs)
    add_rect(slide, 0, 0, Inches(10), Inches(5.625), fill=WHITE, line=None)

    b, t = add_textbox(slide, Inches(0.6), Inches(1.05), Inches(8.8), Inches(0.70),
                       align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    put_text(t, "게임 시연", 40, True, GREEN, align=PP_ALIGN.CENTER, first=True)

    b, t = add_textbox(slide, Inches(0.6), Inches(1.86), Inches(8.8), Inches(0.40),
                       align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    put_text(t, "발표 동영상 (1분 30초)  ·  YouTube 업로드 후 링크 제출",
             16, False, MUTED, align=PP_ALIGN.CENTER, first=True)

    # 영상 플레이어 자리 표시 (16:9)
    add_rect(slide, Inches(2.30), Inches(2.42), Inches(5.40), Inches(2.14),
             fill=RGBColor(0x11, 0x16, 0x1E), line=None, radius=0.04)
    add_rect(slide, Inches(4.42), Inches(3.22), Inches(1.16), Inches(0.54),
             fill=WHITE, line=None, radius=0.5)
    b, t = add_textbox(slide, Inches(4.42), Inches(3.22), Inches(1.16), Inches(0.54),
                       align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    put_text(t, "▶", 20, True, RGBColor(0x11, 0x16, 0x1E), align=PP_ALIGN.CENTER, first=True)
    b, t = add_textbox(slide, Inches(2.30), Inches(4.24), Inches(5.40), Inches(0.28),
                       align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    put_text(t, "여기에 발표 동영상 삽입 (2DGP-3차 발표 영상.mp4)", 11, False,
             RGBColor(0x9A, 0xA6, 0xB2), align=PP_ALIGN.CENTER, first=True)

    # 시연 구성 요약 (하단 3칸)
    items = [
        ("A. 소개", "0:00–0:25\n타이틀 · 맵 · 지역 소개", BLUE),
        ("B. Git 통계", "0:25–0:45\n보고서 · 280커밋 그래프", GREEN),
        ("C~D. 시연", "0:45–1:30\n채굴→요리→판매→엔딩", RGBColor(0xC0, 0x53, 0x21)),
    ]
    x = 0.42
    for title, desc, color in items:
        add_rect(slide, Inches(x), Inches(4.76), Inches(2.98), Inches(0.62),
                 fill=CARD_BG, line=CARD_LINE, radius=0.12)
        add_rect(slide, Inches(x), Inches(4.76), Inches(0.055), Inches(0.62),
                 fill=color, line=None)
        b, t = add_textbox(slide, Inches(x + 0.16), Inches(4.82), Inches(2.70), Inches(0.20))
        put_text(t, title, 11.5, True, color, first=True)
        b, t = add_textbox(slide, Inches(x + 0.16), Inches(5.04), Inches(2.70), Inches(0.30))
        put_text(t, desc, 9.5, False, MUTED, first=True, line_spacing=1.1)
        x += 3.09
    return slide


def check_overlaps(prs):
    """텍스트 상자끼리 겹치는지 검사 (레이아웃 실수 방지)."""
    problems = []
    for idx, slide in enumerate(prs.slides, start=1):
        boxes = []
        for sh in slide.shapes:
            if not sh.has_text_frame or not sh.text_frame.text.strip():
                continue
            if sh.width is None or sh.height is None:
                continue
            boxes.append((sh.left, sh.top, sh.width, sh.height,
                          sh.text_frame.text.strip()[:28]))
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                a, b = boxes[i], boxes[j]
                ox = min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0])
                oy = min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1])
                if ox > 0 and oy > 0:
                    problems.append(
                        f"  slide {idx}: '{a[4]}' ↔ '{b[4]}' "
                        f"(겹침 {ox/914400:.2f}x{oy/914400:.2f}in)"
                    )
    return problems


def main():
    if not os.path.exists(TEMPLATE):
        print(f"템플릿 없음: {TEMPLATE}", file=sys.stderr)
        return 1
    prs = Presentation(TEMPLATE)
    # 템플릿에 포함된 기존 슬라이드 제거
    xml_slides = prs.slides._sldIdLst
    for sld in list(xml_slides):
        rId = sld.get(
            "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
        )
        prs.part.drop_rel(rId)
        xml_slides.remove(sld)

    slide_1_title(prs)
    slide_2_game(prs)
    slide_3_git(prs)
    slide_4_demo(prs)

    problems = check_overlaps(prs)
    if problems:
        print("[주의] 텍스트 상자 겹침 감지:")
        for line in problems:
            print(line)
    else:
        print("[OK] 텍스트 상자 겹침 없음")

    prs.save(OUTPUT)
    print(f"저장 완료: {OUTPUT}  ({len(prs.slides._sldIdLst)} slides)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

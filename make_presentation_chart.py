"""3차 발표용 Git 일별 커밋 그래프 이미지 생성.

사용법 (저장소 루트에서):
    python make_presentation_chart.py

출력: Project/Read_File/git_daily_commits.png
"""
import os
import subprocess
import sys
from collections import Counter

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager, rcParams

REPO = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(REPO, "Project", "Read_File", "git_daily_commits.png")

# ── 발표 시점 고정 통계 ────────────────────────────────────
# 개발이 계속 진행되므로 그래프 제목의 총 커밋 수/활동일은 발표 시점 값으로 고정.
# (막대그래프 자체는 실제 git 로그에서 생성)
FROZEN_TOTAL = 280
FROZEN_ACTIVITY = 14

FONT_CANDIDATES = [
    r"C:\Windows\Fonts\malgun.ttf",
    r"C:\Windows\Fonts\malgunbd.ttf",
    r"C:\Windows\Fonts\consola.ttf",
]
for path in FONT_CANDIDATES:
    if os.path.exists(path):
        font_manager.fontManager.addfont(path)
        rcParams["font.family"] = font_manager.FontProperties(fname=path).get_name()
        break


def daily_counts():
    """{날짜: 커밋수} 딕셔너리. 현재 브랜치(HEAD)의 커밋만 집계."""
    raw = subprocess.run(
        ["git", "-C", REPO, "log", "HEAD", "--date=format:%Y-%m-%d", "--pretty=format:%ad"],
        text=True, encoding="utf-8", errors="replace", capture_output=True, check=True,
    ).stdout
    return Counter(line.strip() for line in raw.splitlines() if line.strip())


def main():
    counts = daily_counts()
    dates = sorted(counts)
    values = [counts[d] for d in dates]
    # 30일 전체 구간으로 확장 (보고서와 동일한 표현)
    start = dates[0]
    end = dates[-1]
    import datetime
    d0 = datetime.date.fromisoformat(start)
    d1 = datetime.date.fromisoformat(end)
    span = (d1 - d0).days
    full_dates = [(d0 + datetime.timedelta(days=i)).isoformat() for i in range(span + 1)]
    full_values = [counts.get(d, 0) for d in full_dates]
    labels = [d[5:] for d in full_dates]

    fig, ax = plt.subplots(figsize=(9.2, 3.5), dpi=200)
    colors = ["#1a5fb4" if v else "#d8e0ec" for v in full_values]
    ax.bar(range(len(full_values)), full_values, color=colors, width=0.72)

    peak = max(full_values)
    peak_idx = full_values.index(peak)
    ax.annotate(
        f"{peak}\n{full_dates[peak_idx][5:]}",
        xy=(peak_idx, peak),
        xytext=(peak_idx, peak + 6),
        ha="center", fontsize=9, color="#1a5fb4", fontweight="bold",
    )

    ax.set_xticks(range(0, len(labels), 5))
    ax.set_xticklabels(labels[::5], fontsize=8)
    ax.set_ylabel("커밋 수", fontsize=10)
    ax.set_xlabel("날짜 (2026)", fontsize=10)
    ax.set_title(f"일별 커밋 추이  ·  총 {FROZEN_TOTAL}커밋 / {FROZEN_ACTIVITY}일 활동",
                 fontsize=11, pad=8)
    ax.set_ylim(0, max(full_values) * 1.22)
    ax.grid(axis="y", alpha=0.25, linewidth=0.6)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.spines["left"].set_color("#9aa4b2")
    ax.spines["bottom"].set_color("#9aa4b2")
    fig.tight_layout()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    fig.savefig(OUT, dpi=200, facecolor="white")
    print(f"저장 완료: {OUT}")
    print(f"발표 기준: 총 {FROZEN_TOTAL}커밋 / 활동 {FROZEN_ACTIVITY}일 "
          f"(실제 현재: {sum(full_values)}커밋 / {len(dates)}일)")
    print(f"최고 {peak}커밋 ({full_dates[peak_idx]})")


if __name__ == "__main__":
    sys.exit(main())

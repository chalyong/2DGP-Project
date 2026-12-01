"""PPTX 슬라이드 미리보기 PNG 렌더러 (matplotlib 기반 근사 렌더).

PowerPoint/LibreOffice 없이 슬라이드 배치를 시각적으로 확인하기 위한 도구.
사용법:
    python preview_presentation.py
출력: Project/Read_File/preview/slide_N.png
"""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager, patches
from matplotlib.patches import FancyBboxPatch
from pptx import Presentation
from pptx.util import Emu

for path in (r"C:\Windows\Fonts\malgun.ttf", r"C:\Windows\Fonts\malgunbd.ttf"):
    if os.path.exists(path):
        font_manager.fontManager.addfont(path)
        rc = font_manager.FontProperties(fname=path).get_name()
        matplotlib.rcParams["font.family"] = rc
        break

REPO = os.path.dirname(os.path.abspath(__file__))
PPTX = os.path.join(REPO, "Project", "Read_File", "3차 발표.pptx")
OUTDIR = os.path.join(REPO, "Project", "Read_File", "preview")

EMU_IN = 914400


def rgb(color, default=(0, 0, 0)):
    try:
        if color and color.type is not None and color.rgb is not None:
            c = color.rgb
            return (c[0] / 255, c[1] / 255, c[2] / 255)
    except Exception:
        pass
    return default


def shape_fill(sh):
    try:
        f = sh.fill
        if f.type is not None and f.type == 1:  # solid
            return rgb(f.fore_color, None)
    except Exception:
        pass
    return None


def shape_line(sh):
    try:
        ln = sh.line
        if ln.fill.type == 1:
            return rgb(ln.color, None)
    except Exception:
        pass
    return None


def draw_slide(slide, sw, sh_, index, path):
    fig_w, fig_h = 10, 5.625
    fig, ax = plt.subplots(figsize=(fig_w, fig_h), dpi=140)
    ax.set_xlim(0, fig_w)
    ax.set_ylim(fig_h, 0)
    ax.axis("off")
    ax.add_patch(patches.Rectangle((0, 0), fig_w, fig_h, fc="white", ec="none"))

    for shape in slide.shapes:
        if shape.left is None or shape.width is None:
            continue
        L = shape.left / EMU_IN
        T = shape.top / EMU_IN
        W = shape.width / EMU_IN
        H = shape.height / EMU_IN

        if shape.shape_type == 13:  # PICTURE
            try:
                img = shape.image.blob
                import io
                ax.imshow(
                    plt.imread(io.BytesIO(img), format="png"),
                    extent=(L, L + W, T + H, T), aspect="auto", zorder=2,
                )
            except Exception:
                ax.add_patch(patches.Rectangle((L, T), W, H, fc="#cccccc", ec="none"))
            continue

        fill = shape_fill(shape)
        line = shape_line(shape)
        if fill is not None or line is not None:
            if shape.shape_type == 1:  # AUTO_SHAPE
                try:
                    is_round = shape.auto_shape_type is not None and "ROUNDED" in str(shape.auto_shape_type)
                except Exception:
                    is_round = False
                if is_round:
                    ax.add_patch(FancyBboxPatch(
                        (L + 0.03, T + 0.03), W - 0.06, H - 0.06,
                        boxstyle="round,pad=0.03,rounding_size=0.09",
                        fc=fill or "none", ec=line or "none", lw=0.9, zorder=1))
                else:
                    ax.add_patch(patches.Rectangle(
                        (L, T), W, H, fc=fill or "none", ec=line or "none", lw=0.9, zorder=1))
            else:
                ax.add_patch(patches.Rectangle(
                    (L, T), W, H, fc=fill or "none", ec=line or "none", lw=0.9, zorder=1))

        if not shape.has_text_frame:
            continue
        tf = shape.text_frame
        if not tf.text.strip():
            continue
        # 수직 앵커 추정
        va = "top"
        try:
            from pptx.enum.text import MSO_ANCHOR
            if tf.vertical_anchor == MSO_ANCHOR.MIDDLE:
                va = "center"
        except Exception:
            pass

        paras = [p for p in tf.paragraphs if p.text.strip()]
        if not paras:
            continue
        total_h = 0
        info = []
        for p in paras:
            run = p.runs[0] if p.runs else None
            size = 12
            bold = False
            color = (0, 0, 0)
            if run is not None:
                size = run.font.size.pt if run.font.size else 12
                bold = bool(run.font.bold)
                color = rgb(run.font.color, (0, 0, 0))
            align = "l"
            try:
                from pptx.enum.text import PP_ALIGN
                if p.alignment == PP_ALIGN.CENTER:
                    align = "c"
                elif p.alignment == PP_ALIGN.RIGHT:
                    align = "r"
            except Exception:
                pass
            lh = size * 1.35 / 72
            total_h += lh * (1 + p.text.count("\n"))
            info.append((p.text, size, bold, color, align, lh))

        if va == "center":
            y = T + (H - total_h) / 2
        else:
            y = T
        for text, size, bold, color, align, lh in info:
            lines = text.split("\n")
            for line in lines:
                if align == "c":
                    x, ha = L + W / 2, "center"
                elif align == "r":
                    x, ha = L + W, "right"
                else:
                    x, ha = L, "left"
                ax.text(x, y + lh * 0.78, line, fontsize=size * 0.92,
                        color=color, ha=ha, va="baseline",
                        fontweight="bold" if bold else "normal", zorder=3)
                y += lh

    fig.savefig(path, dpi=140, facecolor="white", bbox_inches=None)
    plt.close(fig)


def main():
    prs = Presentation(PPTX)
    os.makedirs(OUTDIR, exist_ok=True)
    for i, slide in enumerate(prs.slides, start=1):
        out = os.path.join(OUTDIR, f"slide_{i}.png")
        draw_slide(slide, prs.slide_width, prs.slide_height, i, out)
        print(f"rendered: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

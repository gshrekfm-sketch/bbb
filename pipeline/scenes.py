"""Scene templates. Each draw_* function renders one scene's content for a
given local progress (0..1 across the scene) into an already-created PIL
draw/image pair. Global overlays (subtitles, progress bar) are added by
build.py on top, so scenes must stay clear of the y~1490 subtitle band and
the 1460-1620 gap around it.
"""
from lib import (
    W, H, MARGIN, LEGS_MAX_Y, LABEL_MIN_Y,
    BG, INK, ACCENT, ACCENT2,
    font, person, coat_person, crowd_row, text_wrapped, rounded_card, bar_chart,
    enter, ease_out, clip,
)

CONTENT_TOP_MAX = 1460  # scene content must sit above this, or below LABEL_MIN_Y

def draw_hook(draw, img, p, ctx, t0=-0.5):
    """p: 0..1 local progress. Big bold hook line, pre-rolled so it is fully
    visible at global frame 0 (caller passes t0<0 for the very first scene)."""
    e = ease_out(clip(p / 0.3)) if p >= 0 else 1.0
    dy = (1 - e) * 40
    f = font(76)
    text_wrapped(draw, ctx["hook"], W / 2, 820 + dy, f, fill=INK, max_width=W - 2 * MARGIN, line_gap=14)
    # small flat character duo below, static, well clear of subtitle band
    person(draw, W / 2 - 120, 1380, scale=1.15, color=ACCENT2)
    coat_person(draw, W / 2 + 120, 1380, scale=1.15)
    draw.text((W / 2, 220), "PSYCHOLOGY", font=font(38), fill=ACCENT, anchor="mm")

def draw_year(draw, img, p, ctx):
    e = ease_out(clip(p / 0.35))
    scale = 0.85 + 0.15 * e
    f_year = font(150)
    bbox = draw.textbbox((0, 0), str(ctx["year"]), font=f_year)
    yh = bbox[3] - bbox[1]
    draw.text((W / 2, 560), str(ctx["year"]), font=f_year, fill=ACCENT, anchor="mm")
    text_wrapped(draw, ctx["author"], W / 2, 560 + yh / 2 + 90, font(56), fill=INK, max_width=W - 2 * MARGIN)
    coat_person(draw, W / 2, 1360, scale=1.5 * scale, arm_raise=0.3)
    if ctx.get("place"):
        draw.text((W / 2, LABEL_MIN_Y + 20), ctx["place"], font=font(34), fill=(120, 116, 108), anchor="mm")

def draw_method(draw, img, p, ctx):
    text_wrapped(draw, ctx["method"], W / 2, 420, font(52), fill=INK, max_width=W - 2 * MARGIN, line_gap=12)
    e = ease_out(clip(p / 0.4))
    gap = 90 * e
    coat_person(draw, W / 2 - 160 - gap * 0, 1380, scale=1.2)
    person(draw, W / 2 + 160, 1380, scale=1.2, color=ACCENT2)
    ax0, ay = W / 2 - 60, 1260
    ax1 = W / 2 + 60
    draw.line([(ax0, ay), (ax0 + (ax1 - ax0) * e, ay)], fill=ACCENT, width=8)
    if e > 0.05:
        draw.polygon([(ax0 + (ax1 - ax0) * e, ay - 14), (ax0 + (ax1 - ax0) * e + 26, ay), (ax0 + (ax1 - ax0) * e, ay + 14)], fill=ACCENT)

def draw_result(draw, img, p, ctx):
    text_wrapped(draw, ctx["result"], W / 2, 330, font(48), fill=INK, max_width=W - 2 * MARGIN, line_gap=10)
    bars = ctx.get("bars")
    e = ease_out(clip(p / 0.6))
    if bars:
        bar_w = W - 2 * MARGIN - 40
        bar_chart(draw, [(lbl, val, ACCENT if i == 0 else ACCENT2) for i, (lbl, val) in enumerate(bars)],
                  MARGIN + 20, 620, bar_w, bar_h=90, gap=40, max_val=100, progress=e)
    else:
        n = ctx.get("crowd_count", 10)
        hi = int(round(n * e * (ctx.get("crowd_highlight_frac", 0.6))))
        crowd_row(draw, 1300, 0, n, W / 2, spacing=88, scale=0.6, highlight=hi)

def draw_effect(draw, img, p, ctx):
    e = ease_out(clip(p / 0.35))
    scale = 0.88 + 0.09 * e
    cw, ch = (W - 2 * MARGIN - 16) * scale, 560 * scale
    rounded_card(draw, W / 2, 860, cw, ch, radius=36, fill=ACCENT)
    text_wrapped(draw, ctx["effect_name"], W / 2, 860, font(64), fill=(255, 255, 255), max_width=cw - 100, line_gap=16)
    draw.text((W / 2, 860 - ch / 2 - 60), "THE EFFECT", font=font(36), fill=ACCENT2, anchor="mm")

def draw_conclusion(draw, img, p, ctx):
    text_wrapped(draw, ctx["conclusion"], W / 2, 560, font(58), fill=INK, max_width=W - 2 * MARGIN, line_gap=14)
    e = ease_out(clip(p / 0.4))
    person(draw, W / 2, 1380, scale=1.6, color=ACCENT2, arm_raise=e)

DRAW = {
    "HOOK": draw_hook,
    "LOOP": draw_hook,
    "YEAR": draw_year,
    "METHOD": draw_method,
    "RESULT": draw_result,
    "EFFECT": draw_effect,
    "CONCLUSION": draw_conclusion,
}

def draw_scene(draw, img, kind, local_progress, ctx):
    DRAW[kind](draw, img, local_progress, ctx)

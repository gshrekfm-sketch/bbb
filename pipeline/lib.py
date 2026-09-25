"""
Minimal flat-design drawing toolkit for vertical (1080x1920) psychology-fact
shorts. Pillow-only (no external animation lib): the build script renders one
PIL frame per tick and pipes raw RGB into ffmpeg.

Design rules encoded here (see project brief):
 - characters are flat/minimalist only: person(), coat_person(), crowd_row()
 - subtitle band reserved at y ~= 1490
 - safe margin 48px on every edge, nothing dark/large parked at the right edge
 - entrance animations may start at a negative local time (t0 < 0) so the
   hook scene is already fully "in" at frame 0
"""
import math
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
FPS = 30
MARGIN = 48
SUBTITLE_Y = 1490
LEGS_MAX_Y = 1440
LABEL_MIN_Y = 1620

FONT_DIR = "/usr/share/fonts/truetype/dejavu"
_font_cache = {}

def font(size, bold=True):
    key = (size, bold)
    if key not in _font_cache:
        name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
        _font_cache[key] = ImageFont.truetype(f"{FONT_DIR}/{name}", size)
    return _font_cache[key]

# ---------------------------------------------------------------- palette --
BG = (247, 244, 236)        # warm off-white
INK = (30, 28, 26)          # near-black text
ACCENT = (214, 82, 67)      # warm red accent
ACCENT2 = (58, 102, 140)    # muted blue accent
SKIN = (232, 196, 160)
COAT = (235, 235, 235)
SHADOW = (0, 0, 0)

def clip(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, x))

def ease_out(x):
    x = clip(x)
    return 1 - (1 - x) ** 3

def ease_in_out(x):
    x = clip(x)
    return x * x * (3 - 2 * x)

def enter(t, t0, dur=0.35):
    """0..1 entrance progress; t0 may be negative to pre-roll before frame 0."""
    if dur <= 0:
        return 1.0
    return ease_out((t - t0) / dur)

# ------------------------------------------------------------- characters --
def person(draw, cx, foot_y, scale=1.0, color=INK, head_color=None, coat=False, arm_raise=0.0):
    """Flat minimalist person. foot_y = ground contact point. Draws upward."""
    head_color = head_color or color
    s = scale
    head_r = 30 * s
    neck_y = foot_y - 170 * s
    head_cy = neck_y - head_r - 2 * s
    body_top = neck_y
    body_bot = foot_y - 55 * s
    body_w = 46 * s

    # legs
    draw.line([(cx - 14 * s, body_bot), (cx - 16 * s, foot_y)], fill=color, width=int(14 * s))
    draw.line([(cx + 14 * s, body_bot), (cx + 16 * s, foot_y)], fill=color, width=int(14 * s))

    # body (trapezoid torso)
    if coat:
        draw.polygon([
            (cx - body_w * 0.55, body_top), (cx + body_w * 0.55, body_top),
            (cx + body_w * 0.85, body_bot), (cx, body_bot - 10 * s), (cx - body_w * 0.85, body_bot),
        ], fill=COAT, outline=color)
        draw.line([(cx, body_top), (cx, body_bot - 8 * s)], fill=color, width=max(1, int(3 * s)))
    else:
        draw.polygon([
            (cx - body_w * 0.5, body_top), (cx + body_w * 0.5, body_top),
            (cx + body_w * 0.7, body_bot), (cx - body_w * 0.7, body_bot),
        ], fill=color)

    # arms
    arm_y = body_top + 20 * s
    lift = arm_raise * 40 * s
    draw.line([(cx - body_w * 0.5, arm_y), (cx - body_w * 0.9, arm_y + 55 * s - lift)], fill=color, width=int(12 * s))
    draw.line([(cx + body_w * 0.5, arm_y), (cx + body_w * 0.9, arm_y + 55 * s - lift)], fill=color, width=int(12 * s))

    # head
    draw.ellipse([cx - head_r, head_cy - head_r, cx + head_r, head_cy + head_r], fill=SKIN, outline=head_color, width=max(1, int(3 * s)))

def coat_person(draw, cx, foot_y, scale=1.0, arm_raise=0.0):
    person(draw, cx, foot_y, scale=scale, color=INK, coat=True, arm_raise=arm_raise)

def crowd_row(draw, cy_foot, y_top_unused, count, cx_center, spacing=90, scale=0.62,
              highlight=0, color=ACCENT2, highlight_color=ACCENT):
    """Row of `count` flat people centered on cx_center; first `highlight` are accent-colored."""
    total_w = spacing * (count - 1)
    start_x = cx_center - total_w / 2
    for i in range(count):
        cx = start_x + i * spacing
        col = highlight_color if i < highlight else color
        person(draw, cx, cy_foot, scale=scale, color=col)

# -------------------------------------------------------------------- ui --
def text_wrapped(draw, text, cx, cy, f, fill=INK, max_width=W - 2 * MARGIN, line_gap=10, anchor="mm", align="center"):
    words = text.split()
    lines, cur = [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if draw.textlength(trial, font=f) <= max_width:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    sizes = [draw.textbbox((0, 0), ln, font=f) for ln in lines]
    heights = [b[3] - b[1] for b in sizes]
    total_h = sum(heights) + line_gap * (len(lines) - 1)
    y = cy - total_h / 2
    for ln, h, b in zip(lines, heights, sizes):
        draw.text((cx, y - b[1]), ln, font=f, fill=fill, anchor="ma" if align == "center" else "la", align=align)
        y += h + line_gap
    return total_h

def rounded_card(draw, cx, cy, w, h, radius=28, fill=(255, 255, 255), outline=None, width=0):
    x0, y0, x1, y1 = cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2
    draw.rounded_rectangle([x0, y0, x1, y1], radius=radius, fill=fill, outline=outline, width=width)
    return x0, y0, x1, y1

def bar_chart(draw, bars, x, y, width, bar_h=64, gap=34, max_val=None, progress=1.0):
    """bars: list of (label, value, color). Draws animated horizontal bars."""
    max_val = max_val or max(b[1] for b in bars)
    cy = y
    for label, val, color in bars:
        frac = clip(val / max_val) * clip(progress)
        rounded_card(draw, x + width / 2, cy + bar_h / 2, width, bar_h, radius=bar_h / 2, fill=(226, 222, 212))
        fill_w = max(bar_h, width * frac)
        rounded_card(draw, x + fill_w / 2, cy + bar_h / 2, fill_w, bar_h, radius=bar_h / 2, fill=color)
        draw.text((x + 22, cy + bar_h / 2), label, font=font(34), fill=INK, anchor="lm")
        val_txt = f"{val}%" if val <= 100 else str(val)
        draw.text((x + width - 22, cy + bar_h / 2), val_txt, font=font(34), fill=(255, 255, 255) if frac > 0.18 else INK, anchor="rm")
        cy += bar_h + gap
    return cy

def progress_bar(draw, t, total):
    frac = clip(t / total)
    y = 20
    draw.line([(MARGIN, y), (W - MARGIN, y)], fill=(220, 216, 206), width=6)
    draw.line([(MARGIN, y), (MARGIN + (W - 2 * MARGIN) * frac, y)], fill=ACCENT, width=6)

def subtitles(draw, words, t, window=1):
    """Show a short phrase window around current time; highlight active word.
    words: list of dicts with word/start/end (seconds)."""
    active_i = None
    for i, w in enumerate(words):
        if w["start"] <= t < w["end"]:
            active_i = i
            break
    if active_i is None:
        for i, w in enumerate(words):
            if w["start"] > t:
                active_i = max(0, i - 1)
                break
        else:
            active_i = len(words) - 1

    f = font(46)
    gap = 14
    stroke_pad = 8  # stroke_width bleeds a few px beyond textlength() on each glyph
    max_w = W - 2 * MARGIN - 2 * stroke_pad

    def width_of(lo_, hi_):
        c = words[lo_:hi_]
        return sum(draw.textlength(w["word"], font=f) for w in c) + gap * (len(c) - 1)

    lo, hi = active_i, active_i + 1  # window always contains the active word
    while True:
        grew = False
        if lo > 0 and width_of(lo - 1, hi) <= max_w:
            lo -= 1
            grew = True
        if hi < len(words) and width_of(lo, hi + 1) <= max_w:
            hi += 1
            grew = True
        if not grew:
            break

    chunk = words[lo:hi]
    widths = [draw.textlength(w["word"], font=f) for w in chunk]
    total_w = sum(widths) + gap * (len(chunk) - 1)

    x = W / 2 - total_w / 2
    x = max(MARGIN + stroke_pad, min(x, W - MARGIN - stroke_pad - total_w))
    y = SUBTITLE_Y
    for j, w in enumerate(chunk):
        color = ACCENT if (w["start"] <= t < w["end"]) else INK
        draw.text((x, y), w["word"], font=f, fill=color, anchor="lm", stroke_width=2, stroke_fill=(255, 255, 255))
        x += widths[j] + gap

def new_frame(bg=BG):
    img = Image.new("RGB", (W, H), bg)
    return img, ImageDraw.Draw(img)

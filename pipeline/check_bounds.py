"""
Pixel-based safe-margin checker: samples rendered frames across the whole
video and flags any non-background pixel inside the MARGIN-px border on any
edge (the progress bar row is intentionally exempted since it deliberately
spans the top edge).

Usage: python3 check_bounds.py <topic_dir> [step_seconds]
"""
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from lib import W, H, MARGIN, BG
from build import load_topic, build_scene_timeline, render_frame

PROGRESS_BAR_ROWS = (0, 40)  # exempt: intentional full-width top bar

def is_bg(px, tol=6):
    return all(abs(px[i] - BG[i]) <= tol for i in range(3))

def check(topic_dir, step=0.5):
    topic, words_data = load_topic(topic_dir)
    words = words_data["words"]
    timeline = build_scene_timeline(topic, words_data)
    total = words_data["duration"] + 0.7

    violations = []
    t = 0.0
    while t <= total:
        img = render_frame(t, topic, timeline, total, words)
        px = img.load()
        for y in range(H):
            if PROGRESS_BAR_ROWS[0] <= y <= PROGRESS_BAR_ROWS[1]:
                continue
            for x in list(range(0, MARGIN)) + list(range(W - MARGIN, W)):
                if not is_bg(px[x, y]):
                    violations.append((round(t, 2), x, y, px[x, y]))
                    break
        t += step

    return violations, total

if __name__ == "__main__":
    topic_dir = sys.argv[1]
    step = float(sys.argv[2]) if len(sys.argv) > 2 else 0.5
    violations, total = check(topic_dir, step)
    if violations:
        print(f"FOUND {len(violations)} margin violations (video {total:.1f}s):")
        seen_t = set()
        for t, x, y, px in violations:
            if t not in seen_t:
                print(f"  t={t}s x={x} y={y} color={px}")
                seen_t.add(t)
    else:
        print(f"OK: no margin violations across {total:.1f}s")

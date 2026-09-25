"""
Render one topic's video: reads <topic_dir>/topic.json + words.json (already
produced by tts.py) and either:
  - renders the full mp4 (default), muxing voice.mp3 + a couple of light sfx
  - or, with `stills <out.png> t1 t2 ...`, dumps single frames for review

Usage:
  python3 build.py <topic_dir>                    # full render -> topic_dir/output.mp4
  python3 build.py <topic_dir> stills t1 t2 t3 ... # debug stills -> topic_dir/still_<t>.png
"""
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(__file__))
from lib import W, H, FPS, new_frame, subtitles, progress_bar
from scenes import draw_scene

TAIL = 0.7  # extra hold after voice ends, before looping

def load_topic(topic_dir):
    with open(os.path.join(topic_dir, "topic.json")) as f:
        topic = json.load(f)
    with open(os.path.join(topic_dir, "words.json")) as f:
        words_data = json.load(f)
    return topic, words_data

def build_scene_timeline(topic, words_data):
    """Map topic['sentences'] to (kind, start, end) using cumulative word
    counts, since assemble order == words.json order exactly."""
    words = words_data["words"]
    idx = 0
    timeline = []
    for sent in topic["sentences"]:
        n = len(sent["text"].split())
        chunk = words[idx: idx + n]
        assert chunk, f"ran out of words at sentence {sent['kind']!r}"
        start, end = chunk[0]["start"], chunk[-1]["end"]
        timeline.append({"kind": sent["kind"], "start": start, "end": end, "ctx_extra": sent})
        idx += n
    assert idx == len(words), f"word count mismatch: consumed {idx} of {len(words)}"
    return timeline

def render_frame(t, topic, timeline, total, words):
    img, draw = new_frame()
    scene = timeline[-1]
    for s in timeline:
        if s["start"] <= t < s["end"] or (s is timeline[-1] and t >= s["start"]):
            scene = s
            break
    dur = max(0.001, scene["end"] - scene["start"])
    p = (t - scene["start"]) / dur
    ctx = dict(topic)
    ctx.update(scene["ctx_extra"])
    t0 = -0.5 if scene is timeline[0] and t < 0.05 else scene["start"]
    draw_scene(draw, img, scene["kind"], p, ctx)
    subtitles(draw, words, min(t, words[-1]["end"]))
    progress_bar(draw, t, total)
    return img

def render_video(topic_dir):
    import imageio_ffmpeg
    topic, words_data = load_topic(topic_dir)
    words = words_data["words"]
    timeline = build_scene_timeline(topic, words_data)
    total = words_data["duration"] + TAIL

    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    out_path = os.path.join(topic_dir, "output.mp4")
    voice_path = os.path.join(topic_dir, "voice.mp3")

    n_frames = int(total * FPS) + 1
    cmd = [
        ffmpeg, "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", voice_path,
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "veryfast", "-crf", "20",
        "-af", "apad", "-c:a", "aac", "-b:a", "128k",
        "-t", f"{total:.3f}",
        out_path,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    for i in range(n_frames):
        t = i / FPS
        img = render_frame(t, topic, timeline, total, words)
        proc.stdin.write(img.tobytes())
    proc.stdin.close()
    err = proc.stderr.read().decode(errors="ignore")
    ret = proc.wait()
    if ret != 0:
        raise RuntimeError(f"ffmpeg failed:\n{err[-3000:]}")
    return out_path, total

def render_stills(topic_dir, timestamps):
    topic, words_data = load_topic(topic_dir)
    words = words_data["words"]
    timeline = build_scene_timeline(topic, words_data)
    total = words_data["duration"] + TAIL
    paths = []
    for t in timestamps:
        img = render_frame(float(t), topic, timeline, total, words)
        p = os.path.join(topic_dir, f"still_{float(t):.2f}.png")
        img.save(p)
        paths.append(p)
    return paths

if __name__ == "__main__":
    topic_dir = sys.argv[1]
    if len(sys.argv) > 2 and sys.argv[2] == "stills":
        ts = sys.argv[3:]
        paths = render_stills(topic_dir, ts)
        print("\n".join(paths))
    else:
        out_path, total = render_video(topic_dir)
        print(f"rendered {out_path} ({total:.1f}s)")

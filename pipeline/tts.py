"""
Offline TTS + word-level timing generator using espeak-ng.

Network TTS (gTTS, edge-tts) is not reachable from this sandbox (org egress
policy blocks translate.google.com; WebSocket upgrades are not proxied at
all), so we use the offline espeak-ng engine instead. This is explicitly a
placeholder voice per the pipeline spec -- the end user re-records real
narration later.

Word timing technique (no forced-alignment model available offline):
we synthesize increasing prefixes of the script ("w1", "w1 w2", "w1 w2 w3", ...)
and take the duration deltas as per-word durations, then synthesize the full
sentence once for the actual audio track and rescale the cumulative prefix
timeline so it sums exactly to the true rendered duration.
"""
import json
import os
import subprocess
import sys
import wave

ESPEAK = "espeak-ng"
VOICE = "en-us+m3"
SPEED = 165   # words per minute
PITCH = 42

def _wav_duration(path):
    with wave.open(path, "rb") as w:
        return w.getnframes() / float(w.getframerate())

def _synth(text, out_wav):
    subprocess.run(
        [ESPEAK, "-v", VOICE, "-s", str(SPEED), "-p", str(PITCH), "-w", out_wav, text],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )

def _clean(word):
    return word.strip(".,!?\"'();:").strip()

def generate_voice(script_text, out_dir, tmp_dir=None):
    os.makedirs(out_dir, exist_ok=True)
    tmp_dir = tmp_dir or os.path.join(out_dir, "_tts_tmp")
    os.makedirs(tmp_dir, exist_ok=True)

    words = script_text.split()
    assert words, "empty script"

    cum = [0.0]
    for k in range(1, len(words) + 1):
        prefix_wav = os.path.join(tmp_dir, f"prefix_{k}.wav")
        _synth(" ".join(words[:k]), prefix_wav)
        cum.append(_wav_duration(prefix_wav))
        os.remove(prefix_wav)

    full_wav = os.path.join(out_dir, "voice.wav")
    _synth(script_text, full_wav)
    total_duration = _wav_duration(full_wav)

    raw_total = cum[-1]
    scale = total_duration / raw_total if raw_total > 0 else 1.0

    entries = []
    for i, w in enumerate(words):
        start = cum[i] * scale
        end = cum[i + 1] * scale
        entries.append({"word": _clean(w), "raw": w, "start": round(start, 3), "end": round(end, 3)})

    # convert to mp3 for the deliverable, keep wav for internal use
    mp3_path = os.path.join(out_dir, "voice.mp3")
    import imageio_ffmpeg
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    subprocess.run([ffmpeg, "-y", "-i", full_wav, "-codec:a", "libmp3lame", "-qscale:a", "4", mp3_path],
                    check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    with open(os.path.join(out_dir, "words.json"), "w") as f:
        json.dump({"duration": round(total_duration, 3), "words": entries}, f, indent=2)

    with open(os.path.join(out_dir, "timings.txt"), "w") as f:
        for e in entries:
            f.write(f"{e['start']:.3f}\t{e['end']:.3f}\t{e['word']}\n")

    try:
        import shutil
        shutil.rmtree(tmp_dir)
    except OSError:
        pass

    return total_duration, entries

if __name__ == "__main__":
    script_path = sys.argv[1]
    out_dir = sys.argv[2]
    with open(script_path) as f:
        text = f.read().strip()
    dur, entries = generate_voice(text, out_dir)
    print(f"duration={dur:.2f}s words={len(entries)}")

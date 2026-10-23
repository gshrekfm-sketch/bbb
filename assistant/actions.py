"""Действия на ПК. Всё локально, без интернета (кроме открытия самих сайтов)."""
import datetime
import difflib
import platform
import re
import subprocess
import webbrowser
from urllib.parse import quote_plus

from data import APPS, BROWSERS, OPEN, SEARCH, SITES, FILLER
from model import tokenize

OS = platform.system().lower()
STOP = set(" ".join(OPEN + SEARCH + FILLER).split()) | {"в", "на", "мне", "про", "и", "сети", "интернете", "интернет"}


def _best(text, table):
    """Найти в тексте самый похожий вариант названия (с учётом опечаток). -> (ключ, балл)"""
    words, best = tokenize(text), (None, 0.0)
    for key, names in table.items():
        for name in names:
            n = len(name.split())
            for i in range(len(words) - n + 1):
                s = difflib.SequenceMatcher(None, " ".join(words[i:i + n]), name).ratio()
                if s > best[1]:
                    best = (key, s)
    return best if best[1] >= 0.75 else (None, best[1])


def _run(cmd, dry):
    print(f"  -> {cmd}")
    if not dry:
        subprocess.Popen(cmd, shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def _volume(kind, dry):
    cmds = {
        "windows": {"up": "powershell -c \"(New-Object -ComObject WScript.Shell).SendKeys([char]175)\"",
                    "down": "powershell -c \"(New-Object -ComObject WScript.Shell).SendKeys([char]174)\"",
                    "mute": "powershell -c \"(New-Object -ComObject WScript.Shell).SendKeys([char]173)\""},
        "darwin": {"up": "osascript -e 'set volume output volume ((output volume of (get volume settings)) + 10)'",
                   "down": "osascript -e 'set volume output volume ((output volume of (get volume settings)) - 10)'",
                   "mute": "osascript -e 'set volume output muted not (output muted of (get volume settings))'"},
        "linux": {"up": "pactl set-sink-volume @DEFAULT_SINK@ +10%", "down": "pactl set-sink-volume @DEFAULT_SINK@ -10%",
                  "mute": "pactl set-sink-mute @DEFAULT_SINK@ toggle"},
    }
    _run(cmds[OS][kind], dry)


def execute(intent, text, dry=False):
    """Выполнить команду. Возвращает ответ ассистента."""
    if intent == "open_browser":
        name, _ = _best(text, BROWSERS)
        url = "https://www.google.com"
        print(f"  -> открыть браузер {name or 'по умолчанию'}: {url}")
        if not dry:
            try:
                (webbrowser.get(name) if name else webbrowser).open(url)
            except webbrowser.Error:
                webbrowser.open(url)
        return "Открываю браузер."
    if intent == "open_site":
        url, _ = _best(text, SITES)
        if not url:
            return "Какой сайт открыть?"
        print(f"  -> {url}")
        if not dry:
            webbrowser.open(url)
        return f"Открываю {url.split('//')[1]}."
    if intent == "open_app":
        app, _ = _best(text, {k: v[0] for k, v in APPS.items()})
        if not app:
            return "Какую программу открыть?"
        _run(APPS[app][1][OS], dry)
        return f"Запускаю {app}."
    if intent == "search":
        q = " ".join(w for w in tokenize(text) if w not in STOP)
        if not q:
            return "Что искать?"
        url = "https://www.google.com/search?q=" + quote_plus(q)
        print(f"  -> {url}")
        if not dry:
            webbrowser.open(url)
        return f"Ищу: {q}"
    if intent in ("volume_up", "volume_down", "mute"):
        _volume({"volume_up": "up", "volume_down": "down", "mute": "mute"}[intent], dry)
        return "Готово."
    if intent == "time":
        return "Сейчас " + datetime.datetime.now().strftime("%H:%M")
    return "Не поняла."

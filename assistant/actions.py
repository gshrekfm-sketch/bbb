"""Действия на ПК. Всё локально, без интернета (кроме открытия самих сайтов)."""
import ast
import datetime
import difflib
import operator
import os
import platform
import random
import subprocess
import threading
import webbrowser
from pathlib import Path
from urllib.parse import quote_plus

from data import APPS, BROWSERS, FILLER, FOLDERS, NOTES, OPEN, SEARCH, SITES
from model import tokenize

OS = platform.system().lower()
HERE = Path(__file__).resolve().parent
PS = 'powershell -NoProfile -Command "{}"'
SENDKEY = PS.format("(New-Object -ComObject WScript.Shell).SendKeys([char]{})")
OSA = "osascript -e '{}'"

# команды управления системой: имя -> {ОС: shell-команда}
SYSTEM = {
    "volume_up": {"windows": SENDKEY.format(175), "linux": "pactl set-sink-volume @DEFAULT_SINK@ +10%",
                  "darwin": OSA.format("set volume output volume ((output volume of (get volume settings)) + 10)")},
    "volume_down": {"windows": SENDKEY.format(174), "linux": "pactl set-sink-volume @DEFAULT_SINK@ -10%",
                    "darwin": OSA.format("set volume output volume ((output volume of (get volume settings)) - 10)")},
    "mute": {"windows": SENDKEY.format(173), "linux": "pactl set-sink-mute @DEFAULT_SINK@ toggle",
             "darwin": OSA.format("set volume output muted not (output muted of (get volume settings))")},
    "brightness_up": {"windows": PS.format("$b=(Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightness).CurrentBrightness;"
                                           "(Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightnessMethods).WmiSetBrightness(1,[math]::Min(100,$b+10))"),
                      "linux": "brightnessctl set +10%", "darwin": OSA.format('tell application "System Events" to key code 144')},
    "brightness_down": {"windows": PS.format("$b=(Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightness).CurrentBrightness;"
                                             "(Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightnessMethods).WmiSetBrightness(1,[math]::Max(0,$b-10))"),
                        "linux": "brightnessctl set 10%-", "darwin": OSA.format('tell application "System Events" to key code 145')},
    "play_pause": {"windows": SENDKEY.format(179), "linux": "playerctl play-pause",
                   "darwin": OSA.format('tell application "Music" to playpause')},
    "next_track": {"windows": SENDKEY.format(176), "linux": "playerctl next",
                   "darwin": OSA.format('tell application "Music" to next track')},
    "prev_track": {"windows": SENDKEY.format(177), "linux": "playerctl previous",
                   "darwin": OSA.format('tell application "Music" to previous track')},
    "screenshot": {"windows": "start ms-screenclip:", "linux": "gnome-screenshot -i || scrot",
                   "darwin": "screencapture -i ~/Desktop/screenshot_$(date +%s).png"},
    "lock": {"windows": "rundll32.exe user32.dll,LockWorkStation", "linux": "loginctl lock-session",
             "darwin": "pmset displaysleepnow"},
    "minimize": {"windows": PS.format("(New-Object -ComObject Shell.Application).MinimizeAll()"),
                 "linux": "xdotool key super+d",
                 "darwin": OSA.format('tell application "System Events" to keystroke "m" using {command down, option down}')},
    "close_window": {"windows": PS.format("(New-Object -ComObject WScript.Shell).SendKeys('%{F4}')"),
                     "linux": "xdotool key alt+F4",
                     "darwin": OSA.format('tell application "System Events" to keystroke "w" using command down')},
    "shutdown": {"windows": "shutdown /s /t 5", "linux": "systemctl poweroff",
                 "darwin": OSA.format('tell app "System Events" to shut down')},
    "restart": {"windows": "shutdown /r /t 5", "linux": "systemctl reboot",
                "darwin": OSA.format('tell app "System Events" to restart')},
    "sleep": {"windows": "rundll32.exe powrprof.dll,SetSuspendState 0,1,0", "linux": "systemctl suspend",
              "darwin": "pmset sleepnow"},
}
DANGEROUS = {"shutdown", "restart", "sleep"}  # перед выполнением спрашиваем подтверждение

JOKES = ["Программист ложится спать, ставит рядом два стакана: один с водой — если захочет пить, второй пустой — если не захочет.",
         "Почему программисты путают Хэллоуин и Рождество? Потому что 31 Oct = 25 Dec.",
         "— Алло, это техподдержка? — Да. — А вы пробовали выключить и включить? — Это я вам хотел сказать.",
         "Работает — не трогай. Не работает — тоже не трогай, это фича.",
         "Нейросеть — это когда очень много простого умножения выдаёт себя за мышление.",
         "Заходит байт в бар и говорит: «Налейте мне, я уже бит».",
         "Оптимист видит стакан наполовину полным, программист — что стакан в два раза больше, чем нужно."]
HELP = ("Умею: открыть браузер / сайт / программу / папку; найти в интернете или на ютубе; громкость и яркость; "
        "пауза, следующий и прошлый трек; скриншот; заблокировать, свернуть или закрыть окно; выключить, "
        "перезагрузить, усыпить ПК; время и дата; таймер; посчитать; записать заметку; анекдот.")

WORDNUM = {"ноль": 0, "один": 1, "одну": 1, "два": 2, "две": 2, "три": 3, "четыре": 4, "пять": 5, "шесть": 6,
           "семь": 7, "восемь": 8, "девять": 9, "десять": 10, "одиннадцать": 11, "двенадцать": 12,
           "тринадцать": 13, "четырнадцать": 14, "пятнадцать": 15, "шестнадцать": 16, "семнадцать": 17,
           "восемнадцать": 18, "девятнадцать": 19, "двадцать": 20, "тридцать": 30, "сорок": 40, "пятьдесят": 50,
           "шестьдесят": 60, "семьдесят": 70, "восемьдесят": 80, "девяносто": 90, "сто": 100}
MONTHS = ["января", "февраля", "марта", "апреля", "мая", "июня", "июля", "августа", "сентября", "октября", "ноября", "декабря"]
DAYS = ["понедельник", "вторник", "среда", "четверг", "пятница", "суббота", "воскресенье"]
LEAD = set(" ".join(OPEN + SEARCH + FILLER).split()) | {"в", "на", "мне", "про", "интернете", "сети", "ютубе", "видео", "ролик"}
NOTE_LEAD = {"запиши", "запомни", "заметка", "заметку", "заметки", "добавь", "в", "напиши", "не", "забудь", "сделай", "что"}


def numbers(tokens):
    """Достать числа из слов: ['сорок','пять','минут'] -> [45]; цифры тоже."""
    out, cur = [], None
    for t in tokens:
        if t.isdigit():
            if cur is not None: out.append(cur); cur = None
            out.append(int(t))
        elif t in WORDNUM:
            cur = (cur or 0) + WORDNUM[t]
        elif cur is not None:
            out.append(cur); cur = None
    if cur is not None:
        out.append(cur)
    return out


def _best(text, table, cutoff=0.75):
    """Самый похожий на текст вариант названия (с учётом опечаток) -> ключ или None."""
    words, best = tokenize(text), (None, 0.0)
    for key, names in table.items():
        for name in names:
            n = len(name.split())
            for i in range(len(words) - n + 1):
                s = difflib.SequenceMatcher(None, " ".join(words[i:i + n]), name).ratio()
                if s > best[1]:
                    best = (key, s)
    return best[0] if best[1] >= cutoff else None


def _strip_lead(text, lead):
    w = tokenize(text)
    while w and w[0] in lead:
        w.pop(0)
    return " ".join(w)


def _run(cmd, dry):
    print(f"  -> {cmd}")
    if not dry:
        subprocess.Popen(cmd, shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def _open_path(path, dry):
    print(f"  -> открыть {path}")
    if dry:
        return
    if OS == "windows":
        os.startfile(path)
    else:
        subprocess.Popen(["open" if OS == "darwin" else "xdg-open", str(path)],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def _open_url(url, dry):
    print(f"  -> {url}")
    if not dry:
        webbrowser.open(url)


_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}


def _eval(node):
    if isinstance(node, ast.Expression):
        return _eval(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval(node.left), _eval(node.right))
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        return -_eval(node.operand)
    raise ValueError


def calc(text):
    toks, expr, skip_na = tokenize(text.replace("*", " умножить ").replace("+", " плюс ").replace("/", " разделить ")
                                   .replace(" - ", " минус ")), [], False
    sym = {"плюс": "+", "минус": "-", "умножить": "*", "помножить": "*", "умножь": "*", "х": "*", "x": "*",
           "разделить": "/", "поделить": "/", "подели": "/", "раздели": "/"}
    seq = []
    for t in toks:
        if t == "на" and seq and seq[-1] in sym.values():
            continue
        seq.append(sym.get(t, t))
    # склеиваем слова-числа в числа
    i = 0
    while i < len(seq):
        if seq[i] in ("+", "-", "*", "/"):
            expr.append(seq[i]); i += 1
        else:
            j = i
            while j < len(seq) and seq[j] not in ("+", "-", "*", "/"):
                j += 1
            n = numbers(seq[i:j])
            if n:
                expr.append(str(n[0]))
            i = j
    try:
        val = _eval(ast.parse(" ".join(expr), mode="eval"))
    except (ValueError, SyntaxError, ZeroDivisionError):
        return None
    return int(val) if float(val).is_integer() else round(val, 4)


def _timer(text, dry):
    toks = tokenize(text)
    nums = numbers(toks)
    if not nums:
        return "На сколько поставить таймер?"
    n = nums[0]
    if any(t.startswith("сек") for t in toks):
        sec, name = n, "сек"
    elif any(t.startswith("час") for t in toks):
        sec, name = n * 3600, "ч"
    else:
        sec, name = n * 60, "мин"
    if not dry:
        threading.Timer(sec, lambda: print(f"\a\n⏰ Таймер на {n} {name} сработал!\n> ", end="", flush=True)).start()
    return f"Таймер на {n} {name} запущен."


def execute(intent, text, dry=False):
    """Выполнить команду. Возвращает ответ ассистента."""
    if intent == "open_browser":
        name = _best(text, BROWSERS)
        url = "https://www.google.com"
        print(f"  -> браузер {name or 'по умолчанию'}: {url}")
        if not dry:
            try:
                (webbrowser.get(name) if name else webbrowser).open(url)
            except webbrowser.Error:
                webbrowser.open(url)
        return "Открываю браузер."
    if intent == "open_site":
        url = _best(text, SITES)
        if not url:
            return "Какой сайт открыть?"
        _open_url(url, dry)
        return f"Открываю {url.split('//')[1]}."
    if intent == "open_app":
        app = _best(text, {k: v[0] for k, v in APPS.items()})
        if not app:
            return "Какую программу открыть?"
        _run(APPS[app][1][OS], dry)
        return f"Запускаю {app}."
    if intent == "open_folder":
        folder = _best(text, FOLDERS)
        if not folder:
            return "Какую папку открыть?"
        _open_path(Path.home() / folder, dry)
        return f"Открываю {folder}."
    if intent in ("search", "search_youtube"):
        q = _strip_lead(text, LEAD)
        if not q:
            return "Что искать?"
        if intent == "search_youtube":
            _open_url("https://www.youtube.com/results?search_query=" + quote_plus(q), dry)
        else:
            _open_url("https://www.google.com/search?q=" + quote_plus(q), dry)
        return f"Ищу: {q}"
    if intent in SYSTEM:
        _run(SYSTEM[intent][OS], dry)
        return "Готово."
    if intent == "time":
        return "Сейчас " + datetime.datetime.now().strftime("%H:%M")
    if intent == "date":
        d = datetime.date.today()
        return f"Сегодня {DAYS[d.weekday()]}, {d.day} {MONTHS[d.month - 1]} {d.year} года."
    if intent == "timer":
        return _timer(text, dry)
    if intent == "calc":
        v = calc(text)
        return f"Будет {v}." if v is not None else "Не смогла посчитать."
    if intent == "note":
        note = _strip_lead(text, NOTE_LEAD)
        if not note:
            return "Что записать?"
        if not dry:
            with open(HERE / "notes.txt", "a", encoding="utf-8") as f:
                f.write(f"{datetime.datetime.now():%Y-%m-%d %H:%M}  {note}\n")
        return f"Записала: {note}"
    if intent == "joke":
        return random.choice(JOKES)
    if intent == "help":
        return HELP
    return "Не поняла."

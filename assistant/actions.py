"""Действия на ПК. Всё локально, без интернета (кроме открытия самих сайтов)."""
import ast
import datetime
import difflib
import operator
import os
import platform
import random
import re
import shutil
import socket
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
def _win(k):
    return PS.format(f"(New-Object -ComObject WScript.Shell).SendKeys('{k}')")


def _mac(key, mods="command down"):
    return OSA.format(f'tell application "System Events" to keystroke "{key}" using {{{mods}}}')


SYSTEM.update({
    "switch_window": {"windows": _win("%{TAB}"), "linux": "xdotool key alt+Tab", "darwin": _mac("\t")},
    "new_tab": {"windows": _win("^t"), "linux": "xdotool key ctrl+t", "darwin": _mac("t")},
    "close_tab": {"windows": _win("^w"), "linux": "xdotool key ctrl+w", "darwin": _mac("w")},
    "refresh": {"windows": _win("{F5}"), "linux": "xdotool key F5", "darwin": _mac("r")},
    "fullscreen": {"windows": _win("{F11}"), "linux": "xdotool key F11", "darwin": _mac("f", "control down, command down")},
    "copy": {"windows": _win("^c"), "linux": "xdotool key ctrl+c", "darwin": _mac("c")},
    "paste": {"windows": _win("^v"), "linux": "xdotool key ctrl+v", "darwin": _mac("v")},
    "undo": {"windows": _win("^z"), "linux": "xdotool key ctrl+z", "darwin": _mac("z")},
    "save": {"windows": _win("^s"), "linux": "xdotool key ctrl+s", "darwin": _mac("s")},
})
DANGEROUS = {"shutdown", "restart", "sleep"}  # перед выполнением спрашиваем подтверждение

JOKES = ["Программист ложится спать, ставит рядом два стакана: один с водой — если захочет пить, второй пустой — если не захочет.",
         "Почему программисты путают Хэллоуин и Рождество? Потому что 31 Oct = 25 Dec.",
         "— Алло, это техподдержка? — Да. — А вы пробовали выключить и включить? — Это я вам хотел сказать.",
         "Работает — не трогай. Не работает — тоже не трогай, это фича.",
         "Нейросеть — это когда очень много простого умножения выдаёт себя за мышление.",
         "Заходит байт в бар и говорит: «Налейте мне, я уже бит».",
         "Оптимист видит стакан наполовину полным, программист — что стакан в два раза больше, чем нужно."]
HELP = ("Умею: открыть браузер / сайт / программу / папку; найти в интернете или на ютубе; громкость и яркость; "
        "пауза, следующий и прошлый трек; скриншот; заблокировать, свернуть, закрыть, переключить окно; "
        "вкладки, обновить страницу, на весь экран, копировать, вставить, отменить, сохранить; "
        "выключить, перезагрузить, усыпить ПК; время и дата; таймер и будильник; посчитать; перевести единицы; "
        "заметки; заряд, место на диске, IP; монетка и кубик; анекдот.")

WORDNUM = {"ноль": 0, "один": 1, "одну": 1, "два": 2, "две": 2, "три": 3, "четыре": 4, "пять": 5, "шесть": 6,
           "семь": 7, "восемь": 8, "девять": 9, "десять": 10, "одиннадцать": 11, "двенадцать": 12,
           "тринадцать": 13, "четырнадцать": 14, "пятнадцать": 15, "шестнадцать": 16, "семнадцать": 17,
           "восемнадцать": 18, "девятнадцать": 19, "двадцать": 20, "тридцать": 30, "сорок": 40, "пятьдесят": 50,
           "шестьдесят": 60, "семьдесят": 70, "восемьдесят": 80, "девяносто": 90, "сто": 100}
MONTHS = ["января", "февраля", "марта", "апреля", "мая", "июня", "июля", "августа", "сентября", "октября", "ноября", "декабря"]
DAYS = ["понедельник", "вторник", "среда", "четверг", "пятница", "суббота", "воскресенье"]
LEAD = set(" ".join(OPEN + SEARCH + FILLER).split()) | {"в", "на", "мне", "про", "интернете", "сети", "ютубе", "видео", "ролик"}
NOTE_LEAD = {"запиши", "запомни", "заметка", "заметку", "заметки", "добавь", "в", "напиши", "не", "забудь", "сделай", "что"}


class Ask(str):
    """Ответ-уточнение: следующая фраза пользователя обрабатывается той же командой без классификации."""
    def __new__(cls, text, intent):
        o = super().__new__(cls, text)
        o.intent = intent
        return o


TIMERS = []
DOMAIN = re.compile(r"\b([a-z0-9-]+(?:\.[a-z0-9-]+)*\.(?:com|ru|org|net|io|dev|app|me|рф|ua|by|kz|info|tv|su))(/\S*)?", re.I)


def numbers(tokens):
    """Достать числа из слов: ['сорок','пять','минут'] -> [45]; 'семь тридцать' -> [7, 30]; цифры тоже."""
    out, cur = [], None
    for t in tokens:
        if t.isdigit():
            if cur is not None: out.append(cur); cur = None
            out.append(int(t))
        elif t in WORDNUM:
            v = WORDNUM[t]
            if cur is not None and ((cur >= 20 and cur % 10 == 0 and cur < 100 and v < 10) or (cur == 100 and v < 100)):
                cur += v
            else:
                if cur is not None: out.append(cur)
                cur = v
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


def _schedule(sec, msg, dry):
    if dry:
        return
    t = threading.Timer(sec, lambda: print(f"\a\n⏰ {msg}\n> ", end="", flush=True))
    t.daemon = True
    t.start()
    TIMERS.append(t)


def _timer(text, dry):
    toks = tokenize(text)
    nums = numbers(toks)
    if "полчаса" in toks:
        sec, name, n = 1800, "мин", 30
    elif not nums:
        return Ask("На сколько поставить таймер?", "timer")
    else:
        n = nums[0]
        if any(t.startswith("сек") for t in toks):
            sec, name = n, "сек"
        elif any(t.startswith("час") for t in toks):
            sec, name = n * 3600, "ч"
        else:
            sec, name = n * 60, "мин"
    _schedule(sec, f"Таймер на {n} {name} сработал!", dry)
    return f"Таймер на {n} {name} запущен."


def _alarm(text, dry):
    toks = tokenize(text)
    nums = numbers([t for t in toks if t not in ("в", "на")])
    if not nums:
        return Ask("На какое время поставить будильник?", "alarm")
    h, m = nums[0], (nums[1] if len(nums) > 1 else 0)
    if any(t in ("вечера", "дня", "ночи") for t in toks) and h < 12:
        h += 12
    if not (0 <= h < 24 and 0 <= m < 60):
        return Ask("Не поняла время. На какое поставить будильник?", "alarm")
    now = datetime.datetime.now()
    when = now.replace(hour=h, minute=m, second=0, microsecond=0)
    if when <= now:
        when += datetime.timedelta(days=1)
    _schedule((when - now).total_seconds(), f"Будильник на {h:02d}:{m:02d}!", dry)
    return f"Будильник на {h:02d}:{m:02d} поставлен."


# единицы: основа слова -> (название, группа, множитель к базе)
UNIT_STEMS = [("километр", "км", "len", 1000), ("сантиметр", "см", "len", 0.01), ("метр", "м", "len", 1),
              ("мил", "миль", "len", 1609.344), ("фут", "футов", "len", 0.3048), ("дюйм", "дюймов", "len", 0.0254),
              ("килограмм", "кг", "mass", 1), ("кило", "кг", "mass", 1), ("грамм", "г", "mass", 0.001),
              ("фунт", "фунтов", "mass", 0.45359237), ("литр", "л", "vol", 1), ("галлон", "галлонов", "vol", 3.78541),
              ("цельси", "°C", "temp", 0), ("фаренгейт", "°F", "temp", 0)]


def _convert(text):
    toks = tokenize(text)
    nums = numbers(toks)
    units = []
    for t in toks:
        for stem, name, grp, k in UNIT_STEMS:
            if t.startswith(stem):
                units.append((name, grp, k)); break
    if not nums or len(units) < 2:
        return "Скажи, например: переведи 5 километров в мили."
    (n1, g1, k1), (n2, g2, k2), n = units[0], units[1], nums[0]
    if g1 != g2:
        return "Эти единицы нельзя перевести друг в друга."
    if g1 == "temp":
        v = n * 9 / 5 + 32 if n1 == "°C" else (n - 32) * 5 / 9
    else:
        v = n * k1 / k2
    return f"{n} {n1} = {round(v, 3):g} {n2}"


def _random(text):
    toks = tokenize(text)
    if any(t.startswith(("монет", "орел", "решк")) for t in toks):
        return "Орёл." if random.random() < 0.5 else "Решка."
    if any(t.startswith(("кубик", "кост")) for t in toks):
        return f"Выпало {random.randint(1, 6)}."
    nums = numbers(toks)
    lo, hi = (min(nums[:2]), max(nums[:2])) if len(nums) >= 2 else (1, 100)
    return f"Выпало {random.randint(lo, hi)}."


def _battery():
    try:
        if OS == "linux":
            caps = sorted(Path("/sys/class/power_supply").glob("BAT*/capacity"))
            return f"Заряд {caps[0].read_text().strip()}%." if caps else "Батареи нет."
        cmd = ('powershell -NoProfile -Command "(Get-CimInstance Win32_Battery).EstimatedChargeRemaining"'
               if OS == "windows" else "pmset -g batt")
        out = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=10).stdout.strip()
        m = re.search(r"\d+", out)
        return f"Заряд {m.group()}%." if m else "Не вижу батарею."
    except (OSError, subprocess.SubprocessError):
        return "Не удалось узнать заряд."


def _ip():
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sk:
            sk.connect(("10.255.255.255", 1))  # пакеты не отправляются, нужен только выбор интерфейса
            return f"Твой локальный IP: {sk.getsockname()[0]}"
    except OSError:
        return "Сеть недоступна."


def _open_site(text, dry):
    m = DOMAIN.search(text.lower())
    if m:  # назвали адрес: «открой example.com»
        url = "https://" + m.group(1) + (m.group(2) or "")
        _open_url(url, dry)
        return f"Открываю {m.group(1)}."
    url = _best(text, SITES)
    if not url:
        return Ask("Какой сайт открыть?", "open_site")
    _open_url(url, dry)
    return f"Открываю {url.split('//')[1]}."


def execute(intent, text, dry=False):
    """Выполнить команду. Возвращает ответ; если не хватает данных, вернёт Ask(...) с уточняющим вопросом."""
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
        return _open_site(text, dry)
    if intent == "open_app":
        app = _best(text, {k: v[0] for k, v in APPS.items()})
        if not app:
            return Ask("Какую программу открыть?", "open_app")
        _run(APPS[app][1][OS], dry)
        return f"Запускаю {app}."
    if intent == "open_folder":
        folder = _best(text, FOLDERS)
        if not folder:
            return Ask("Какую папку открыть?", "open_folder")
        _open_path(Path.home() / folder, dry)
        return f"Открываю {folder}."
    if intent in ("search", "search_youtube"):
        q = _strip_lead(text, LEAD)
        if not q:
            return Ask("Что искать?", intent)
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
    if intent == "alarm":
        return _alarm(text, dry)
    if intent == "cancel_timer":
        n = sum(t.is_alive() for t in TIMERS)
        for t in TIMERS:
            t.cancel()
        TIMERS.clear()
        return f"Отменила таймеров: {n}." if n else "Активных таймеров нет."
    if intent == "calc":
        v = calc(text)
        return f"Будет {v}." if v is not None else Ask("Не смогла посчитать. Назови пример ещё раз.", "calc")
    if intent == "convert":
        return _convert(text)
    if intent == "random":
        return _random(text)
    if intent == "note":
        note = _strip_lead(text, NOTE_LEAD)
        if not note:
            return Ask("Что записать?", "note")
        if not dry:
            with open(HERE / "notes.txt", "a", encoding="utf-8") as f:
                f.write(f"{datetime.datetime.now():%Y-%m-%d %H:%M}  {note}\n")
        return f"Записала: {note}"
    if intent == "read_notes":
        p = HERE / "notes.txt"
        lines = p.read_text(encoding="utf-8").splitlines()[-5:] if p.exists() else []
        return "Последние заметки:\n  " + "\n  ".join(lines) if lines else "Заметок пока нет."
    if intent == "battery":
        return _battery()
    if intent == "disk_space":
        u = shutil.disk_usage(Path.home())
        return f"Свободно {u.free / 2**30:.1f} ГБ из {u.total / 2**30:.1f} ГБ."
    if intent == "ip_address":
        return _ip()
    if intent == "joke":
        return random.choice(JOKES)
    if intent == "help":
        return HELP
    replies = {"greet": ["Привет!", "Здравствуй!", "Привет, чем помочь?"], "thanks": ["Пожалуйста!", "Рада помочь!"],
               "bye": ["До встречи!", "Пока!"], "how_are_you": ["Всё отлично, готова помогать.", "Хорошо, работаю."],
               "about": ["Я твой офлайн-ассистент: маленькая нейросеть, которая работает без интернета на твоём ПК."]}
    if intent in replies:
        return random.choice(replies[intent])
    return "Не поняла."

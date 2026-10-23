"""Действия на ПК. Всё локально, без интернета (кроме открытия самих сайтов)."""
import ast
import base64
import datetime
import difflib
import getpass
import operator
import os
import platform
import random
import re
import shlex
import shutil
import socket
import subprocess
import threading
import time
import webbrowser
from pathlib import Path
from urllib.parse import quote_plus

from data import CLOSE, FILLER, OPEN, SEARCH
from model import tokenize
from registry import APPS, FOLDERS, SEARCH_ON, SETTINGS, SHORTCUTS, SITES, SMALLTALK

OS = platform.system().lower()
HERE = Path(__file__).resolve().parent
NO_SUPPORT = "На этой системе это не поддерживается."


class Ask(str):
    """Ответ-уточнение: следующая фраза пользователя обрабатывается той же командой без классификации."""
    def __new__(cls, text, intent):
        o = super().__new__(cls, text)
        o.intent = intent
        return o


TIMERS = []
DOMAIN = re.compile(r"\b([a-z0-9-]+(?:\.[a-z0-9-]+)*\.(?:com|ru|org|net|io|dev|app|me|рф|ua|by|kz|info|tv|su))(/\S*)?", re.I)

# ------------------------------------------------------------------ нажатие клавиш (Windows / Linux / macOS)
VK = {"ctrl": 0x11, "shift": 0x10, "alt": 0x12, "win": 0x5B, "enter": 0x0D, "esc": 0x1B, "tab": 0x09, "space": 0x20,
      "backspace": 0x08, "delete": 0x2E, "left": 0x25, "up": 0x26, "right": 0x27, "down": 0x28, "home": 0x24, "end": 0x23,
      "pageup": 0x21, "pagedown": 0x22, "plus": 0xBB, "minus": 0xBD, ".": 0xBE, "/": 0xBF, "`": 0xC0}
VK.update({f"F{i}": 0x6F + i for i in range(1, 13)})
EXTENDED = {0x25, 0x26, 0x27, 0x28, 0x24, 0x23, 0x21, 0x22, 0x2E}
XDO = {"ctrl": "ctrl", "shift": "shift", "alt": "alt", "win": "super", "enter": "Return", "esc": "Escape", "tab": "Tab",
       "space": "space", "backspace": "BackSpace", "delete": "Delete", "left": "Left", "up": "Up", "right": "Right",
       "down": "Down", "home": "Home", "end": "End", "pageup": "Prior", "pagedown": "Next", "plus": "plus",
       "minus": "minus", ".": "period", "/": "slash", "`": "grave"}
MAC_CODE = {"enter": 36, "esc": 53, "tab": 48, "space": 49, "backspace": 51, "delete": 117, "left": 123, "right": 124,
            "down": 125, "up": 126, "home": 115, "end": 119, "pageup": 116, "pagedown": 121,
            "F1": 122, "F2": 120, "F3": 99, "F4": 118, "F5": 96, "F6": 97, "F7": 98, "F8": 100, "F9": 101, "F10": 109,
            "F11": 103, "F12": 111}
MAC_MOD = {"ctrl": "command down", "alt": "option down", "shift": "shift down", "win": "control down"}
MODS = ("ctrl", "shift", "alt", "win")


def ps(script):
    """PowerShell-скрипт без проблем с кавычками (EncodedCommand)."""
    return "powershell -NoProfile -EncodedCommand " + base64.b64encode(script.encode("utf-16-le")).decode()


KEYB = ("Add-Type -Name K -Namespace W -MemberDefinition "
        "'[DllImport(\"user32.dll\")] public static extern void keybd_event(byte b, byte s, uint f, int e);'\n")


def _win_keys(steps):
    lines = [KEYB]
    for combo in steps:
        parts = combo.split("+")
        mods = [p for p in parts if p in MODS]
        keys = [p for p in parts if p not in MODS] or [mods.pop()]
        seq = [VK[m] for m in mods] + [VK[k.upper() if k.lower().startswith("f") and k[1:].isdigit() else k] for k in keys]
        for vk in seq:
            lines.append(f"[W.K]::keybd_event({vk},0,{1 if vk in EXTENDED else 0},0)")
        for vk in reversed(seq):
            lines.append(f"[W.K]::keybd_event({vk},0,{3 if vk in EXTENDED else 2},0)")
    return ps("\n".join(lines))


def _mac_keys(steps):
    out = []
    for combo in steps:
        parts = combo.split("+")
        mods = [MAC_MOD[p] for p in parts if p in MODS]
        key = [p for p in parts if p not in MODS][0]
        using = f" using {{{', '.join(mods)}}}" if mods else ""
        if key in MAC_CODE:
            out.append(f'tell application "System Events" to key code {MAC_CODE[key]}{using}')
        else:
            ch = {"plus": "+", "minus": "-"}.get(key, key)
            out.append(f'tell application "System Events" to keystroke "{ch}"{using}')
    return " && ".join(f"osascript -e {shlex.quote(o)}" for o in out)


def keys_command(combo):
    steps = combo.split(";")
    if OS == "windows":
        return _win_keys(steps)
    if OS == "darwin":
        return _mac_keys(steps)
    return " && ".join("xdotool key " + "+".join(XDO.get(p, p) for p in s.split("+")) for s in steps)


def _osa(s):
    return f"osascript -e {shlex.quote(s)}"


def _vol_win(level):  # сначала на ноль (50 нажатий вниз), потом вверх; одно нажатие = 2%
    return ps(KEYB + "1..50 | % { [W.K]::keybd_event(0xAE,0,0,0); [W.K]::keybd_event(0xAE,0,2,0) }\n"
              f"1..{level // 2} | % {{ [W.K]::keybd_event(0xAF,0,0,0); [W.K]::keybd_event(0xAF,0,2,0) }}")


def _bright_win(level):
    return ps(f"(Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightnessMethods).WmiSetBrightness(1,{level})")


def _theme_win(light):
    k = r"HKCU\Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
    return (f'reg add "{k}" /v AppsUseLightTheme /t REG_DWORD /d {light} /f && '
            f'reg add "{k}" /v SystemUsesLightTheme /t REG_DWORD /d {light} /f')


# команды управления системой: имя -> {ОС: shell-команда}; "-" = не поддерживается
SYSTEM = {
    "volume_up": {"windows": ps(KEYB + "[W.K]::keybd_event(0xAF,0,0,0); [W.K]::keybd_event(0xAF,0,2,0)"),
                  "linux": "pactl set-sink-volume @DEFAULT_SINK@ +10%",
                  "darwin": _osa("set volume output volume ((output volume of (get volume settings)) + 10)")},
    "volume_down": {"windows": ps(KEYB + "[W.K]::keybd_event(0xAE,0,0,0); [W.K]::keybd_event(0xAE,0,2,0)"),
                    "linux": "pactl set-sink-volume @DEFAULT_SINK@ -10%",
                    "darwin": _osa("set volume output volume ((output volume of (get volume settings)) - 10)")},
    "mute": {"windows": ps(KEYB + "[W.K]::keybd_event(0xAD,0,0,0); [W.K]::keybd_event(0xAD,0,2,0)"),
             "linux": "pactl set-sink-mute @DEFAULT_SINK@ toggle",
             "darwin": _osa("set volume output muted not (output muted of (get volume settings))")},
    "volume_max": {"windows": _vol_win(100), "linux": "pactl set-sink-volume @DEFAULT_SINK@ 100%",
                   "darwin": _osa("set volume output volume 100")},
    "brightness_up": {"windows": ps("$b=(Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightness).CurrentBrightness;"
                                    "(Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightnessMethods).WmiSetBrightness(1,[math]::Min(100,$b+10))"),
                      "linux": "brightnessctl set +10%", "darwin": "-"},
    "brightness_down": {"windows": ps("$b=(Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightness).CurrentBrightness;"
                                      "(Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightnessMethods).WmiSetBrightness(1,[math]::Max(0,$b-10))"),
                        "linux": "brightnessctl set 10%-", "darwin": "-"},
    "play_pause": {"windows": ps(KEYB + "[W.K]::keybd_event(0xB3,0,0,0); [W.K]::keybd_event(0xB3,0,2,0)"),
                   "linux": "playerctl play-pause", "darwin": _osa('tell application "Music" to playpause')},
    "next_track": {"windows": ps(KEYB + "[W.K]::keybd_event(0xB0,0,0,0); [W.K]::keybd_event(0xB0,0,2,0)"),
                   "linux": "playerctl next", "darwin": _osa('tell application "Music" to next track')},
    "prev_track": {"windows": ps(KEYB + "[W.K]::keybd_event(0xB1,0,0,0); [W.K]::keybd_event(0xB1,0,2,0)"),
                   "linux": "playerctl previous", "darwin": _osa('tell application "Music" to previous track')},
    "screenshot": {"windows": "start ms-screenclip:", "linux": "gnome-screenshot -i || scrot",
                   "darwin": "screencapture -i ~/Desktop/screenshot_$(date +%s).png"},
    "lock": {"windows": "rundll32.exe user32.dll,LockWorkStation", "linux": "loginctl lock-session",
             "darwin": "pmset displaysleepnow"},
    "close_window": {"windows": _win_keys(["alt+F4"]), "linux": "xdotool key alt+F4", "darwin": _mac_keys(["ctrl+w"])},
    "shutdown": {"windows": "shutdown /s /t 5", "linux": "systemctl poweroff",
                 "darwin": _osa('tell app "System Events" to shut down')},
    "restart": {"windows": "shutdown /r /t 5", "linux": "systemctl reboot",
                "darwin": _osa('tell app "System Events" to restart')},
    "sleep": {"windows": "rundll32.exe powrprof.dll,SetSuspendState 0,1,0", "linux": "systemctl suspend",
              "darwin": "pmset sleepnow"},
    "hibernate": {"windows": "shutdown /h", "linux": "systemctl hibernate", "darwin": "pmset sleepnow"},
    "logoff": {"windows": "shutdown /l", "linux": "loginctl terminate-user $USER",
               "darwin": _osa('tell app "System Events" to log out')},
    "cancel_shutdown": {"windows": "shutdown /a", "linux": "shutdown -c", "darwin": "-"},
    "wifi_on": {"windows": 'netsh interface set interface name="Wi-Fi" admin=enabled', "linux": "nmcli radio wifi on",
                "darwin": "networksetup -setairportpower en0 on"},
    "wifi_off": {"windows": 'netsh interface set interface name="Wi-Fi" admin=disabled', "linux": "nmcli radio wifi off",
                 "darwin": "networksetup -setairportpower en0 off"},
    "bluetooth_on": {"windows": "start ms-settings:bluetooth", "linux": "rfkill unblock bluetooth", "darwin": "blueutil --power 1"},
    "bluetooth_off": {"windows": "start ms-settings:bluetooth", "linux": "rfkill block bluetooth", "darwin": "blueutil --power 0"},
    "dark_mode": {"windows": _theme_win(0), "linux": "gsettings set org.gnome.desktop.interface color-scheme prefer-dark",
                  "darwin": _osa('tell app "System Events" to tell appearance preferences to set dark mode to true')},
    "light_mode": {"windows": _theme_win(1), "linux": "gsettings set org.gnome.desktop.interface color-scheme default",
                   "darwin": _osa('tell app "System Events" to tell appearance preferences to set dark mode to false')},
    "empty_trash": {"windows": ps("Clear-RecycleBin -Force"), "linux": "gio trash --empty",
                    "darwin": _osa('tell app "Finder" to empty trash')},
}
DANGEROUS = {"shutdown", "restart", "sleep", "hibernate", "logoff", "shutdown_in", "empty_trash", "close_app"}

JOKES = ["Программист ложится спать, ставит рядом два стакана: один с водой — если захочет пить, второй пустой — если не захочет.",
         "Почему программисты путают Хэллоуин и Рождество? Потому что 31 Oct = 25 Dec.",
         "— Алло, это техподдержка? — Да. — А вы пробовали выключить и включить? — Это я вам хотел сказать.",
         "Работает — не трогай. Не работает — тоже не трогай, это фича.",
         "Нейросеть — это когда очень много простого умножения выдаёт себя за мышление.",
         "Заходит байт в бар и говорит: «Налейте мне, я уже бит».",
         "Оптимист видит стакан наполовину полным, программист — что стакан в два раза больше, чем нужно."]
QUOTES = ["Единственный способ сделать великую работу — любить то, что ты делаешь. — Стив Джобс",
          "Путь в тысячу ли начинается с первого шага. — Лао-цзы", "Делай что должно, и будь что будет. — Марк Аврелий",
          "Не ошибается тот, кто ничего не делает. — Теодор Рузвельт", "Лучшее время посадить дерево было 20 лет назад. Второе лучшее — сейчас."]
FACTS = ["Мёд не портится: в гробницах фараонов находили съедобный мёд возрастом три тысячи лет.",
         "У осьминога три сердца и голубая кровь.", "На Венере сутки длиннее, чем год.",
         "Банан с точки зрения ботаники — ягода, а клубника — нет.", "Первое в мире SMS было отправлено в 1992 году с текстом «Merry Christmas».",
         "Человеческий мозг потребляет около 20% всей энергии тела."]
BALL = ["Да.", "Скорее да.", "Определённо да.", "Пока не ясно, спроси ещё раз.", "Лучше не рассчитывать.", "Нет.", "Весьма сомнительно."]
HELP = ("Умею больше 600 команд. Открыть сайт (120+), программу (90), настройки (40), папку; найти на 40+ сайтах; "
        "закрыть программу; громкость и яркость (в том числе «на 30 процентов»); плеер; скриншот; питание; окна, вкладки, "
        "рабочие столы и 80 горячих клавиш; время (и в других городах), дата, таймер, будильник, напоминание, секундомер, "
        "помодоро; счёт, единицы, пароль, монетка; заметки, список дел и покупок; вайфай, блютуз, тема; заряд, память, "
        "процессор, диск, IP; погода, новости, маршрут, перевод; напечатать текст; анекдоты, цитаты, факты и просто поболтать.")

WORDNUM = {"ноль": 0, "один": 1, "одну": 1, "два": 2, "две": 2, "три": 3, "четыре": 4, "пять": 5, "шесть": 6,
           "семь": 7, "восемь": 8, "девять": 9, "десять": 10, "одиннадцать": 11, "двенадцать": 12,
           "тринадцать": 13, "четырнадцать": 14, "пятнадцать": 15, "шестнадцать": 16, "семнадцать": 17,
           "восемнадцать": 18, "девятнадцать": 19, "двадцать": 20, "тридцать": 30, "сорок": 40, "пятьдесят": 50,
           "шестьдесят": 60, "семьдесят": 70, "восемьдесят": 80, "девяносто": 90, "сто": 100}
MONTHS = ["января", "февраля", "марта", "апреля", "мая", "июня", "июля", "августа", "сентября", "октября", "ноября", "декабря"]
DAYS = ["понедельник", "вторник", "среда", "четверг", "пятница", "суббота", "воскресенье"]
TZ = {"москв": "Europe/Moscow", "лондон": "Europe/London", "нью": "America/New_York", "токио": "Asia/Tokyo",
      "париж": "Europe/Paris", "берлин": "Europe/Berlin", "пекин": "Asia/Shanghai", "сидне": "Australia/Sydney",
      "дубае": "Asia/Dubai", "лос": "America/Los_Angeles", "киев": "Europe/Kyiv", "минск": "Europe/Minsk",
      "алма": "Asia/Almaty", "новосибирск": "Asia/Novosibirsk", "владивосток": "Asia/Vladivostok",
      "стамбул": "Europe/Istanbul", "рим": "Europe/Rome", "мадрид": "Europe/Madrid", "дели": "Asia/Kolkata",
      "сеул": "Asia/Seoul", "сингапур": "Asia/Singapore", "торонто": "America/Toronto", "чикаго": "America/Chicago",
      "мехико": "America/Mexico_City", "каир": "Africa/Cairo"}
BASE_LEAD = set(" ".join(OPEN + SEARCH + FILLER).split()) | {"в", "на", "мне", "про", "интернете", "сети", "ютубе", "видео", "ролик"}
NOTE_LEAD = {"запиши", "запомни", "заметка", "заметку", "заметки", "добавь", "в", "напиши", "не", "забудь", "сделай", "что"}
LEADS = {  # intent -> слова, которые срезаются в начале фразы, чтобы осталась суть
    "todo_add": NOTE_LEAD | {"список", "дел", "дела", "задачи", "задачу", "новая", "задач", "запиши"},
    "shop_add": NOTE_LEAD | {"список", "покупок", "покупки", "купить", "надо", "список", "записать"},
    "type_text": {"напечатай", "набери", "введи", "текст", "печатай", "вбей"},
    "translate": {"переведи", "слово", "как", "переводится", "на", "английский", "будет", "по", "английски", "перевод", "слова"},
    "define_word": {"что", "значит", "слово", "значение", "слова", "смысл", "означает", "определение"},
    "route": {"маршрут", "до", "как", "доехать", "построй", "проложи", "путь", "добраться", "мне", "пожалуйста"},
    "nearby": {"где", "ближайшая", "ближайший", "ближайшее", "найди", "рядом", "поблизости", "со", "мной", "покажи"},
    "play_song": {"включи", "поставь", "песню", "трек", "хочу", "послушать", "сыграй", "музыку"},
    "remind": {"напомни", "мне", "через", "что", "напоминание"},
}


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


# ------------------------------------------------------------------ поиск сущности в тексте
def match_entity(text, table, cutoff=0.8):
    """Самая похожая на фразу сущность справочника (терпит опечатки и падежи). -> (ключ, балл, найденные слова)"""
    words = tokenize(text)
    best = (None, 0.0, ())
    for key, entry in table.items():
        for alias in entry[0]:
            a = tokenize(alias)
            n = len(a)
            for i in range(len(words) - n + 1):
                chunk = words[i:i + n]
                s = difflib.SequenceMatcher(None, " ".join(chunk), " ".join(a)).ratio()
                if len(alias) <= 3 and s < 1.0:  # короткие названия (вк, ок, али) — только точно
                    continue
                s *= 1 + 0.15 * (n - 1)  # длинное совпадение («яндекс музыка») важнее короткого («яндекс»)
                if s > best[1]:
                    best = (key, s, tuple(range(i, i + n)))
    return best if best[1] >= cutoff else (None, best[1], ())


def _strip_lead(text, lead):
    w = tokenize(text)
    while w and w[0] in lead:
        w.pop(0)
    return " ".join(w)


def _run(cmd, dry):
    if cmd == "-":
        return False
    print(f"  -> {cmd if len(cmd) < 150 else cmd[:70] + '...'}")
    if not dry:
        subprocess.Popen(cmd, shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return True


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
    toks = tokenize(text.replace("*", " умножить ").replace("+", " плюс ").replace("/", " разделить ").replace(" - ", " минус "))
    sym = {"плюс": "+", "минус": "-", "умножить": "*", "помножить": "*", "умножь": "*", "х": "*", "x": "*",
           "разделить": "/", "поделить": "/", "подели": "/", "раздели": "/"}
    seq = []
    for t in toks:
        if t == "на" and seq and seq[-1] in sym.values():
            continue
        seq.append(sym.get(t, t))
    expr, i = [], 0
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


def _duration(toks):
    """('3 минуты') -> (секунд, подпись) или None."""
    if "полчаса" in toks:
        return 1800, "30 мин"
    nums = numbers(toks)
    if not nums and any(t in ("час", "минуту", "секунду") for t in toks):
        nums = [1]  # «через час», «на минуту»
    if not nums:
        return None
    n = nums[0]
    if any(t.startswith("сек") for t in toks):
        return n, f"{n} сек"
    if any(t.startswith("час") for t in toks):
        return n * 3600, f"{n} ч"
    return n * 60, f"{n} мин"


def _timer(text, dry):
    d = _duration(tokenize(text))
    if not d:
        return Ask("На сколько поставить таймер?", "timer")
    _schedule(d[0], f"Таймер на {d[1]} сработал!", dry)
    return f"Таймер на {d[1]} запущен."


def _remind(text, dry):
    toks = tokenize(text)
    d = _duration(toks)
    if not d:
        return Ask("Через сколько напомнить?", "remind")
    unit = ("сек", "мин", "час")
    msg = " ".join(t for t in toks if t not in LEADS["remind"] and not t.isdigit() and t not in WORDNUM
                   and not t.startswith(unit) and t != "полчаса") or "пора"
    _schedule(d[0], f"Напоминание: {msg}", dry)
    return f"Напомню через {d[1]}: {msg}"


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
        cmd = (ps("(Get-CimInstance Win32_Battery).EstimatedChargeRemaining") if OS == "windows" else "pmset -g batt")
        out = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=10).stdout.strip()
        m = re.search(r"\d+", out)
        return f"Заряд {m.group()}%." if m else "Не вижу батарею."
    except (OSError, subprocess.SubprocessError):
        return "Не удалось узнать заряд."


def _ps_out(script):
    return subprocess.run(ps(script), shell=True, capture_output=True, text=True, timeout=15).stdout.strip()


def _ram():
    try:
        if OS == "linux":
            m = {l.split(":")[0]: int(l.split()[1]) for l in Path("/proc/meminfo").read_text().splitlines()}
            tot, free = m["MemTotal"] / 2**20, m["MemAvailable"] / 2**20
        elif OS == "windows":
            free, tot = (float(x) / 2**20 for x in _ps_out(
                "$o=Get-CimInstance Win32_OperatingSystem; \"$($o.FreePhysicalMemory) $($o.TotalVisibleMemorySize)\"").split())
        else:
            tot = int(subprocess.run("sysctl -n hw.memsize", shell=True, capture_output=True, text=True).stdout) / 2**30
            return f"Всего оперативной памяти {tot:.1f} ГБ."
        return f"Свободно {free:.1f} ГБ из {tot:.1f} ГБ ({100 * (tot - free) / tot:.0f}% занято)."
    except (OSError, ValueError, KeyError, subprocess.SubprocessError):
        return "Не удалось узнать."


def _cpu():
    try:
        if OS == "windows":
            return f"Процессор загружен на {_ps_out('(Get-CimInstance Win32_Processor).LoadPercentage')}%."
        load = os.getloadavg()[0] / (os.cpu_count() or 1) * 100
        return f"Нагрузка на процессор около {min(load, 100):.0f}%."
    except (OSError, AttributeError, subprocess.SubprocessError):
        return "Не удалось узнать."


def _uptime():
    try:
        if OS == "linux":
            s = float(Path("/proc/uptime").read_text().split()[0])
        elif OS == "windows":
            s = float(_ps_out("((Get-Date)-(Get-CimInstance Win32_OperatingSystem).LastBootUpTime).TotalSeconds").replace(",", "."))
        else:
            return subprocess.run("uptime", shell=True, capture_output=True, text=True).stdout.strip()
        return f"Компьютер работает {int(s // 3600)} ч {int(s % 3600 // 60)} мин."
    except (OSError, ValueError, subprocess.SubprocessError):
        return "Не удалось узнать."


def _ip():
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sk:
            sk.connect(("10.255.255.255", 1))  # пакеты не отправляются, нужен только выбор интерфейса
            return f"Твой локальный IP: {sk.getsockname()[0]}"
    except OSError:
        return "Сеть недоступна."


def _world_time(text):
    from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
    for t in tokenize(text):
        for stem, zone in TZ.items():
            if t.startswith(stem):
                try:
                    now = datetime.datetime.now(ZoneInfo(zone))
                except (ZoneInfoNotFoundError, ValueError):
                    return "Нет данных о часовых поясах (на Windows: pip install tzdata)."
                return f"{t.capitalize()}: {now:%H:%M}."
    return Ask("В каком городе?", "world_time")


def _date(text):
    toks = tokenize(text)
    off = 2 if "послезавтра" in toks else 1 if "завтра" in toks else -1 if "вчера" in toks else 0
    d = datetime.date.today() + datetime.timedelta(days=off)
    word = {2: "Послезавтра", 1: "Завтра", -1: "Вчера", 0: "Сегодня"}[off]
    return f"{word} {DAYS[d.weekday()]}, {d.day} {MONTHS[d.month - 1]} {d.year} года."


def _password(text):
    nums = numbers(tokenize(text))
    n = min(max(nums[0], 6), 64) if nums else 14
    alphabet = "abcdefghjkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789!@#$%&*?"
    import secrets
    return "Пароль: " + "".join(secrets.choice(alphabet) for _ in range(n))


def _list_file(name):
    return HERE / f"{name}.txt"


def _list_add(name, text, intent, label, dry):
    item = _strip_lead(text, LEADS.get(intent, NOTE_LEAD))
    if not item:
        return Ask("Что добавить?", intent)
    if not dry:
        with open(_list_file(name), "a", encoding="utf-8") as f:
            f.write(f"{datetime.datetime.now():%Y-%m-%d %H:%M}  {item}\n")
    return f"Добавила в {label}: {item}"


def _list_show(name, empty):
    p = _list_file(name)
    lines = p.read_text(encoding="utf-8").splitlines()[-10:] if p.exists() else []
    return "\n  ".join([f"{name}:"] + [l[17:] for l in lines]) if lines else empty


_SW = {"t": None}


def _typed_command(text):
    if OS == "windows":
        esc = "".join("{" + c + "}" if c in "+^%~(){}[]" else c for c in text).replace("'", "''")
        return ps(f"Add-Type -AssemblyName System.Windows.Forms; [System.Windows.Forms.SendKeys]::SendWait('{esc}')")
    if OS == "darwin":
        return _osa(f'tell application "System Events" to keystroke "{text.replace(chr(34), chr(92) + chr(34))}"')
    return "xdotool type --delay 30 -- " + shlex.quote(text)


def _entity_name(intent, text):
    """Название сущности, например нужная программа. Вернёт (ключ, таблица) или (None, ...)."""
    table = {"open_site": SITES, "open_app": APPS, "close_app": APPS, "open_setting": SETTINGS, "open_folder": FOLDERS}[intent]
    return match_entity(text, table)[0], table


STRONG_OPEN = {"открой", "открыть", "запусти", "запустить", "включи", "включить", "зайди", "зайти", "покажи", "вруби",
               "врубай", "стартани", "открывай", "открою"}
STRONG_SEARCH = {"найди", "найти", "поищи", "загугли", "погугли", "ищи", "поиск", "расскажи", "узнать", "посмотри", "что"}


def _has(toks, words):
    return any(t in words or difflib.get_close_matches(t, words, n=1, cutoff=0.85) for t in toks)


def is_command(intent, text):
    """Страховка от ложных срабатываний: для команд с параметром нужен глагол-приказ или название из справочника."""
    toks = tokenize(text)
    if intent in ("open_site", "open_app", "open_setting", "open_folder"):
        if DOMAIN.search(text.lower()) or _has(toks, STRONG_OPEN):
            return True
        return any(match_entity(text, t, 0.8)[0] for t in (SITES, APPS, SETTINGS, FOLDERS))
    if intent == "close_app":
        return match_entity(text, APPS, 0.85)[0] is not None
    if intent == "search_on":
        return _has(toks, STRONG_SEARCH) or match_entity(text, SEARCH_ON, 0.9)[0] is not None
    return True


OPEN_VERBS = {"открой", "открыть", "запусти", "запустить", "включи", "включить", "вруби", "врубай", "стартани", "открывай"}
CLOSE_VERBS = {"закрой", "закрыть", "выключи", "выключить", "заверши", "останови", "выруби", "убей", "выйди"}


def refine(intent, text):
    return route_entity(intent, text)


def route_entity(intent, text):
    """Поправить семейство: «включи/выключи» сеть различает плохо (буквы почти те же), поэтому смотрим глагол точно.
    Если слово из другого справочника (программа вместо сайта) — тоже поправить."""
    toks = set(tokenize(text))
    if intent in ("open_app", "close_app") and (toks & CLOSE_VERBS or toks & OPEN_VERBS):
        intent = "close_app" if toks & CLOSE_VERBS and not toks & OPEN_VERBS else "open_app"
    if intent not in ("open_site", "open_app", "open_setting", "open_folder"):
        return intent
    scores = {fam: match_entity(text, tbl)[1] for fam, tbl in
              (("open_site", SITES), ("open_app", APPS), ("open_setting", SETTINGS), ("open_folder", FOLDERS))}
    best = max(scores, key=scores.get)
    if scores[best] >= 0.85 and scores[best] > scores[intent] + 0.1:  # другой справочник совпал заметно лучше
        return best
    return intent


def _search_on(text, dry):
    toks = tokenize(text)
    key, score, idx = match_entity(text, SEARCH_ON, cutoff=0.85)
    drop = set(idx)
    if key and idx and idx[0] > 0 and toks[idx[0] - 1] in ("в", "на"):
        drop.add(idx[0] - 1)
    rest = [t for i, t in enumerate(toks) if i not in drop]
    while rest and rest[0] in BASE_LEAD:
        rest.pop(0)
    q = " ".join(rest)
    if not q:
        return Ask("Что искать?", "search_on")
    url = (SEARCH_ON[key][1] if key else SEARCH_ON["гугле"][1]).format(q=quote_plus(q))
    _open_url(url, dry)
    return f"Ищу «{q}»" + (f" ({SEARCH_ON[key][0][0]})." if key else ".")


def _open_site(text, dry):
    m = DOMAIN.search(text.lower())
    if m:  # назвали адрес: «открой example.com»
        _open_url("https://" + m.group(1) + (m.group(2) or ""), dry)
        return f"Открываю {m.group(1)}."
    key = match_entity(text, SITES)[0]
    if not key:
        return Ask("Какой сайт открыть?", "open_site")
    _open_url(SITES[key][1], dry)
    return f"Открываю {key}."


def _process_name(cmd):
    """Имя процесса для закрытия программы: из команды запуска."""
    if OS == "darwin":
        m = re.search(r"open -a '?([^']+)'?", cmd)
        return m.group(1) if m else None
    if OS == "windows":
        if cmd.startswith("start ") and ":" not in cmd:
            return cmd.split()[1].replace("'", "") + (".exe" if not cmd.endswith(".exe") else "")
        return cmd + ".exe" if "." not in cmd and ":" not in cmd and " " not in cmd else None
    return cmd.split()[0]


def _close_app(text, dry):
    key = match_entity(text, APPS)[0]
    if not key:
        return Ask("Какую программу закрыть?", "close_app")
    name = _process_name(APPS[key][1][OS])
    if not name or APPS[key][1][OS] == "-":
        return f"Не знаю, как закрыть {key} на этой системе."
    cmd = {"windows": f"taskkill /IM {name}", "darwin": _osa(f'quit app "{name}"'), "linux": f"pkill -f {shlex.quote(name)}"}[OS]
    _run(cmd, dry)
    return f"Закрываю {key}."


def execute(intent, text, dry=False):
    """Выполнить команду. Возвращает ответ; если не хватает данных, вернёт Ask(...) с уточняющим вопросом."""
    # ---- семейства со справочниками
    intent = route_entity(intent, text)
    if intent == "open_site":
        return _open_site(text, dry)
    if intent == "open_app":
        key = match_entity(text, APPS)[0]
        if not key:
            return Ask("Какую программу открыть?", "open_app")
        if not _run(APPS[key][1][OS], dry):
            return f"{key} на этой системе не поддерживается."
        return f"Запускаю {key}."
    if intent == "close_app":
        return _close_app(text, dry)
    if intent == "open_setting":
        key = match_entity(text, SETTINGS)[0]
        if not key:
            return Ask("Какие настройки открыть?", "open_setting")
        _, win, linux = SETTINGS[key]
        cmd = {"windows": f"start ms-settings:{win}", "linux": f"gnome-control-center {linux}" if linux != "-" else "-",
               "darwin": "open -a 'System Settings'"}[OS]
        return f"Открываю: {key}." if _run(cmd, dry) else f"«{key}» на этой системе не поддерживается."
    if intent == "open_folder":
        key = match_entity(text, FOLDERS)[0]
        if not key:
            return Ask("Какую папку открыть?", "open_folder")
        target = FOLDERS[key][1]
        if target == "@trash":
            _run({"windows": "start shell:RecycleBinFolder", "darwin": "open ~/.Trash", "linux": "xdg-open trash:///"}[OS], dry)
        elif target == "@computer":
            _run({"windows": "start shell:MyComputerFolder", "darwin": "open /Volumes", "linux": "xdg-open computer:///"}[OS], dry)
        else:
            _open_path(Path.home() / target if target != "~" else Path.home(), dry)
        return f"Открываю: {key}."
    if intent == "search_on":
        return _search_on(text, dry)
    if intent == "open_browser":
        print("  -> браузер по умолчанию")
        if not dry:
            webbrowser.open("https://www.google.com")
        return "Открываю браузер."
    # ---- горячие клавиши
    if intent.startswith("key_"):
        combo = SHORTCUTS[intent[4:]][1]
        _run(keys_command(combo), dry)
        return "Готово."
    # ---- управление системой
    if intent in SYSTEM:
        return "Готово." if _run(SYSTEM[intent][OS], dry) else NO_SUPPORT
    if intent in ("volume_set", "brightness_set"):
        nums = numbers(tokenize(text))
        if not nums:
            return Ask("На сколько процентов?", intent)
        p = max(0, min(100, nums[0]))
        if intent == "volume_set":
            cmd = {"windows": _vol_win(p), "linux": f"pactl set-sink-volume @DEFAULT_SINK@ {p}%",
                   "darwin": _osa(f"set volume output volume {p}")}[OS]
        else:
            cmd = {"windows": _bright_win(p), "linux": f"brightnessctl set {p}%", "darwin": "-"}[OS]
        return f"Ставлю {p}%." if _run(cmd, dry) else NO_SUPPORT
    if intent == "shutdown_in":
        d = _duration(tokenize(text))
        if not d:
            return Ask("Через сколько выключить?", "shutdown_in")
        cmd = {"windows": f"shutdown /s /t {d[0]}", "linux": f"shutdown -h +{max(1, d[0] // 60)}", "darwin": "-"}[OS]
        return f"Выключение через {d[1]}." if _run(cmd, dry) else NO_SUPPORT
    if intent == "type_text":
        s = _strip_lead(text, LEADS["type_text"])
        if not s:
            return Ask("Что напечатать?", "type_text")
        _run(_typed_command(s), dry)
        return f"Печатаю: {s}"
    # ---- время
    if intent == "time":
        return "Сейчас " + datetime.datetime.now().strftime("%H:%M")
    if intent == "date":
        return _date(text)
    if intent == "world_time":
        return _world_time(text)
    if intent == "timer":
        return _timer(text, dry)
    if intent == "remind":
        return _remind(text, dry)
    if intent == "alarm":
        return _alarm(text, dry)
    if intent == "cancel_timer":
        n = sum(t.is_alive() for t in TIMERS)
        for t in TIMERS:
            t.cancel()
        TIMERS.clear()
        return f"Отменила таймеров: {n}." if n else "Активных таймеров нет."
    if intent == "stopwatch_start":
        _SW["t"] = time.time()
        return "Секундомер запущен."
    if intent == "stopwatch_stop":
        if _SW["t"] is None:
            return "Секундомер не запущен."
        s = int(time.time() - _SW["t"]); _SW["t"] = None
        return f"Прошло {s // 60} мин {s % 60} сек."
    if intent == "pomodoro":
        _schedule(25 * 60, "Помодоро: пора отдохнуть 5 минут!", dry)
        return "Помодоро запущен: 25 минут работы."
    if intent == "new_year":
        today = datetime.date.today()
        d = (datetime.date(today.year + 1, 1, 1) - today).days
        return f"До Нового года {d} дн."
    # ---- вычисления и случайное
    if intent == "calc":
        v = calc(text)
        return f"Будет {v}." if v is not None else Ask("Не смогла посчитать. Назови пример ещё раз.", "calc")
    if intent == "convert":
        return _convert(text)
    if intent == "random":
        return _random(text)
    if intent == "password":
        return _password(text)
    if intent == "magic_ball":
        return random.choice(BALL)
    if intent == "quote":
        return random.choice(QUOTES)
    if intent == "fact":
        return random.choice(FACTS)
    if intent == "joke":
        return random.choice(JOKES)
    # ---- заметки и списки
    if intent == "note":
        return _list_add("notes", text, "note", "заметки", dry)
    if intent == "todo_add":
        return _list_add("todo", text, "todo_add", "список дел", dry)
    if intent == "shop_add":
        return _list_add("shopping", text, "shop_add", "список покупок", dry)
    if intent == "read_notes":
        return _list_show("notes", "Заметок пока нет.")
    if intent == "todo_show":
        return _list_show("todo", "Список дел пуст.")
    if intent == "shop_show":
        return _list_show("shopping", "Список покупок пуст.")
    if intent == "todo_clear":
        if not dry:
            _list_file("todo").unlink(missing_ok=True)
        return "Список дел очищен."
    # ---- о системе
    if intent == "battery":
        return _battery()
    if intent == "disk_space":
        u = shutil.disk_usage(Path.home())
        return f"Свободно {u.free / 2**30:.1f} ГБ из {u.total / 2**30:.1f} ГБ."
    if intent == "ip_address":
        return _ip()
    if intent == "ram":
        return _ram()
    if intent == "cpu":
        return _cpu()
    if intent == "uptime":
        return _uptime()
    if intent == "os_version":
        return platform.platform()
    if intent == "username":
        return f"Ты вошёл как {getpass.getuser()}."
    # ---- онлайн-помощники (открывают сайт)
    if intent == "weather":
        _open_url("https://yandex.ru/pogoda", dry); return "Открываю прогноз погоды."
    if intent == "news":
        _open_url("https://dzen.ru/news", dry); return "Открываю новости."
    if intent == "currency_rate":
        _open_url("https://www.google.com/search?q=" + quote_plus("курс доллара евро к рублю"), dry); return "Смотрю курс валют."
    web = {"translate": "https://translate.google.com/?sl=auto&tl=ru&text={q}",
           "define_word": "https://ru.wiktionary.org/w/index.php?search={q}",
           "route": "https://www.google.com/maps/dir/?api=1&destination={q}",
           "nearby": "https://www.google.com/maps/search/{q}+рядом",
           "play_song": "https://www.youtube.com/results?search_query={q}"}
    if intent in web:
        q = _strip_lead(text, LEADS[intent])
        if not q:
            return Ask("Уточни, пожалуйста.", intent)
        _open_url(web[intent].format(q=quote_plus(q)), dry)
        return f"Ищу: {q}"
    if intent == "help":
        return HELP
    if intent in SMALLTALK:
        return random.choice(SMALLTALK[intent][1])
    return "Не поняла."

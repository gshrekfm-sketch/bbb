"""Обучающие данные: шаблоны + слова-синонимы + аугментация (опечатки, "мусорные" слова, пропуски)."""
import random

APPS = {  # имя -> {ОС: команда}, плюс разговорные варианты
    "калькулятор": (["калькулятор", "посчитать", "счетчик", "калькулятор виндовс"],
                    {"windows": "calc", "darwin": "open -a Calculator", "linux": "gnome-calculator"}),
    "блокнот": (["блокнот", "заметки", "текстовый редактор", "нотпад"],
                {"windows": "notepad", "darwin": "open -a TextEdit", "linux": "gedit"}),
    "проводник": (["проводник", "файлы", "мои файлы", "папки", "файловый менеджер"],
                  {"windows": "explorer", "darwin": "open ~", "linux": "xdg-open ."}),
    "терминал": (["терминал", "консоль", "командная строка", "cmd"],
                 {"windows": "cmd", "darwin": "open -a Terminal", "linux": "x-terminal-emulator"}),
}
SITES = {
    "https://youtube.com": ["ютуб", "youtube", "ютубчик", "видосики", "видео"],
    "https://vk.com": ["вк", "вконтакте", "контакт"],
    "https://mail.google.com": ["почта", "гмайл", "gmail", "письма", "емейл"],
    "https://maps.google.com": ["карты", "карту", "гугл карты", "навигатор"],
    "https://music.yandex.ru": ["музыка", "музыку", "яндекс музыка", "послушать музыку"],
    "https://web.telegram.org": ["телеграм", "телега", "телегу", "telegram"],
}
BROWSERS = {"chrome": ["хром", "chrome", "гугл хром"], "firefox": ["фаерфокс", "firefox", "лиса", "огненный лис"],
            "edge": ["едж", "edge", "эдж"], "": ["браузер", "интернет", "инет", "сеть", "веб", "обозреватель"]}

OPEN = ["открой", "открыть", "запусти", "запустить", "включи", "включить", "зайди в", "зайти в", "давай", "хочу",
        "мне нужен", "мне нужно", "покажи", "врубай", "стартани", "можешь открыть", "надо открыть", "а ну открой",
        "эй открой", "слушай запусти", "будь добр открой", "вруби"]
SEARCH = ["найди", "поищи", "загугли", "найти", "поиск", "погугли", "ищи", "найди в интернете", "поищи в сети",
          "что такое", "расскажи про", "хочу узнать про", "ищу информацию про", "найди мне"]
QUERY = ["рецепт борща", "погода в москве", "курс доллара", "как завязать галстук", "новости", "фильмы 2024",
         "котики", "python уроки", "как похудеть", "лучшие игры", "сколько звезд на небе", "расписание поездов",
         "переводчик", "анекдоты", "как выучить английский", "купить наушники"]
VOL_UP = ["громче", "сделай громче", "погромче", "добавь звук", "увеличь громкость", "прибавь звук", "звук побольше",
          "ничего не слышно", "тихо слишком", "повысь громкость", "звук выше", "слишком тихо"]
VOL_DOWN = ["тише", "сделай тише", "потише", "убавь звук", "уменьши громкость", "звук поменьше", "слишком громко",
            "орет слишком", "понизь громкость", "снизь звук", "звук ниже", "оглушает"]
MUTE = ["выключи звук", "без звука", "заглуши", "mute", "отключи звук", "замолчи", "тишина", "убери звук совсем",
        "мут", "беззвучный режим", "выруби звук", "включи звук обратно"]
TIME = ["который час", "сколько времени", "сколько сейчас времени", "какое время", "время подскажи", "скажи время",
        "который сейчас час", "что по времени", "сколько натикало", "время сколько"]
NONE = ["привет", "как дела", "спасибо", "ты кто", "расскажи шутку", "мне скучно", "ладно", "ну ок", "что ты умеешь",
        "хорошая погода", "я устал", "пока", "угу", "бла бла", "asdf", "ничего", "не знаю"]
FILLER = ["пожалуйста", "плиз", "быстро", "срочно", "ну", "эй", "слушай", "ассистент", "давай", "а", "короче", "блин"]


def _typo(s, rng):
    if len(s) < 4:
        return s
    i = rng.randrange(1, len(s) - 1)
    k = rng.random()
    if k < 0.34:
        return s[:i] + s[i + 1:]
    if k < 0.67:
        return s[:i] + s[i + 1] + s[i] + s[i + 2:] if i + 2 <= len(s) else s
    return s[:i] + s[i] + s[i:]


def augment(text, rng):
    w = text.split()
    if len(w) > 2 and rng.random() < 0.2:
        w.pop(rng.randrange(len(w)))
    if rng.random() < 0.3:
        w.insert(rng.randrange(len(w) + 1), rng.choice(FILLER))
    if rng.random() < 0.3 and w:
        j = rng.randrange(len(w)); w[j] = _typo(w[j], rng)
    return " ".join(w)


def build(extra=None, per=900, seed=1):
    rng = random.Random(seed)
    rows = []

    def add(label, make, n):
        for _ in range(n):
            t = make()
            rows.append((augment(t, rng) if rng.random() < 0.6 else t, label))

    add("open_browser", lambda: f"{rng.choice(OPEN)} {rng.choice(rng.choice(list(BROWSERS.values())))}", per)
    add("open_site", lambda: f"{rng.choice(OPEN)} {rng.choice(rng.choice(list(SITES.values())))}", per)
    add("open_app", lambda: f"{rng.choice(OPEN)} {rng.choice(rng.choice([v[0] for v in APPS.values()]))}", per)
    add("search", lambda: f"{rng.choice(SEARCH)} {rng.choice(QUERY)}", per)
    for label, phrases in (("volume_up", VOL_UP), ("volume_down", VOL_DOWN), ("mute", MUTE), ("time", TIME),
                           ("none", NONE)):
        add(label, lambda p=phrases: rng.choice(p), per // 2)
    for text, label in (extra or []):  # фразы, которым пользователь научил ассистента
        for _ in range(30):
            rows.append((augment(text, rng) if rng.random() < 0.5 else text, label))
    rng.shuffle(rows)
    return [r[0] for r in rows], [r[1] for r in rows]

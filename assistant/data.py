"""Классы нейросети и генерация обучающих данных.

Два вида классов:
  * «семейства» с параметром-сущностью (открыть сайт / программу / настройку / папку, поиск на сайте, закрыть программу):
    сеть узнаёт тип команды, а какой именно сайт или программа — определяет справочник registry.py;
  * одиночные команды (громкость, таймер, горячие клавиши, болтовня...): каждая — свой класс.
"""
import hashlib
import json
import os
import random

from phrases import STATIC
from registry import APPS, FOLDERS, SEARCH_ON, SETTINGS, SHORTCUTS, SITES, SMALLTALK

OPEN = ["открой", "открыть", "запусти", "запустить", "включи", "включить", "зайди в", "зайти в", "давай", "хочу",
        "мне нужен", "мне нужно", "покажи", "врубай", "стартани", "можешь открыть", "надо открыть", "а ну открой",
        "эй открой", "слушай запусти", "будь добр открой", "вруби", "открывай", "нужно открыть"]
SEARCH = ["найди", "поищи", "загугли", "найти", "поиск", "погугли", "ищи", "найди в интернете", "поищи в сети",
          "что такое", "расскажи про", "хочу узнать про", "ищу информацию про", "найди мне", "посмотри в интернете",
          "найди информацию о", "покажи результаты по"]
FILLER = ["пожалуйста", "плиз", "быстро", "срочно", "ну", "эй", "слушай", "ассистент", "давай", "а", "короче", "блин",
          "будь добр", "пж", "можешь"]
CLOSE = ["закрой", "закрыть", "выключи", "заверши", "останови", "выйди из", "убери", "выруби", "заверши работу"]

QUERY = ["рецепт борща", "курс доллара", "как завязать галстук", "фильмы 2024", "котики", "python уроки", "как похудеть",
         "лучшие игры", "сколько звезд на небе", "расписание поездов", "анекдоты", "как выучить английский",
         "купить наушники", "кто такой наполеон", "столица австралии", "как приготовить пиццу", "рецепт блинов",
         "отзывы о телефоне", "что посмотреть вечером", "как научиться плавать", "высота эвереста", "лучшие книги",
         "как сварить кофе", "ремонт стиральной машины", "работа удаленно", "как написать резюме", "история рима",
         "что подарить маме", "обои на рабочий стол", "размер экрана телевизора", "погода в москве", "новости спорта",
         "смешные коты", "уроки гитары", "обзор айфона", "тренировка дома", "лекции по физике", "как собрать компьютер",
         "зимняя куртка", "беговые кроссовки", "ноутбук для учебы", "наушники беспроводные", "чайник электрический"]
NOTES = ["купить молоко", "позвонить маме", "завтра встреча в десять", "сдать отчет до пятницы", "оплатить интернет",
         "забрать посылку", "идея для проекта", "записаться к врачу", "купить хлеб и яйца", "пароль от вайфая на холодильнике"]
TASKS = ["сделать домашку", "позвонить в банк", "убраться в комнате", "написать отчет", "подготовить презентацию",
         "записаться на стрижку", "оплатить квартиру", "проверить почту", "выгулять собаку", "приготовить ужин"]
GOODS = ["молоко", "хлеб", "яйца", "сыр", "яблоки", "кофе", "туалетную бумагу", "картошку", "сок", "масло", "гречку", "чай"]
WORDS = ["собака", "вселенная", "философия", "апельсин", "ответственность", "горизонт", "компьютер", "дружба", "счастье",
         "библиотека", "инновация", "оптимизм", "путешествие", "здоровье"]
PLACES = ["вокзала", "аэропорта", "красной площади", "центра", "дома", "работы", "парка горького", "университета",
          "ближайшего метро", "театра", "больницы", "торгового центра"]
THINGS = ["аптека", "кафе", "заправка", "банкомат", "магазин", "больница", "парковка", "метро", "ресторан", "супермаркет",
          "шиномонтаж", "почта", "туалет", "кофейня"]
SONGS = ["билли джин", "группа крови", "bohemian rhapsody", "звезда по имени солнце", "believer", "show must go on",
         "батарейка", "трава у дома", "shape of you", "кукла колдуна", "stairway to heaven", "городок"]
TYPED = ["привет как дела", "спасибо за помощь", "встретимся завтра в пять", "добрый день", "отправил файл", "хорошего дня",
         "перезвони пожалуйста", "я скоро буду", "это тест", "мой адрес улица ленина дом пять"]
CITIES = ["москве", "лондоне", "нью-йорке", "токио", "париже", "берлине", "пекине", "сиднее", "дубае", "лос-анджелесе",
          "киеве", "минске", "алма-ате", "новосибирске", "владивостоке", "стамбуле", "риме", "мадриде", "дели", "сеуле",
          "сингапуре", "торонто", "чикаго", "мехико", "каире"]
TIMES = ["7:30", "8 утра", "семь тридцать", "18:00", "шесть вечера", "6:45", "девять утра", "23:15", "пять утра", "12:00"]
UNITS = [("километров", "миль"), ("миль", "километров"), ("килограммов", "фунтов"), ("фунтов", "килограммов"),
         ("градусов цельсия", "фаренгейта"), ("фаренгейта", "цельсия"), ("метров", "футов"), ("футов", "метров"),
         ("литров", "галлонов"), ("дюймов", "сантиметров"), ("сантиметров", "дюймов")]
NUMS = ["один", "два", "три", "пять", "десять", "пятнадцать", "двадцать", "тридцать", "сорок пять", "сто"]
PERCENT = ["десять", "двадцать", "тридцать", "сорок", "пятьдесят", "шестьдесят", "семьдесят", "восемьдесят", "девяносто"]


def _num(r):
    return str(r.randint(1, 120)) if r.random() < 0.6 else r.choice(NUMS)


def _pct(r):
    return str(r.choice([5, 10, 15, 20, 25, 30, 40, 50, 60, 70, 75, 80, 90])) if r.random() < 0.6 else r.choice(PERCENT)


def _unit_time(r):
    return r.choice(["минут", "минуты", "минуту", "мин", "секунд", "секунды", "час", "часа", "часов"])



SUBJ = ["кошка", "собака", "папа", "мама", "сестра", "мой друг", "соседка", "дети", "учитель", "начальник", "бабушка",
        "он", "она", "мы", "они", "я", "наш кот", "брат", "тётя", "доктор", "водитель", "продавец"]
VERB = ["прыгнула на", "вернулся из", "любит", "боится", "купил", "потерял", "видел", "забыл", "ищет", "ждёт", "читает",
        "рисует", "рассказал про", "позвонил в", "приготовил", "пошёл в", "играет в", "смотрит на", "говорит про", "ест"]
OBJ = ["стол", "магазин", "работу", "грозу", "книгу", "ключи", "завтрак", "дачу", "кино", "школу", "парк", "поезд", "музей",
       "кофе", "футбол", "дождь", "новую машину", "старый фильм", "красивый закат", "эту птицу", "бюджет", "отпуск"]
ADJ = ["красивый", "странный", "интересный", "холодный", "тёплый", "старый", "новый", "вкусный", "тихий", "длинный"]
NOUN = ["закат", "ветер", "город", "стул", "огонь", "ночь", "облако", "лес", "мост", "ковёр", "пирог", "чемодан", "дорога"]
CHAT = ["давайте обсудим", "мне интересно", "как называется", "почему так", "когда придёт", "ты видела", "ты не знаешь",
        "я не понимаю", "не знаю что", "не хочу", "не могу найти", "что же делать", "ну что же", "интересно как", "расскажите мне про"]


def _gibberish(r):
    kb = "йцукенгшщзхъфывапролджэячсмитьбю" if r.random() < 0.5 else "qwertyuiopasdfghjklzxcvbnm"
    return " ".join("".join(r.choice(kb) for _ in range(r.randint(2, 9))) for _ in range(r.randint(1, 3)))


def _negative(r):
    k = r.random()
    if k < 0.2:
        return f"{r.choice(SUBJ)} {r.choice(VERB)} {r.choice(OBJ)}"
    if k < 0.35:
        return f"{r.choice(SUBJ)} {r.choice(['сегодня', 'вчера', 'утром', 'вечером'])} {r.choice(['работал в', 'ходил в', 'гулял в', 'был в', 'спал в', 'читал в'])} {r.choice(['саду', 'парке', 'офисе', 'школе', 'кино', 'лесу', 'библиотеке'])}"
    if k < 0.5:
        return f"{r.choice(ADJ)} {r.choice(NOUN)}"
    if k < 0.65:
        return f"{r.choice(CHAT)} {r.choice(OBJ)}"
    if k < 0.8:
        return _gibberish(r)
    if k < 0.9:
        return r.choice(["мммм", "эээ", "хм", "ааа", "ну", "так", "вот", "это", "тут", "там"]) * r.randint(1, 2)
    return r.choice(NOUN)

# ------------------------------------------------------------------ семейства с сущностью
def _aliases(table):
    return [a for v in table.values() for a in v[0]]


ALL_POOLS = {"OPEN": OPEN, "SEARCH": SEARCH, "CLOSE": CLOSE, "APP_AL": _aliases(APPS), "SITE_AL": _aliases(SITES),
             "SET_AL": _aliases(SETTINGS), "FOLD_AL": _aliases(FOLDERS), "TARGET_AL": _aliases(SEARCH_ON)}
CTX = dict(ALL_POOLS)  # текущие пулы (build подменяет их под train/dev/all)


def _search_on(r):
    s, q, t = r.choice(CTX['SEARCH']), r.choice(QUERY), r.choice(CTX['TARGET_AL'])
    return r.choice([f"{s} {q}", f"{s} {q}", f"{s} {q} {r.choice(['в', 'на'])} {t}", f"{s} {r.choice(['в', 'на'])} {t} {q}",
                     f"{r.choice(['посмотри', 'ищи', 'поищи'])} {r.choice(['в', 'на'])} {t} {q}"])


FAMILIES = {
    "open_site": lambda r: f"{r.choice(CTX['OPEN'] + ['мне надо в', 'надо зайти в', 'надо проверить', 'проверить', 'хочу посидеть в', 'посмотреть', 'сходи на', 'перейди на', 'загляни на'])} {r.choice(CTX['SITE_AL'])}",
    "open_app": lambda r: f"{r.choice(CTX['OPEN'])} {r.choice(CTX['APP_AL'])}",
    "open_setting": lambda r: f"{r.choice(CTX['OPEN'] + ['настрой', 'покажи', 'хочу поменять', 'перейди в', 'где найти'])} {r.choice(CTX['SET_AL'])}",
    "open_folder": lambda r: f"{r.choice(CTX['OPEN'] + ['покажи папку', 'открой папку', 'где лежат', 'где мои'])} {r.choice(CTX['FOLD_AL'])}",
    "search_on": _search_on,
    "close_app": lambda r: f"{r.choice(CTX['CLOSE'])} {r.choice(CTX['APP_AL'])}",
}

# ------------------------------------------------------------------ одиночные шаблонные команды
SINGLE_GEN = {
    "open_browser": lambda r: f"{r.choice(CTX['OPEN'])} {r.choice(['браузер', 'интернет', 'инет', 'сеть', 'веб', 'обозреватель', 'выйти в интернет', 'выход в сеть', 'браузер по умолчанию'])}",
    "timer": lambda r: r.choice(["поставь таймер на {n} {u}", "таймер на {n} {u}", "засеки {n} {u}", "заведи таймер на {n} {u}",
                                 "отсчитай {n} {u}", "таймер {n} {u}", "обратный отсчет {n} {u}"]).format(n=_num(r), u=_unit_time(r)),
    "remind": lambda r: r.choice(["напомни через {n} {u} {t}", "напомни мне {t} через {n} {u}", "через {n} {u} напомни {t}",
                                  "напоминание через {n} {u} {t}"]).format(n=_num(r), u=_unit_time(r), t=r.choice(TASKS)),
    "alarm": lambda r: r.choice(["разбуди меня в {t}", "поставь будильник на {t}", "заведи будильник на {t}", "будильник на {t}",
                                 "подними меня в {t}", "поставь будильник в {t}"]).format(t=r.choice(TIMES)),
    "calc": lambda r: r.choice(["сколько будет {a} {op} {b}", "посчитай {a} {op} {b}", "{a} {op} {b}", "реши {a} {op} {b}",
                                "сколько получится {a} {op} {b}", "вычисли {a} {op} {b}", "чему равно {a} {op} {b}"]).format(
        a=r.randint(1, 99), b=r.randint(1, 99),
        op=r.choice(["плюс", "минус", "умножить на", "разделить на", "+", "-", "*", "/", "помножить на", "поделить на"])),
    "convert": lambda r: (lambda u: r.choice(["переведи {n} {a} в {b}", "сколько будет {n} {a} в {b}", "{n} {a} в {b}",
                                              "конвертируй {n} {a} в {b}"]).format(n=r.randint(1, 500), a=u[0], b=u[1]))(r.choice(UNITS)),
    "random": lambda r: r.choice(["подбрось монетку", "брось кубик", "орел или решка", "кинь монетку", "кинь кости",
                                  "случайное число от {a} до {b}", "выбери число от {a} до {b}", "загадай число от {a} до {b}",
                                  "брось игральную кость", "рандомное число"]).format(a=r.randint(1, 20), b=r.randint(21, 1000)),
    "note": lambda r: f"{r.choice(['запиши заметку', 'запомни', 'заметка', 'добавь в заметки', 'напиши заметку', 'запиши', 'не забудь', 'сделай заметку'])} {r.choice(NOTES + TASKS + ['купить ' + g for g in GOODS] + ['купить подарок', 'позвонить врачу'])}",
    "todo_add": lambda r: f"{r.choice(['добавь в список дел', 'в дела добавь', 'запиши в задачи', 'добавь задачу', 'новая задача', 'в список задач'])} {r.choice(TASKS)}",
    "shop_add": lambda r: r.choice(["добавь в список покупок {x}", "в покупки добавь {x}", "купить {x} добавь в список", "запиши в покупки {x}", "надо купить {x} запиши"]).format(x=r.choice(GOODS)),
    "volume_set": lambda r: r.choice(["громкость на {p} процентов", "поставь звук на {p}", "сделай громкость {p}", "звук на {p} процентов", "установи громкость {p}"]).format(p=_pct(r)),
    "brightness_set": lambda r: r.choice(["яркость на {p} процентов", "поставь яркость на {p}", "сделай яркость {p}", "установи яркость {p}"]).format(p=_pct(r)),
    "shutdown_in": lambda r: r.choice(["выключи компьютер через {n} {u}", "выруби комп через {n} {u}", "выключи пк через {n} {u}", "отключи компьютер через {n} {u}"]).format(n=_num(r), u=r.choice(["минут", "минуту", "час", "часа"])),
    "type_text": lambda r: f"{r.choice(['напечатай', 'набери', 'введи текст', 'печатай', 'вбей', 'набери текст', 'напиши текст', 'напечатай текст'])} {r.choice(TYPED)}",
    "world_time": lambda r: r.choice(["который час в {c}", "сколько времени в {c}", "время в {c}", "сколько сейчас в {c}", "какое время в {c}"]).format(c=r.choice(CITIES)),
    "translate": lambda r: r.choice(["переведи слово {w}", "как переводится {w}", "переведи на английский {w}", "как будет {w} по английски", "перевод слова {w}"]).format(w=r.choice(WORDS)),
    "define_word": lambda r: r.choice(["что значит слово {w}", "значение слова {w}", "смысл слова {w}", "что означает {w}", "определение слова {w}"]).format(w=r.choice(WORDS)),
    "route": lambda r: r.choice(["маршрут до {p}", "как доехать до {p}", "построй маршрут до {p}", "проложи путь до {p}", "как добраться до {p}"]).format(p=r.choice(PLACES)),
    "nearby": lambda r: r.choice(["где ближайшая {t}", "найди рядом {t}", "{t} рядом со мной", "где поблизости {t}", "покажи {t} рядом"]).format(t=r.choice(THINGS)),
    "play_song": lambda r: r.choice(["включи песню {s}", "поставь песню {s}", "хочу послушать {s}", "включи трек {s}", "сыграй {s}", "поставь {s}"]).format(s=r.choice(SONGS)),
}


def _static_gen(phrases):
    return lambda r: r.choice(phrases)


_CHAT_FILL = ["сегодня", "очень", "что-то", "опять", "немного", "как-то", "прямо"]


def _chat_gen(phrases):
    def make(r):
        p = r.choice(phrases)
        if r.random() < 0.3:
            w = p.split(); w.insert(r.randint(1, len(w)), r.choice(_CHAT_FILL)); p = " ".join(w)
        return p
    return make


PHRASES = dict(STATIC)  # id -> готовые фразы
CHATTY = set(SMALLTALK)
for _id, (_ph, _) in SMALLTALK.items():
    PHRASES[_id] = _ph
for _id, (_ph, _) in SHORTCUTS.items():
    PHRASES["key_" + _id] = _ph
TEMPLATED = set(SINGLE_GEN)  # эти генерируются шаблонами, готовых фраз нет
PHRASES = {k: v for k, v in PHRASES.items() if k not in TEMPLATED}

# Непрямые формулировки, придуманные языковой моделью (python generate_data.py): «ничего не слышно» -> громче
GENERATED_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "generated.json")
if os.path.exists(GENERATED_PATH):
    for _k, _v in json.load(open(GENERATED_PATH, encoding="utf-8")).items():
        if _k in PHRASES:
            PHRASES[_k] = list(dict.fromkeys(PHRASES[_k] + _v))

SINGLES = {k: None for k in list(PHRASES) + list(SINGLE_GEN)}
_none_static = STATIC["none"]
SINGLES.pop("none")
LABELS = list(FAMILIES) + list(SINGLES) + ["none"]


def _held(p):
    """Каждая 4-я фраза (по хэшу) прячется от обучения и идёт в проверку."""
    return int(hashlib.md5(p.encode()).hexdigest(), 16) % 4 == 0


def _split(items, split):
    if split == "all" or len(items) < 5:
        return list(items) if split != "dev" or len(items) >= 5 else []
    held = [x for x in items if _held(x)]
    return held if split == "dev" else [x for x in items if not _held(x)]


def _make_generators(split):
    gens = {}
    for k, ph in PHRASES.items():
        pool = _split(ph, split)
        if k == "none":
            continue
        if pool:
            gens[k] = _chat_gen(pool) if k in CHATTY else _static_gen(pool)
    for k, g in SINGLE_GEN.items():
        gens[k] = g
    none_pool = _split(_none_static, split)
    gens["none"] = (lambda r: r.choice(none_pool) if none_pool and r.random() < 0.3 else _negative(r))
    return gens


TITLES = {
    "open_site": "открыть сайт", "open_app": "открыть программу", "open_setting": "открыть настройки",
    "open_folder": "открыть папку", "search_on": "найти в интернете", "close_app": "закрыть программу",
    "open_browser": "открыть браузер", "volume_up": "громче", "volume_down": "тише", "mute": "без звука",
    "brightness_up": "ярче", "brightness_down": "темнее", "play_pause": "пауза / продолжить", "next_track": "следующий трек",
    "prev_track": "предыдущий трек", "screenshot": "скриншот", "lock": "заблокировать", "close_window": "закрыть окно",
    "shutdown": "выключить ПК", "restart": "перезагрузить ПК", "sleep": "спящий режим", "time": "время", "date": "дата",
    "timer": "таймер", "calc": "посчитать", "note": "записать заметку", "joke": "анекдот", "help": "помощь",
    "battery": "заряд батареи", "disk_space": "место на диске", "ip_address": "IP-адрес", "alarm": "будильник",
    "cancel_timer": "отменить таймер", "read_notes": "прочитать заметки", "random": "случайное", "convert": "перевести единицы",
    "hibernate": "гибернация", "logoff": "выйти из системы", "cancel_shutdown": "отменить выключение", "volume_max": "звук на максимум",
    "wifi_on": "включить вайфай", "wifi_off": "выключить вайфай", "bluetooth_on": "включить блютуз", "bluetooth_off": "выключить блютуз",
    "dark_mode": "тёмная тема", "light_mode": "светлая тема", "empty_trash": "очистить корзину", "password": "придумать пароль",
    "magic_ball": "магический шар", "quote": "цитата", "fact": "интересный факт", "new_year": "дней до Нового года",
    "stopwatch_start": "запустить секундомер", "stopwatch_stop": "остановить секундомер", "pomodoro": "помодоро",
    "todo_show": "показать список дел", "todo_clear": "очистить список дел", "shop_show": "показать список покупок",
    "ram": "память (ОЗУ)", "cpu": "загрузка процессора", "uptime": "время работы ПК", "os_version": "версия системы",
    "username": "имя пользователя", "weather": "погода", "news": "новости", "currency_rate": "курс валют",
    "remind": "напоминание", "todo_add": "добавить задачу", "shop_add": "добавить в покупки", "volume_set": "громкость на N%",
    "brightness_set": "яркость на N%", "shutdown_in": "выключить через N минут", "type_text": "напечатать текст",
    "world_time": "время в городе", "translate": "перевод слова", "define_word": "значение слова", "route": "маршрут",
    "nearby": "что рядом", "play_song": "включить песню", "none": "не команда",
}
for _id, (_ph, _) in SHORTCUTS.items():
    TITLES["key_" + _id] = _ph[0]
for _id, (_ph, _) in SMALLTALK.items():
    TITLES[_id] = "ответ: " + _ph[0]

ENTITY_TABLES = {"open_site": SITES, "open_app": APPS, "open_setting": SETTINGS, "open_folder": FOLDERS,
                 "search_on": SEARCH_ON, "close_app": APPS}


def command_count():
    """Сколько разных команд знает ассистент: одиночные классы + все сущности семейств."""
    singles = len(SINGLES) - 1  # без "none"
    return singles + sum(len(t) for t in ENTITY_TABLES.values())


def _typo(s, rng):
    if len(s) < 4:
        return s
    i = rng.randrange(1, len(s) - 1)
    k = rng.random()
    if k < 0.34:
        return s[:i] + s[i + 1:]
    if k < 0.67:
        return s[:i] + s[i + 1] + s[i] + s[i + 2:]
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


def build(extra=None, split="all", per_single=90, per_family=800, per_none=2500, seed=1):
    """split: "all" — всё для итогового обучения; "train" / "dev" — честная проверка: 1/4 фраз, глаголов и
    названий сайтов/программ прячется от обучения и появляется только в dev."""
    rng = random.Random(seed)
    for k, full in ALL_POOLS.items():
        CTX[k] = _split(full, split) or full
    gens = _make_generators(split)
    rows = []

    def add(label, make, n):
        for _ in range(n):
            t = make(rng)
            rows.append((augment(t, rng) if rng.random() < 0.6 else t, label))

    for label, make in FAMILIES.items():
        add(label, make, per_family)
    for label in SINGLES:
        if label in gens:
            add(label, gens[label], per_single)
    add("none", gens["none"], per_none)
    for text, label in (extra or []):  # фразы, которым пользователь научил ассистента
        for _ in range(30):
            rows.append((augment(text, rng) if rng.random() < 0.5 else text, label))
    for k, full in ALL_POOLS.items():
        CTX[k] = full
    rng.shuffle(rows)
    return [r[0] for r in rows], [r[1] for r in rows]

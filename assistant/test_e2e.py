"""Сквозная проверка на фразах, которых НЕТ в обучении: фраза -> нейросеть -> команда -> действие (dry-run).
Сверяется выбранная команда (или что именно было бы запущено/открыто)."""
import contextlib
import io
import os
import sys
import time

from actions import Ask, execute, refine
from assistant import MODEL, THRESHOLD, train
from data import LABELS
from model import IntentNet

# (фраза, ожидаемая команда, подстрока в выводе/ответе — необязательно)
CASES = [
    ("хочу зайти на ютубчик", "open_site", "youtube.com"), ("зайди в вконтакте", "open_site", "vk.com"),
    ("открой гитхаб пожалуйста", "open_site", "github.com"), ("надо проверить почту", "open_site", "mail.google.com"),
    ("открой кинопоиск", "open_site", "kinopoisk"), ("запусти озон", "open_site", "ozon.ru"),
    ("открой яндекс музыку", "open_site", "music.yandex.ru"), ("открой гугл документы", "open_site", "docs.google.com"),
    ("мне нужен чат джипити", "open_site", "chatgpt.com"), ("открой госуслуги", "open_site", "gosuslugi"),
    ("зайди на авито", "open_site", "avito.ru"), ("открой википедию", "open_site", "wikipedia.org"),
    ("открой хабр", "open_site", "habr.com"), ("включи нетфликс", "open_site", "netflix.com"),
    ("открой example.com", "open_site", "example.com"),
    ("запусти калькулятор", "open_app", "calc"), ("открой диспетчер задач", "open_app", "system-monitor"),
    ("запусти ворд", "open_app", "libreoffice"), ("открой дискорд", "open_app", "discord"),
    ("запусти стим", "open_app", "steam"), ("открой хром", "open_app", "google-chrome"),
    ("запусти фаерфокс", "open_app", "firefox"), ("открой вс код", "open_app", "code"),
    ("включи обс", "open_app", "obs"), ("открой телеграм приложение", "open_app", "telegram"),
    ("запусти виндовс терминал", "open_app", "terminal"), ("нужен паинт", "open_app", "pinta"),
    ("открой настройки вайфая", "open_setting", "wifi"), ("покажи настройки звука", "open_setting", "sound"),
    ("зайди в настройки блютуз", "open_setting", "bluetooth"), ("хочу сменить обои", "open_setting", "background"),
    ("открой параметры экрана", "open_setting", "display"), ("где настройки принтера", "open_setting", "printers"),
    ("открой загрузки", "open_folder", "Downloads"), ("покажи папку с документами", "open_folder", "Documents"),
    ("где мои фотки", "open_folder", "Pictures"), ("открой рабочий стол", "open_folder", "Desktop"), ("открой корзину", "open_folder", "trash"),
    ("найди рецепт пиццы", "search_on", "google.com/search?q=%D1%80"), ("загугли курс евро", "search_on", "google.com"),
    ("найди на ютубе уроки по джаве", "search_on", "youtube.com/results"), ("поищи на озоне наушники", "search_on", "ozon.ru"),
    ("найди в википедии наполеона", "search_on", "wikipedia.org"), ("поищи на авито велосипед", "search_on", "avito.ru"),
    ("найди на гитхабе нейросеть", "search_on", "github.com/search"), ("найди в картах ближайшее кафе", "search_on", "maps"),
    ("закрой хром", "close_app", "pkill"), ("закрой дискорд", "close_app", "pkill"),
    ("добавь громкость", "volume_up", None), ("ничо не слышно", "volume_up", None), ("слишком громко", "volume_down", None),
    ("выключи звук совсем", "mute", None), ("громкость на тридцать процентов", "volume_set", "30"),
    ("сделай поярче", "brightness_up", None), ("экран слепит", "brightness_down", None), ("яркость на 70", "brightness_set", "70"),
    ("поставь на паузу", "play_pause", None), ("давай следующую песню", "next_track", None), ("верни предыдущую песню", "prev_track", None),
    ("сделай скрин", "screenshot", None), ("я отойду заблокируй", "lock", None), ("закрой это окно", "close_window", None),
    ("выруби компьютер", "shutdown", None), ("перезагрузи ноут", "restart", None), ("отправь в спящий режим", "sleep", None),
    ("выключи компьютер через час", "shutdown_in", "+60"), ("очисти корзину", "empty_trash", None),
    ("включи вайфай", "wifi_on", None), ("отключи блютуз", "bluetooth_off", None), ("включи темную тему", "dark_mode", None),
    ("скопируй", "key_copy", None), ("вставь из буфера", "key_paste", None), ("отмени последнее действие", "key_undo", None),
    ("выдели все", "key_select_all", None), ("сохрани файл", "key_save", None), ("новая вкладка", "key_new_tab", None),
    ("закрой вкладку", "key_close_tab", None), ("верни закрытую вкладку", "key_reopen_tab", None), ("обнови страницу", "key_refresh", None),
    ("на весь экран", "key_fullscreen", None), ("переключи окно", "key_switch_window", None), ("сверни все окна", "key_show_desktop", None),
    ("окно влево", "key_snap_left", None), ("режим инкогнито", "key_private_window", None), ("добавь в закладки", "key_bookmark", None),
    ("приблизь страницу", "key_zoom_in", None), ("нажми энтер", "key_press_enter", None), ("открой историю", "key_browser_history", None),
    ("найди на странице слово", "key_find", None), ("создай папку", "key_new_folder", None), ("следующая вкладка", "key_next_tab", None),
    ("сколько времени", "time", None), ("какое сегодня число", "date", None), ("какой день будет завтра", "date", "Завтра"),
    ("который час в токио", "world_time", "Токио"), ("поставь таймер на десять минут", "timer", "10 мин"),
    ("напомни через пять минут позвонить маме", "remind", "позвонить маме"), ("разбуди меня в семь тридцать", "alarm", "07:30"),
    ("отмени таймер", "cancel_timer", None), ("запусти секундомер", "stopwatch_start", None), ("останови секундомер", "stopwatch_stop", None),
    ("сколько будет пять плюс семь", "calc", "12"), ("посчитай 12 умножить на 4", "calc", "48"),
    ("переведи 10 километров в мили", "convert", "6.214"), ("придумай пароль", "password", "Пароль"),
    ("брось кубик", "random", "Выпало"), ("орёл или решка", "random", None), ("случайное число от 5 до 50", "random", "Выпало"),
    ("запиши заметку купить кофе", "note", "купить кофе"), ("добавь в список дел позвонить в банк", "todo_add", "позвонить в банк"),
    ("добавь в список покупок молоко", "shop_add", "молоко"), ("что в списке дел", "todo_show", None),
    ("напечатай привет как дела", "type_text", "привет как дела"),
    ("сколько осталось заряда", "battery", None), ("сколько свободного места на диске", "disk_space", "ГБ"),
    ("какой у меня ip", "ip_address", None), ("сколько занято оперативной памяти", "ram", None), ("загрузка процессора", "cpu", None),
    ("какая погода", "weather", "pogoda"), ("какие новости", "news", "news"), ("какой курс доллара", "currency_rate", None),
    ("как доехать до вокзала", "route", "dir"), ("где ближайшая аптека", "nearby", "аптека"),
    ("как переводится собака", "translate", "translate"), ("что значит слово горизонт", "define_word", "wiktionary"),
    ("включи песню believer", "play_song", "believer"),
    ("расскажи шутку", "joke", None), ("расскажи интересный факт", "fact", None), ("скажи цитату", "quote", None),
    ("что ты умеешь", "help", None), ("привет", "greet", None), ("доброе утро", "good_morning", None),
    ("спокойной ночи", "good_night", None), ("спасибо тебе", "thanks", None), ("как дела", "how_are_you", None),
    ("кто ты", "about", None), ("мне скучно", "bored", None), ("мне грустно", "mood_bad", None), ("ты молодец", "compliment", None),
    ("я устал", "tired", None), ("я тебя люблю", "love", None), ("в чем смысл жизни", "meaning_of_life", None),
    ("я сегодня работал в саду", "none", None), ("завтра будет дождь в Африке", "none", None), ("мой кот спит на диване", "none", None),
]


def main():
    t = time.time()
    net = IntentNet.load(MODEL) if os.path.exists(MODEL) and "--retrain" not in sys.argv else train()
    assert net.labels == LABELS
    bad = low = 0
    for text, want, sub in CASES:
        p = net.predict(text); i = int(p.argmax()); got = net.labels[i]
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            from actions import DOMAIN
            if DOMAIN.search(text.lower()):
                got = "open_site"
            from actions import is_command
            if p[i] >= THRESHOLD and not is_command(got, text):
                got = "none"
            got = refine(got, text)
            reply = execute(got, text, dry=True) if got != "none" else ""
        shown = out.getvalue() + str(reply)
        ok = got == want and (sub is None or sub in shown)
        if p[i] < THRESHOLD and want != "none":
            low += 1
        if not ok:
            bad += 1
            print(f"ОШИБКА: {text!r}: {got} ({p[i]:.0%}) ждали {want}" + (f", в выводе нет {sub!r}: {shown.strip()[:90]!r}" if got == want else ""))
    n = len(CASES)
    print(f"точность: {n - bad}/{n}; ниже порога уверенности (переспросит): {low}; {time.time() - t:.0f} c")
    return bad


if __name__ == "__main__":
    raise SystemExit(1 if main() else 0)

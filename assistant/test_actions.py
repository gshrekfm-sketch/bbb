"""Проверка самих действий (без запуска чего-либо на ПК): разбор чисел, счёт, единицы, таймер, будильник."""
import actions as a
from actions import Ask, execute

def check(intent, text, want):
    got = str(execute(intent, text, dry=True))
    ok = want in got
    print(("ok   " if ok else "FAIL ") + f"{text!r} -> {got}")
    return ok

R = [
    check("calc", "сколько будет сорок пять разделить на девять", "Будет 5."),
    check("calc", "посчитай 12 умножить на 4", "Будет 48."),
    check("calc", "сколько будет 7 минус 10", "Будет -3."),
    check("calc", "реши 10 / 4", "Будет 2.5."),
    check("convert", "переведи 10 километров в мили", "6.214"),
    check("convert", "переведи 100 градусов цельсия в фаренгейта", "212"),
    check("convert", "переведи 5 фунтов в килограммов", "2.268"),
    check("timer", "поставь таймер на сорок пять минут", "45 мин"),
    check("timer", "таймер на 30 секунд", "30 сек"),
    check("timer", "таймер на полчаса", "30 мин"),
    check("timer", "поставь таймер", "На сколько"),
    check("alarm", "разбуди меня в семь тридцать", "07:30"),
    check("alarm", "поставь будильник на 6 вечера", "18:00"),
    check("alarm", "будильник на 8 утра", "08:00"),
    check("open_site", "открой example.com", "example.com"),
    check("open_site", "открой нетфликс", "netflix"), check("open_site", "открой зигзагоид", "Какой сайт"),
    check("search_on", "найди в интернете погоду в москве", "погоду в москве"),
    check("search_on", "найди на ютубе лекции по физике", "youtube.com/results"),
    check("note", "запиши заметку купить хлеб", "купить хлеб"),
    check("random", "случайное число от 5 до 5", "5"),
    check("disk_space", "сколько места", "ГБ"),
    check("date", "дата", "2026"),
]
assert isinstance(execute("note", "запиши", dry=True), Ask)
assert a.numbers(["семь", "тридцать"]) == [7, 30] and a.numbers(["сорок", "пять"]) == [45]
print(f"\n{sum(R)}/{len(R)}")
raise SystemExit(0 if all(R) else 1)

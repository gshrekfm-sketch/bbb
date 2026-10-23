"""Ассистент без интернета. Запуск: python assistant.py [--dry] [--retrain] [--count]

--dry      только показывать, что было бы выполнено
--retrain  переобучить нейросеть заново
--count    сколько команд знает ассистент
"""
import difflib
import json
import os
import sys

from actions import DANGEROUS, DOMAIN, Ask, execute, is_command, refine
from data import LABELS, TITLES, build, command_count
from model import IntentNet, tokenize

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL, USER = os.path.join(HERE, "model.npz"), os.path.join(HERE, "user_phrases.json")
THRESHOLD = 0.65
CANCEL = {"отмена", "не надо", "ничего", "забудь", "стоп", "отменить"}
WRONG = {"не то", "неправильно", "ты ошиблась", "ошибка", "не так"}


def load_user():
    return json.load(open(USER, encoding="utf-8")) if os.path.exists(USER) else []


def train():
    X, y = build(extra=load_user())
    net = IntentNet(LABELS)
    net.fit(X, y)
    net.save(MODEL)
    return net


def find_label(query):
    """Найти команды по описанию: 'ярче' -> [('brightness_up', 'ярче'), ...]"""
    q = tokenize(query)
    scored = []
    for label in LABELS:
        t = tokenize(TITLES.get(label, label))
        s = sum(max((difflib.SequenceMatcher(None, a, b).ratio() for b in t), default=0) for a in q) / max(len(q), 1)
        scored.append((s, label))
    return [(l, TITLES.get(l, l)) for s, l in sorted(scored, reverse=True)[:5]]


def teach(net, text):
    """Спросить, что должна делать фраза, запомнить и переобучиться."""
    print("Что это должно делать? Опиши коротко (например: «ярче», «таймер», «открыть сайт»).")
    q = input("> ").strip()
    if not q:
        return net
    options = find_label(q) + [("none", "это не команда")]
    for n, (_, title) in enumerate(options, 1):
        print(f"  {n}. {title}")
    ans = input("номер (Enter — пропустить): ").strip()
    if not ans.isdigit() or not 1 <= int(ans) <= len(options):
        return net
    label = options[int(ans) - 1][0]
    json.dump(load_user() + [[text, label]], open(USER, "w", encoding="utf-8"), ensure_ascii=False)
    print("Запомнила, переобучаюсь...")
    net = train()
    print("Готово. Повтори команду.")
    return net


def run(intent, text, dry):
    """Выполнить команду (с подтверждением для опасных). Возвращает ответ."""
    if intent in DANGEROUS and input("Точно? (да/нет): ").strip().lower() not in ("да", "yes", "y"):
        return "Отменено."
    return execute(intent, text, dry)


def main():
    if "--count" in sys.argv:
        print(f"Команд: {command_count()}; классов нейросети: {len(LABELS)}")
        return
    dry, retrain = "--dry" in sys.argv, "--retrain" in sys.argv
    net = None if retrain or not os.path.exists(MODEL) else IntentNet.load(MODEL)
    if net is None or net.labels != LABELS:  # нет модели или набор команд изменился
        print("Обучаю нейросеть (около минуты)...")
        net = train()
    print(f"Знаю {command_count()} команд. Говори по-человечески (текстом). «Что ты умеешь» — список, «пока» — выход.")
    pending, last = None, None
    while True:
        try:
            text = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not text:
            continue
        if text.lower() in ("выход", "exit", "quit"):
            break
        if text.lower() in WRONG and last:
            net = teach(net, last)
            continue
        if pending:  # отвечаем на уточняющий вопрос
            intent, pending = pending, None
            if text.lower() in CANCEL:
                print("Хорошо, отмена.")
                continue
            reply = run(intent, text, dry)
        else:
            p = net.predict(text)
            i = int(p.argmax())
            intent, conf = net.labels[i], p[i]
            last = text
            if DOMAIN.search(text.lower()):  # назван адрес сайта — это точно «открыть сайт»
                intent, conf = "open_site", 1.0
            intent = refine(intent, text)
            if conf >= THRESHOLD and not is_command(intent, text):  # слова похожи на команду, но это обычная речь
                intent = "none"
            if conf < THRESHOLD:
                print(f"Не уверена, что поняла ({TITLES.get(intent, intent)}, {conf:.0%}). Скажи «не то», чтобы я научилась.")
                continue
            if intent == "none":
                print("Это не похоже на команду.")
                continue
            reply = run(intent, text, dry)
        print(reply)
        if isinstance(reply, Ask):
            pending = reply.intent
        elif intent in ("bye", "good_night"):
            break


if __name__ == "__main__":
    main()

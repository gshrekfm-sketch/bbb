"""Ассистент без интернета. Запуск: python assistant.py [--dry] [--retrain]

--dry      только показывать, что было бы выполнено
--retrain  переобучить нейросеть заново
"""
import json
import os
import sys

from actions import DANGEROUS, DOMAIN, Ask, execute
from data import LABELS, TITLES, build
from model import IntentNet

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL, USER = os.path.join(HERE, "model.npz"), os.path.join(HERE, "user_phrases.json")
THRESHOLD = 0.6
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


def teach(net, text):
    """Спросить, какой команде соответствует фраза, запомнить и переобучиться."""
    cmds = [l for l in net.labels if l != "none"]
    for n, l in enumerate(cmds, 1):
        print(f"  {n:2}. {TITLES[l]}", end="\n" if n % 3 == 0 else "")
    print("\n   0. это не команда")
    ans = input("номер (Enter — пропустить): ").strip()
    if not ans.isdigit() or int(ans) > len(cmds):
        return net
    label = "none" if ans == "0" else cmds[int(ans) - 1]
    json.dump(load_user() + [[text, label]], open(USER, "w", encoding="utf-8"), ensure_ascii=False)
    print("Запомнила, переобучаюсь...")
    net = train()
    print("Готово. Повтори команду.")
    return net


def run(net, intent, text, dry):
    """Выполнить команду (с подтверждением для опасных). Возвращает ответ."""
    if intent in DANGEROUS and input("Точно? (да/нет): ").strip().lower() not in ("да", "yes", "y"):
        return "Отменено."
    return execute(intent, text, dry)


def main():
    dry, retrain = "--dry" in sys.argv, "--retrain" in sys.argv
    net = None if retrain or not os.path.exists(MODEL) else IntentNet.load(MODEL)
    if net is None or net.labels != LABELS:  # нет модели или набор команд изменился
        print("Обучаю нейросеть (около 15 секунд)...")
        net = train()
    print("Говори по-человечески (текстом). Скажи «что ты умеешь» или «пока».")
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
            reply = run(net, intent, text, dry)
        else:
            p = net.predict(text)
            i = int(p.argmax())
            intent, conf = net.labels[i], p[i]
            if DOMAIN.search(text.lower()):  # назван адрес сайта — это точно «открыть сайт»
                intent, conf = "open_site", 1.0
            last = text
            if conf < THRESHOLD:
                print(f"Не уверена, что поняла ({TITLES[intent]}, {conf:.0%}). Скажи «не то», чтобы я научилась.")
                continue
            if intent == "none":
                print("Это не похоже на команду.")
                continue
            reply = run(net, intent, text, dry)
        print(reply)
        if isinstance(reply, Ask):
            pending = reply.intent
        elif intent == "bye":
            break


if __name__ == "__main__":
    main()

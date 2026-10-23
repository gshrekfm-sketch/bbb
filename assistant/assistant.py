"""Голосовой/текстовый ассистент без интернета. Запуск: python assistant.py [--dry] [--retrain]"""
import json
import os
import sys

from actions import DANGEROUS, execute
from data import LABELS, build
from model import IntentNet

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL, USER = os.path.join(HERE, "model.npz"), os.path.join(HERE, "user_phrases.json")
THRESHOLD = 0.6


def load_user():
    return json.load(open(USER, encoding="utf-8")) if os.path.exists(USER) else []


def train():
    X, y = build(extra=load_user())
    net = IntentNet(LABELS)
    net.fit(X, y)
    net.save(MODEL)
    return net


def main():
    dry, retrain = "--dry" in sys.argv, "--retrain" in sys.argv
    net = None if retrain or not os.path.exists(MODEL) else IntentNet.load(MODEL)
    if net is None or net.labels != LABELS:  # нет модели или набор команд изменился
        print("Обучаю нейросеть (около минуты)...")
        net = train()
    print("Говори по-человечески (текстом). 'выход' — закончить.")
    while True:
        try:
            text = input("> ").strip()
        except EOFError:
            break
        if text.lower() in ("выход", "exit", "quit"):
            break
        if not text:
            continue
        p = net.predict(text)
        i = int(p.argmax())
        intent, conf = net.labels[i], p[i]
        if intent == "none" and conf >= THRESHOLD:
            print("Это не похоже на команду.")
        elif conf >= THRESHOLD:
            if intent in DANGEROUS and input("Точно? (да/нет): ").strip().lower() not in ("да", "yes", "y"):
                print("Отменено.")
                continue
            print(execute(intent, text, dry))
        else:
            print(f"Не уверена ({net.labels[i]}, {conf:.0%}). Чему это соответствует?")
            for n, l in enumerate(net.labels[:-1], 1):
                print(f"  {n}. {l}")
            ans = input("номер (или Enter, чтобы пропустить): ").strip()
            if ans.isdigit() and 1 <= int(ans) <= len(net.labels) - 1:
                data = load_user() + [[text, net.labels[int(ans) - 1]]]
                json.dump(data, open(USER, "w", encoding="utf-8"), ensure_ascii=False)
                net = train()
                print("Запомнила. Повтори команду.")


if __name__ == "__main__":
    main()

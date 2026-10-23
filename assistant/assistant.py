"""Ассистент без интернета. Запуск: python assistant.py [--dry] [--retrain] [--count]

--dry      только показывать, что было бы выполнено
--retrain  переобучить нейросеть заново
--count    сколько команд знает ассистент
--semantic обучить семантическую голову поверх ТВОЕЙ языковой модели. Модель задаётся переменной окружения:
           ASSISTANT_ENCODER=ollama:<модель>  или  st:<папка модели sentence-transformers>
           ASSISTANT_LLM=ollama:<чат-модель>  (необязательно) — выбирает команду, когда сеть не уверена
"""
import difflib
import json
import os
import sys

from actions import DANGEROUS, DOMAIN, Ask, execute, is_command, refine
from data import LABELS, TITLES, build, command_count
from registry import APPS, SITES
from brain import DEFAULT_LLM, LLM, Brain, train_semantic
from model import IntentNet, tokenize

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL, USER = os.path.join(HERE, "model.npz"), os.path.join(HERE, "user_phrases.json")
SEM = os.path.join(HERE, "semantic.npz")
THRESHOLD = 0.65
STRONG = 0.9  # выше этой уверенности фраза считается прямой командой и модель не нужна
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
    ngram = train()
    if net.sem is not None:
        X, y = build(extra=load_user())
        head, _ = train_semantic(X, y, LABELS, SEM, net.encoder)
        net = Brain(ngram, head, net.encoder)
    else:
        net = Brain(ngram)
    print("Готово. Повтори команду.")
    return net


def classify(net, text):
    """-> (команда, уверенность) с защитой от ложных срабатываний."""
    p = net.predict(text)
    i = int(p.argmax())
    intent, conf = net.labels[i], float(p[i])
    if DOMAIN.search(text.lower()):  # назван адрес сайта — это точно «открыть сайт»
        return "open_site", 1.0
    intent = refine(intent, text)
    if conf >= THRESHOLD and not is_command(intent, text):  # слова похожи на команду, но это обычная речь
        return "none", conf
    return intent, conf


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
    if "--semantic" in sys.argv:
        X, y = build(extra=load_user())
        print("Загружаю языковую модель и обучаю семантическую голову (несколько минут)...")
        train_semantic(X, y, LABELS, SEM)
        print("Готово: semantic.npz")
    net = None if retrain or not os.path.exists(MODEL) else IntentNet.load(MODEL)
    if net is None or net.labels != LABELS:  # нет модели или набор команд изменился
        print("Обучаю нейросеть (около минуты)...")
        net = train()
    net, warn = Brain.load(net, SEM, LABELS)
    if warn:
        print(warn)
    router = None
    if DEFAULT_LLM:
        try:
            menu = "\n".join(f"- {t}" for l, t in TITLES.items() if l != "none" and not l.startswith(("key_", "good_", "mood_")))
            known = "Известные программы: " + ", ".join(APPS) + ".\nИзвестные сайты: " + ", ".join(SITES) + "."
            router = LLM(menu=menu, known=known)
        except ValueError as e:
            print(e)
    print(f"Знаю {command_count()} команд (мозг: {net.mode}{' + языковая модель' if router else ''}). Говори по-человечески (текстом). «Что ты умеешь» — список, «пока» — выход.")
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
            intent, conf = classify(net, text)
            last = text
            if router and not (conf >= STRONG and intent != "none"):  # не прямая команда — пусть модель поймёт, чего хочет человек
                try:
                    said = router.understand(text)
                except Exception as e:
                    said = None
                    print(f"(языковая модель недоступна: {type(e).__name__})")
                if said == "none":
                    print("Это не просьба что-то сделать.")
                    continue
                if said:
                    i2, c2 = classify(net, said)
                    if c2 >= THRESHOLD and i2 != "none":
                        print(f"(понял так: «{said}»)")
                        intent, conf, text = i2, c2, said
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

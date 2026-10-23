"""Обучение на непрямой речи: твоя языковая модель придумывает, как люди просят про каждую команду, не называя её.

    export ASSISTANT_LLM=ollama:qwen2.5:7b      # или openai:<модель>@http://localhost:8080/v1
    python generate_data.py                     # ~25 реплик на каждую команду, сохраняется в generated.json
    python assistant.py --retrain               # сеть переобучится с учётом новых данных

Можно запускать повторно: уже готовые команды пропускаются (--force — переделать всё).
"""
import json
import os
import sys

from brain import LLM
from data import GENERATED_PATH, PHRASES, SINGLE_GEN, TITLES


def main():
    llm = LLM()
    done = json.load(open(GENERATED_PATH, encoding="utf-8")) if os.path.exists(GENERATED_PATH) else {}
    todo = [k for k in PHRASES if k != "none" and (k not in done or "--force" in sys.argv)]
    for n, k in enumerate(todo, 1):
        title = TITLES.get(k, k)
        got = llm.paraphrases(title, PHRASES[k][0])
        if len(got) >= 5:
            done[k] = got
        print(f"[{n}/{len(todo)}] {title}: +{len(got)}")
        json.dump(done, open(GENERATED_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    # бытовые реплики, на которые ничего делать не надо — чтобы сеть не срабатывала на обычной болтовне
    if "none" not in done or "--force" in sys.argv:
        neg = []
        for _ in range(4):
            neg += llm.paraphrases("ничего не делать, это просто разговор или бытовое замечание", "вчера было весело", 40)
        done["none"] = list(dict.fromkeys(neg))
        json.dump(done, open(GENERATED_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
        print(f"none: +{len(done['none'])}")


if __name__ == "__main__":
    main()

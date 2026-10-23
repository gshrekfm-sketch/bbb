"""Честная оценка: обучение на части фраз, проверка на спрятанных (других глаголах, названиях, формулировках).

python evaluate.py            # обучить на train, проверить на dev, показать ошибки и кривую «уверенность/точность»
"""
import sys
import time
from collections import Counter

import numpy as np

from data import LABELS, TITLES, build
from model import IntentNet


def evaluate(net, X, y, show=12):
    P = np.stack([net.predict(t) for t in X])
    pred = P.argmax(1)
    conf = P.max(1)
    gold = np.array([net.labels.index(l) for l in y])
    ok = pred == gold
    print(f"dev: {len(X)} фраз, {len(set(y))} классов — точность {ok.mean():.2%}")
    errs = Counter((y[i], net.labels[pred[i]]) for i in np.where(~ok)[0])
    for (a, b), n in errs.most_common(show):
        print(f"   {n:3}× {a} -> {b}")
    print("порог | отвечает | точность среди ответов")
    for th in (0.0, 0.5, 0.65, 0.8, 0.9, 0.95):
        m = conf >= th
        print(f"{th:5.2f} | {m.mean():7.1%} | {ok[m].mean():.2%}")
    return ok.mean()


if __name__ == "__main__":
    t = time.time()
    Xt, yt = build(split="train", seed=1)
    Xd, yd = build(split="dev", per_single=40, per_family=400, per_none=600, seed=7)
    net = IntentNet(LABELS)
    net.fit(Xt, yt)
    print(f"обучение {time.time() - t:.0f} c, train={len(Xt)}")
    evaluate(net, Xd, yd)

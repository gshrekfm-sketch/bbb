"""Маленькая нейросеть (только numpy, офлайн): хэшированные символьные n-граммы -> эмбеддинг -> скрытый слой -> softmax.

Символьные n-граммы дают устойчивость к опечаткам и словоформам ("открой/открыть/откройте").
"""
import json
import re

import numpy as np

BUCKETS = 1 << 15
EMB = 48
HID = 64


def tokenize(text):
    return re.findall(r"[a-zа-я0-9]+", text.lower().replace("ё", "е"))


def _h(s):
    h = 2166136261
    for ch in s.encode("utf-8"):
        h = ((h ^ ch) * 16777619) & 0xFFFFFFFF
    return h % BUCKETS


def featurize(text):
    ids = []
    for w in tokenize(text):
        ids.append(_h("w:" + w))
        p = f"<{w}>"
        for n in (2, 3, 4):
            for i in range(len(p) - n + 1):
                ids.append(_h(p[i:i + n]))
    return np.array(ids or [0])


class IntentNet:
    def __init__(self, labels, seed=0):
        rng = np.random.default_rng(seed)
        self.labels = list(labels)
        k = len(self.labels)
        self.E = rng.normal(0, 0.1, (BUCKETS, EMB))
        self.W1 = rng.normal(0, 0.3, (HID, EMB)); self.b1 = np.zeros(HID)
        self.W2 = rng.normal(0, 0.3, (k, HID)); self.b2 = np.zeros(k)

    def _forward(self, ids):
        h = self.E[ids].mean(0)
        z = self.W1 @ h + self.b1
        a = np.maximum(z, 0)
        lg = self.W2 @ a + self.b2
        e = np.exp(lg - lg.max())
        return h, z, a, e / e.sum()

    def predict(self, text):
        p = self._forward(featurize(text))[3]
        return p

    def fit(self, X, y, epochs=40, lr=0.15, seed=0):
        rng = np.random.default_rng(seed)
        feats = [featurize(t) for t in X]
        idx = {l: i for i, l in enumerate(self.labels)}
        ys = [idx[l] for l in y]
        for ep in range(epochs):
            cur = lr * (1 - ep / epochs) + 0.01
            for i in rng.permutation(len(feats)):
                ids = feats[i]
                h, z, a, p = self._forward(ids)
                d = p.copy(); d[ys[i]] -= 1
                da = self.W2.T @ d
                dz = da * (z > 0)
                dh = self.W1.T @ dz
                self.W2 -= cur * np.outer(d, a); self.b2 -= cur * d
                self.W1 -= cur * np.outer(dz, h); self.b1 -= cur * dz
                np.add.at(self.E, ids, -cur * dh / len(ids))

    def save(self, path):
        np.savez_compressed(path, E=self.E.astype(np.float32), W1=self.W1, b1=self.b1,
                            W2=self.W2, b2=self.b2, labels=json.dumps(self.labels))

    @classmethod
    def load(cls, path):
        d = np.load(path)
        m = cls.__new__(cls)
        m.labels = json.loads(str(d["labels"]))
        m.E, m.W1, m.b1, m.W2, m.b2 = (d[k].astype(np.float64) for k in ("E", "W1", "b1", "W2", "b2"))
        return m

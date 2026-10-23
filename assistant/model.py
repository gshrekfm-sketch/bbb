"""Маленькая нейросеть (только numpy, офлайн): хэшированные символьные n-граммы -> эмбеддинг -> скрытый слой -> softmax.

Символьные n-граммы дают устойчивость к опечаткам и словоформам ("открой/открыть/откройте").
"""
import json
import re

import numpy as np

BUCKETS = 1 << 15
EMB = 64
HID = 128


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

    def fit(self, X, y, epochs=25, lr=0.5, batch=32, seed=0):
        """Мини-батчи: градиент считается сразу по 32 фразам (в ~10 раз быстрее, чем по одной)."""
        rng = np.random.default_rng(seed)
        feats = [featurize(t) for t in X]
        idx = {l: i for i, l in enumerate(self.labels)}
        ys = np.array([idx[l] for l in y])
        n = len(feats)
        for ep in range(epochs):
            cur = lr * (1 - ep / epochs) + 0.02
            order = rng.permutation(n)
            for s in range(0, n, batch):
                bi = order[s:s + batch]
                B = len(bi)
                lens = np.array([len(feats[i]) for i in bi])
                flat = np.concatenate([feats[i] for i in bi])
                starts = np.cumsum(lens) - lens
                H = np.add.reduceat(self.E[flat], starts, axis=0) / lens[:, None]
                Z = H @ self.W1.T + self.b1
                A = np.maximum(Z, 0)
                L = A @ self.W2.T + self.b2
                P = np.exp(L - L.max(1, keepdims=True)); P /= P.sum(1, keepdims=True)
                D = P; D[np.arange(B), ys[bi]] -= 1; D /= B
                dZ = (D @ self.W2) * (Z > 0)
                dH = dZ @ self.W1
                self.W2 -= cur * (D.T @ A); self.b2 -= cur * D.sum(0)
                self.W1 -= cur * (dZ.T @ H); self.b1 -= cur * dZ.sum(0)
                np.add.at(self.E, flat, -cur * B * np.repeat(dH / lens[:, None], lens, axis=0))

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

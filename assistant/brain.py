"""Мозг ассистента: две модели вместе.

  * IntentNet (model.py)  — своя сеть на символьных n-граммах: быстрая, терпит опечатки и словоформы.
  * SemanticHead (здесь)  — предобученный языковой энкодер (понимает СМЫСЛ, перефразы, синонимы, сленг)
                            + наша обучаемая «голова»-классификатор поверх него.
Если энкодер установлен — вероятности усредняются. Нет — работает одна IntentNet.
"""
import json
import os

import numpy as np

import re
import urllib.request

# Какая у тебя языковая модель — задаётся одной переменной окружения:
#   ASSISTANT_ENCODER=ollama:bge-m3                      модель в Ollama (любая, умеющая эмбеддинги: bge-m3, nomic-embed-text...)
#   ASSISTANT_ENCODER=hf:ai-forever/sbert_large_nlu_ru   модели Сбера и любые BERT-модели (папка или имя)
#   ASSISTANT_ENCODER=st:/путь/к/папке/модели            локальная модель Hugging Face (sentence-transformers)
#   ASSISTANT_ENCODER=st:paraphrase-multilingual-MiniLM-L12-v2
#   ASSISTANT_LLM=ollama:qwen2.5:7b                      чат-модель: сама выбирает команду, когда сеть не уверена
DEFAULT_ENCODER = os.environ.get("ASSISTANT_ENCODER", "")
DEFAULT_LLM = os.environ.get("ASSISTANT_LLM", "")
OLLAMA = os.environ.get("OLLAMA_HOST", "http://localhost:11434").rstrip("/")
if not OLLAMA.startswith("http"):
    OLLAMA = "http://" + OLLAMA


def _post(url, payload, timeout=120):
    req = urllib.request.Request(url, json.dumps(payload).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


class OllamaEncoder:
    """Эмбеддинги от модели в Ollama (локальный сервер, интернет не нужен)."""

    def __init__(self, model):
        self.name = "ollama:" + model
        self.model = model

    def encode(self, texts):
        texts, out = list(texts), []
        for i in range(0, len(texts), 64):
            out += _post(f"{OLLAMA}/api/embed", {"model": self.model, "input": texts[i:i + 64]})["embeddings"]
        v = np.asarray(out, dtype=np.float32)
        return v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-9)


def make_encoder(spec=None):
    spec = spec or DEFAULT_ENCODER
    if not spec:
        raise RuntimeError("не задана языковая модель: ASSISTANT_ENCODER=ollama:<модель> или st:<путь/название>")
    kind, _, name = spec.partition(":")
    if kind == "ollama":
        return OllamaEncoder(name)
    if kind == "st":
        return SemanticEncoder(name)
    if kind in ("hf", "sber"):  # обычная модель transformers, в т.ч. ai-forever/sbert_large_nlu_ru
        return HFEncoder(name)
    raise ValueError(f"неизвестный тип модели: {kind}")


# Примеры того, как обычная речь превращается в явную команду. Модель видит их в запросе (few-shot).
SHOTS = [
    ("ничего не слышно", "сделай громче"), ("уши закладывает от звука", "сделай тише"),
    ("тут слишком светло, ничего не видно на экране", "уменьши яркость"), ("глаза болят от этого экрана", "включи тёмную тему"),
    ("надо что-то посчитать", "открой калькулятор"), ("мне нужно поработать с таблицами", "открой эксель"),
    ("хочу написать курсовую", "открой ворд"), ("хочу посмотреть что-нибудь", "открой ютуб"),
    ("хочу послушать музыку", "открой яндекс музыку"), ("надо написать другу", "открой телеграм"),
    ("я отойду на обед", "заблокируй компьютер"), ("на сегодня хватит, пора спать", "выключи компьютер"),
    ("завтра рано вставать", "поставь будильник на семь утра"), ("интересно, как варить борщ", "найди рецепт борща"),
    ("не понимаю слово «бескомпромиссный»", "что значит слово бескомпромиссный"),
    ("не хочу забыть позвонить маме через полчаса", "напомни через 30 минут позвонить маме"),
    ("как проехать к вокзалу", "как доехать до вокзала"), ("надо не забыть купить хлеб", "добавь в список покупок хлеб"),
    ("ой, закрыл не ту вкладку", "верни закрытую вкладку"), ("надо сохранить, что я сделал", "сохрани файл"),
    ("хочу заснять то, что на экране", "сделай скриншот"), ("сколько там до нового года", "сколько дней до нового года"),
    ("надо проверить, что пишут в почте", "открой почту"), ("мне надо в интернет", "открой браузер"),
    ("мне жарко", "none"), ("я хочу пить кофе", "none"), ("вчера было весело", "none"),
]


class LLM:
    """Чат-модель, которая превращает обычную речь в явную команду, понятную ассистенту.
    ASSISTANT_LLM=ollama:<модель>                     модель в Ollama
    ASSISTANT_LLM=openai:<модель>@http://host:port/v1  любой локальный сервер с API как у OpenAI (llama.cpp, LM Studio, vLLM)"""

    def __init__(self, spec=None, menu="", known=""):
        spec = spec or DEFAULT_LLM
        kind, _, rest = spec.partition(":")
        if kind not in ("ollama", "openai") or not rest:
            raise ValueError("ASSISTANT_LLM=ollama:<модель> или openai:<модель>@http://host:port/v1")
        self.kind = kind
        self.model, _, base = rest.partition("@")
        self.base = (base or "http://localhost:8080/v1").rstrip("/")
        shots = "\n".join(f"Человек: {a}\nКоманда: {b}" for a, b in SHOTS)
        self.head = ("Ты — слух голосового ассистента на компьютере. Человек говорит обычными словами, часто не называя действие "
                     "прямо. Твоя задача — понять, чего он хочет, и записать ОДНУ короткую явную команду на русском, которую "
                     "ассистент умеет выполнять. Если фраза не просит ничего сделать на компьютере — ответь none.\n\n"
                     f"Что умеет ассистент:\n{menu}\n\n{known}\n\nПримеры:\n{shots}\n\n")

    def complete(self, prompt, max_tokens=60):
        if self.kind == "ollama":
            r = _post(f"{OLLAMA}/api/generate", {"model": self.model, "prompt": prompt, "stream": False,
                                                 "options": {"temperature": 0, "num_predict": max_tokens}})
            return r.get("response", "")
        headers = {"Content-Type": "application/json", "Authorization": "Bearer " + os.environ.get("OPENAI_API_KEY", "none")}
        body = json.dumps({"model": self.model, "temperature": 0, "max_tokens": max_tokens,
                           "messages": [{"role": "user", "content": prompt}]}).encode()
        with urllib.request.urlopen(urllib.request.Request(self.base + "/chat/completions", body, headers), timeout=120) as r:
            return json.loads(r.read())["choices"][0]["message"]["content"]

    def understand(self, text):
        """-> явная команда ('открой калькулятор'), 'none' или None, если модель ответила невнятно."""
        out = self.complete(self.head + f"Человек: {text}\nКоманда:").strip()
        line = out.splitlines()[0].strip() if out else ""
        line = re.sub(r"^(команда\s*:)\s*", "", line, flags=re.I).strip(" «»\"'`.")
        if not line or len(line) > 120:
            return None
        return "none" if line.lower().startswith(("none", "нет", "ничего")) else line

    def paraphrases(self, title, example, n=25):
        """Для обучения: n разных непрямых способов попросить про это. -> список строк."""
        out = self.complete(
            f"Голосовой ассистент умеет: «{title}» (например: «{example}»). Люди редко говорят командами — чаще описывают "
            f"ситуацию, желание или проблему. Придумай {n} разных коротких реплик на русском (разговорных, со сленгом, "
            "без повторов), после которых ассистент должен выполнить это действие. Верни только JSON-массив строк.", 1500)
        m = re.search(r"\[.*\]", out, re.S)
        try:
            return [s.strip() for s in json.loads(m.group()) if isinstance(s, str) and 2 < len(s) < 100] if m else []
        except ValueError:
            return []


class HFEncoder:
    """Любая модель Hugging Face (папка или имя), в том числе модели Сбера: sbert_large_nlu_ru, ruBert, ruRoberta.
    Вектор фразы = среднее по токенам (mean pooling), как в карточке sbert_large_nlu_ru.
    Нужно: pip install torch transformers"""

    def __init__(self, name, max_len=64):
        import torch
        from transformers import AutoModel, AutoTokenizer
        self.name, self.max_len, self.torch = "hf:" + name, max_len, torch
        self.tok = AutoTokenizer.from_pretrained(name)
        self.model = AutoModel.from_pretrained(name).eval()
        self.prefix = os.environ.get("ASSISTANT_PREFIX", "")  # для FRIDA: "paraphrase: "

    def encode(self, texts):
        torch, texts, out = self.torch, list(texts), []
        with torch.no_grad():
            for i in range(0, len(texts), 32):
                enc = self.tok([self.prefix + t for t in texts[i:i + 32]], padding=True, truncation=True,
                               max_length=self.max_len, return_tensors="pt")
                h = self.model(**enc).last_hidden_state
                m = enc["attention_mask"].unsqueeze(-1).to(h.dtype)
                v = (h * m).sum(1) / m.sum(1).clamp(min=1e-9)
                out.append(torch.nn.functional.normalize(v, dim=1).numpy())
        return np.concatenate(out).astype(np.float32)


class SemanticEncoder:
    """Обёртка над sentence-transformers (локальная папка или имя модели). Работает офлайн."""

    def __init__(self, name):
        from sentence_transformers import SentenceTransformer  # pip install sentence-transformers
        self.name = "st:" + name
        self.model = SentenceTransformer(name)

    def encode(self, texts):
        return np.asarray(self.model.encode(list(texts), batch_size=64, normalize_embeddings=True,
                                            show_progress_bar=len(texts) > 500), dtype=np.float32)


class SemanticHead:
    """Двухслойная сеть поверх эмбеддингов предложения."""

    def __init__(self, labels, dim, hid=512, seed=0):
        rng = np.random.default_rng(seed)
        self.labels, self.dim = list(labels), dim
        self.W1 = rng.normal(0, 1 / np.sqrt(dim), (hid, dim)); self.b1 = np.zeros(hid)
        self.W2 = rng.normal(0, 1 / np.sqrt(hid), (len(labels), hid)); self.b2 = np.zeros(len(labels))

    def probs(self, V):
        A = np.maximum(V @ self.W1.T + self.b1, 0)
        L = A @ self.W2.T + self.b2
        P = np.exp(L - L.max(1, keepdims=True))
        return P / P.sum(1, keepdims=True)

    def fit(self, V, y, epochs=40, lr=0.3, batch=64, seed=0):
        rng = np.random.default_rng(seed)
        idx = {l: i for i, l in enumerate(self.labels)}
        ys = np.array([idx[l] for l in y])
        V = V.astype(np.float64)
        n = len(V)
        for ep in range(epochs):
            cur = lr * (1 - ep / epochs) + 0.01
            order = rng.permutation(n)
            for s in range(0, n, batch):
                bi = order[s:s + batch]
                H = V[bi]
                Z = H @ self.W1.T + self.b1
                A = np.maximum(Z, 0)
                L = A @ self.W2.T + self.b2
                P = np.exp(L - L.max(1, keepdims=True)); P /= P.sum(1, keepdims=True)
                D = P; D[np.arange(len(bi)), ys[bi]] -= 1; D /= len(bi)
                dZ = (D @ self.W2) * (Z > 0)
                self.W2 -= cur * (D.T @ A); self.b2 -= cur * D.sum(0)
                self.W1 -= cur * (dZ.T @ H); self.b1 -= cur * dZ.sum(0)

    def save(self, path, encoder_name):
        np.savez_compressed(path, W1=self.W1, b1=self.b1, W2=self.W2, b2=self.b2,
                            labels=json.dumps(self.labels), encoder=encoder_name)

    @classmethod
    def load(cls, path):
        d = np.load(path)
        h = cls.__new__(cls)
        h.labels = json.loads(str(d["labels"]))
        h.W1, h.b1, h.W2, h.b2 = (d[k].astype(np.float64) for k in ("W1", "b1", "W2", "b2"))
        h.dim = h.W1.shape[1]
        h.encoder_name = str(d["encoder"])
        return h


class Brain:
    """Единая точка: predict(text) -> вероятности по меткам."""

    def __init__(self, ngram, sem=None, encoder=None, w_sem=0.6):
        self.ngram, self.sem, self.encoder, self.w_sem = ngram, sem, encoder, w_sem
        self.labels = ngram.labels
        if sem is not None:
            assert sem.labels == ngram.labels

    @property
    def mode(self):
        return "семантика + n-граммы" if self.sem is not None else "n-граммы"

    def predict(self, text):
        p = self.ngram.predict(text)
        if self.sem is None:
            return p
        q = self.sem.probs(self.encoder.encode([text]))[0]
        return (1 - self.w_sem) * p + self.w_sem * q

    @classmethod
    def load(cls, ngram, sem_path, labels):
        """Подключить семантику, если файл головы есть и энкодер доступен; иначе тихо работать без неё."""
        if not os.path.exists(sem_path):
            return cls(ngram), None
        try:
            head = SemanticHead.load(sem_path)
            if head.labels != list(labels):
                return cls(ngram), "набор команд изменился — переобучи семантику: python assistant.py --semantic"
            return cls(ngram, head, make_encoder(head.encoder_name)), None
        except Exception as e:  # нет библиотеки / модели / диска
            return cls(ngram), f"семантическая модель недоступна ({type(e).__name__}); работаю на n-граммах"


def train_semantic(X, y, labels, path, encoder=None):
    """Закодировать уникальные фразы энкодером и обучить голову. Возвращает (head, encoder)."""
    encoder = encoder or make_encoder()
    uniq = sorted(set(X))
    emb = dict(zip(uniq, encoder.encode(uniq)))
    V = np.stack([emb[t] for t in X])
    head = SemanticHead(labels, V.shape[1])
    head.fit(V, y)
    head.save(path, encoder.name)
    return head, encoder

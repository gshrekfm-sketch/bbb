"""Проверка подключения языковой модели на заглушке Ollama (настоящая модель здесь недоступна, проверяется проводка:
запросы /api/embed и /api/generate, обучение головы, ансамбль, роутер)."""
import hashlib, json, os, threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import numpy as np

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if self.path == "/api/embed":  # псевдо-эмбеддинг: хэшированные триграммы -> 128 чисел
            out = []
            for t in body["input"]:
                v = np.zeros(128)
                for i in range(len(t) - 2):
                    v[int(hashlib.md5(t[i:i + 3].encode()).hexdigest(), 16) % 128] += 1
                out.append(v.tolist())
            res = {"embeddings": out}
        elif "JSON-массив" in body["prompt"]:
            res = {"response": 'Вот: ["ничего не слышу", "звук еле слышен", "уши не слышат", "а погромче нельзя"]'}
        else:  # «понимание»: подставляем явную команду для известной нам фразы
            res = {"response": "Команда: «открой калькулятор»." if "посчитать" in body["prompt"].rsplit("Человек:", 1)[-1] else "none"}
        data = json.dumps(res).encode()
        self.send_response(200); self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)

srv = HTTPServer(("127.0.0.1", 0), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
os.environ["OLLAMA_HOST"] = f"127.0.0.1:{srv.server_port}"

import brain
from assistant import MODEL
from data import LABELS, TITLES, build
from model import IntentNet

enc = brain.make_encoder("ollama:fake")
X, y = build(per_single=20, per_family=100)
head, enc = brain.train_semantic(X, y, LABELS, "/tmp/sem_test.npz", enc)
loaded, warn = brain.Brain.load(IntentNet.load(MODEL), "/tmp/sem_test.npz", LABELS)
assert warn is None and loaded.sem is not None, warn
p = loaded.predict("скопируй это"); assert abs(p.sum() - 1) < 1e-6
llm = brain.LLM("ollama:fake", menu="- громче", known="")
said = llm.understand("мне надо кое-что посчитать")
assert said == "открой калькулятор", said
assert llm.understand("вчера было весело") == "none"
assert len(llm.paraphrases("громче", "сделай громче")) == 4
from assistant import classify
from actions import execute
intent, conf = classify(IntentNet.load(MODEL), said)
assert intent == "open_app", intent
print("проводка языковой модели работает:", loaded.mode, "| «мне надо посчитать» ->", said, "->", intent, "|", execute(intent, said, dry=True))

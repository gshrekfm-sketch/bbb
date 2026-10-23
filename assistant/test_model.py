"""Проверка на фразах, которых НЕТ в обучении (перефразы, сленг, опечатки)."""
import time

from assistant import LABELS
from data import build
from model import IntentNet

CASES = [
    ("мне бы в интернет выйти", "open_browser"), ("вруби хромиум пожалуйста", "open_browser"),
    ("открой браузер", "open_browser"), ("запусти фаерфокс", "open_browser"), ("откройте браузер плиз", "open_browser"),
    ("хочу посмотреть ютуб", "open_site"), ("зайди в вконтакте", "open_site"), ("открой ютубб", "open_site"),
    ("надо проверить почту", "open_site"), ("включи музыку", "open_site"),
    ("запусти калькулятор", "open_app"), ("открой блокнот", "open_app"), ("нужен калькулятр", "open_app"),
    ("хочу открыть проводник", "open_app"), ("открой консоль", "open_app"),
    ("найди рецепт пиццы", "search"), ("загугли курс евро", "search"), ("поищи в интернете погоду", "search"),
    ("добавь громкость", "volume_up"), ("ничо не слышно сделай погромче", "volume_up"), ("громкость вверх", "volume_up"),
    ("слишком громко", "volume_down"), ("убавь немного", "volume_down"), ("потише пожалуйста", "volume_down"),
    ("выключи звук совсем", "mute"), ("сколько времени", "time"), ("какой сейчас час", "time"),
    ("привет", "none"), ("как дела", "none"), ("спасибо", "none"),
]

t = time.time()
net = IntentNet(LABELS)
X, y = build()
net.fit(X, y)
print(f"обучение: {time.time() - t:.1f} c, примеров: {len(X)}")
ok = 0
for text, want in CASES:
    p = net.predict(text); got = net.labels[int(p.argmax())]
    ok += got == want
    if got != want:
        print(f"  ОШИБКА: {text!r}: {got} ({p.max():.0%}), ждали {want}")
print(f"точность: {ok}/{len(CASES)}")

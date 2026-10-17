"""
Reference build for every table + chart recipe in charts.md:
  Многоугольник распределения, Функция распределения F(x), Пакет анализа
  (описательная статистика + гистограмма), полигон частот / относительных
  частот, кумулята частот / относительных частот (дискретный ряд),
  гистограмма частот / относительных частот, кумулята интервального ряда.

usage: python3 example_charts.py out.xlsx [seed]
"""
import sys

from openpyxl.utils import get_column_letter as col

import xlmath as xm

out = sys.argv[1] if len(sys.argv) > 1 else "example_charts.xlsx"
seed = int(sys.argv[2]) if len(sys.argv) > 2 else None
wb = xm.new_book(author="Сидоров С.С.", seed=seed)

# ------------------------------------------ многоугольник распределения --
ws = xm.sheet(wb, "Многоугольник")
xm.header(ws, "Закон распределения ДСВ X")
xs, ps = [0, 1, 2, 3], [0.1, 0.3, 0.4, 0.2]
k = len(xs)
t = xm.htable(ws, 3, 1, [("x_i", xs), ("p_i", ps)], n=k)
xm.put(ws, f"A{t['_next']}", "сумма p_i")
xm.put(ws, f"B{t['_next']}", f"=SUM({t['p_i']})")
xm.add_scatter_chart(ws, x=t["x_i"], y=t["p_i"], anchor="A8",
                     title="Многоугольник распределения", x_title="xi", y_title="pi", name="pi")
xm.fit_columns(ws)

# ------------------------------------------------- функция распределения --
ws = xm.sheet(wb, "F(x)")
xm.header(ws, "Функция распределения F(x)")
t = xm.htable(ws, 3, 1, [("x_i", xs), ("p_i", ps)], n=k)
p_row = 4
heads = [f"x<={xs[0]}"] + [f"{a}<x<={b}" for a, b in zip(xs, xs[1:])] + [f"x>{xs[-1]}"]
f_vals = [0] + [f"=SUM($B${p_row}:{col(1 + j)}{p_row})" for j in range(1, k + 1)]
f = xm.htable(ws, 7, 1, [("x", heads), ("F(x)", f_vals)], n=k + 1)
f_row = 8
# chart data: horizontal steps, an empty column between them (gap in the line)
gx, gy = [], []
for j in range(k + 1):
    left = f"={col(2 + j - 1)}3" if j else f"=B3-1"
    right = f"={col(2 + j)}3" if j < k else f"={col(1 + k)}3+1"
    gx += [left, right, None]
    gy += [f"={col(2 + j)}{f_row}"] * 2 + [None]
gx, gy = gx[:-1], gy[:-1]
xm.text(ws, 11, "для графика")
g = xm.htable(ws, 12, 1, [("x", gx), ("F", gy)], n=len(gx))
xm.add_scatter_chart(ws, x=g["x"], y=g["F"], anchor="A16",
                     title="График функции распределения", x_title="x", y_title="F(x)", name="F(x)",
                     x_from_zero=False)
xm.fit_columns(ws)

# --------------------------------------------------------- пакет анализа --
ws = xm.sheet(wb, "Пакет анализа")
data = [12, 15, 11, 18, 14, 15, 17, 13, 16, 15, 19, 12, 14, 16, 15, 13, 17, 18, 14, 16]
xm.text(ws, 1, "Выборка")
for i, v in enumerate(data):
    xm.put(ws, f"A{2 + i}", v)
xm.descriptive_stats(ws, 1, 3, data)
hist = xm.toolpak_histogram(ws, 17, 3, data, bins=[12, 14, 16, 18, 20])
xm.add_bar_chart(ws, cats=hist["bins"], values=hist["freq"], anchor="G17",
                 title="Гистограмма", x_title="Карман", y_title="Частота", name="Частота")
xm.fit_columns(ws)

# ------------------------------------------------------ дискретный ряд --
ws = xm.sheet(wb, "Дискретный ряд")
xm.header(ws, "Дискретный вариационный ряд")
vx, vn = [2, 3, 4, 5, 6, 7], [3, 8, 12, 15, 7, 5]
k = len(vx)
last = col(1 + k)
t = xm.htable(ws, 3, 1, [
    ("x_i", vx),
    ("n_i", vn),
    ("w_i", f"={{c}}4/SUM($B$4:${last}$4)"),
    ("n_i^{нак}", "=SUM($B$4:{c}4)"),
    ("w_i^{нак}", "=SUM($B$5:{c}5)"),
], n=k)
xm.put(ws, f"A{t['_next']}", "n=")
xm.put(ws, f"B{t['_next']}", f"=SUM({t['n_i']})")
xm.add_scatter_chart(ws, x=t["x_i"], y=t["n_i"], anchor="A11",
                     title="Полигон частот", x_title="xi", y_title="ni", name="ni")
xm.add_scatter_chart(ws, x=t["x_i"], y=t["w_i"], anchor="J11",
                     title="Полигон относительных частот", x_title="xi", y_title="wi", name="wi")
xm.add_scatter_chart(ws, x=t["x_i"], y=t["n_i^{нак}"], anchor="A37",
                     title="Кумулята частот", x_title="xi", y_title="ni нак", name="ni нак")
xm.add_scatter_chart(ws, x=t["x_i"], y=t["w_i^{нак}"], anchor="J37",
                     title="Кумулята относительных частот", x_title="xi", y_title="wi нак", name="wi нак")
xm.fit_columns(ws)

# ----------------------------------------------------- интервальный ряд --
ws = xm.sheet(wb, "Интервальный ряд")
xm.header(ws, "Интервальный вариационный ряд")
lows, freqs, h = [45, 51, 57, 63, 69], [10, 7, 15, 16, 12], 6
k = len(lows)
last = col(1 + k)
t = xm.htable(ws, 3, 1, [
    ("Интервал", [f"{a}-{a + h}" for a in lows]),
    ("n_i", freqs),
    ("w_i", f"={{c}}4/SUM($B$4:${last}$4)"),
], n=k)
xm.text(ws, t["_next"], "последний интервал \"69 и выше\" закрыт по ширине h=6")
# cumulate: points at the interval borders, starting from 0 at the lower one
xm.text(ws, 8, "для кумуляты")
c = xm.htable(ws, 9, 1, [
    ("x", [lows[0]] + [f"={col(1 + j)}9+{h}" for j in range(1, k + 1)]),
    ("n_x^{нак}", [0] + [f"=SUM($B$4:{col(1 + j)}4)" for j in range(1, k + 1)]),
], n=k + 1)
xm.add_bar_chart(ws, cats=t["Интервал"], values=t["n_i"], anchor="A13",
                 title="Гистограмма частот", x_title="Интервалы", y_title="ni", name="ni")
xm.add_bar_chart(ws, cats=t["Интервал"], values=t["w_i"], anchor="J13",
                 title="Гистограмма относительных частот", x_title="Интервалы", y_title="wi", name="wi")
xm.add_scatter_chart(ws, x=c["x"], y=c["n_x^{нак}"], anchor="A39",
                     title="Кумулята", x_title="x", y_title="ni нак", name="ni нак")
xm.fit_columns(ws)

xm.save(wb, out)
print(out)

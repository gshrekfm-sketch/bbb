"""
Reference build for the statistics RGR (methodology.md): interval series
with an open last interval, sample characteristics, a histogram and a
polygon of relative frequencies with the data laid out in rows.
Data: n = 60, intervals 45-51 ... "69 и выше" (closed by width h = 6 as 69-75).
Expected: XВ = 61,3; DВ = 64,91; σВ = 8,0567; S^2 = 66,0102; V = 13,1431 %.

usage: python3 example_stats.py out.xlsx [seed]
"""
import sys

import xlmath as xm

out = sys.argv[1] if len(sys.argv) > 1 else "example_stats.xlsx"
seed = int(sys.argv[2]) if len(sys.argv) > 2 else None
wb = xm.new_book(author="Петров П.П.", seed=seed)

lows = [45, 51, 57, 63, 69]
freqs = [10, 7, 15, 16, 12]
k = len(lows)

# ------------------------------------------------------------ задание 1 --
ws = xm.sheet(wb, "Задание 1")
r = xm.header(ws, "РГР. Задание 1", "Вариант 12", "Петров П.П., гр. ЭК-22")
top = r + xm.gap(ws)
cols = ["Интервал", "Нижняя граница", "Верхняя граница", "Середина x_i", "n_i",
        "x_i*n_i", "(x_i-X_В)", "(x_i-X_В)^2", "(x_i-X_В)^2*n_i"]
names = [f"{a}-{a + 6}" for a in lows]
xb = f"$F${top + k + 4}"                       # X_В cell below the table
end = xm.table(ws, top, cols, rows=k, cols=[
    names, lows, "=B{r}+6", "=(B{r}+C{r})/2", freqs,
    "=D{r}*E{r}", f"=D{{r}}-{xb}", "=G{r}^2", "=H{r}*E{r}"])
f, l = top + 1, end - 1
xm.put(ws, f"A{end}", "Σ", bold=True, border=True)
for col in "BCDGH":
    xm.put(ws, f"{col}{end}", None, border=True)
for col in "EFI":
    xm.put(ws, f"{col}{end}", f"=SUM({col}{f}:{col}{l})", bold=True, border=True)
xm.text(ws, end + 1, "последний интервал \"69 и выше\" закрыт по ширине h=6")

r = end + 3
p = xm.params(ws, r, [
    ("X_В=", f"=F{end}/E{end}"),
    ("D_В=", f"=I{end}/E{end}"),
    ("σ_В=", "=SQRT({DВ})"),
    ("S^2=", f"={{DВ}}*E{end}/(E{end}-1)"),
    ("S=", "=SQRT({S2})"),
    ("V,%=", "={σВ}/{XВ}*100"),
], col=5, title=None)
assert p["XВ"] == xb, (p["XВ"], xb)
xm.fit_columns(ws)

# ------------------------------------------------------------ графики --
ws = xm.sheet(wb, "Графики")
xm.text(ws, 1, "Данные для графиков")
src = "'Задание 1'!"
h = xm.htable(ws, 3, 1, [
    ("Интервал", names),
    ("x_i", [f"={src}D{f + j}" for j in range(k)]),
    ("w_i", [f"={src}E{f + j}/{src}$E${end}" for j in range(k)]),
], n=k)
xm.put(ws, f"A{h['_next']}", "сумма w_i")
xm.put(ws, f"B{h['_next']}", f"=SUM({h['w_i']})")
xm.add_bar_chart(ws, cats=h["Интервал"], values=h["w_i"], anchor="A9",
                 title="Гистограмма относительных частот", x_title="Интервалы", y_title="w_i", name="wi")
xm.add_scatter_chart(ws, x=h["x_i"], y=h["w_i"], anchor="J9",
                     title="Полигон относительных частот", x_title="xi", y_title="wi", name="wi")
xm.fit_columns(ws)

xm.save(wb, out)
print(out)

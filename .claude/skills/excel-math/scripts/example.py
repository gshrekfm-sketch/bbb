"""
Reference build: two tasks of a typical "численные методы" lab.
  1) integral of sin(x)/x on [1; 2], trapezoid rule, n = 10 (exact 0.659330)
  2) 3x3 linear system by inverse matrix, with a check A*X = B

usage: python3 example.py out.xlsx [seed]
"""
import sys

import xlmath as xm

out = sys.argv[1] if len(sys.argv) > 1 else "example.xlsx"
seed = int(sys.argv[2]) if len(sys.argv) > 2 else None
wb = xm.new_book(author="Иванов И.И.", seed=seed)

# ------------------------------------------------------------ задание 1 --
ws = xm.sheet(wb, "Задание 1")
r = xm.header(ws, "Лабораторная работа 2. Численное интегрирование",
              "Вариант 7", "Выполнил: Иванов И.И., гр. ИВТ-21")
r = xm.text(ws, r + 1, "Вычислить интеграл от sin(x)/x на отрезке [1;2] методом трапеций, n=10")
p = xm.params(ws, r + xm.gap(ws), [("a=", 1), ("b=", 2), ("n=", 10), ("h=", "=({b}-{a})/{n}")])
top = p["_next"] + xm.gap(ws)
end = xm.table(ws, top, ["i", "x_i", "f(x_i)", "k_i", "k_i*f(x_i)"], rows=11, params=p,
               cols=["={i0}", "={a}+A{r}*{h}", "=SIN(B{r})/B{r}",
                     "=IF(OR(A{r}=0,A{r}={n}),1,2)", "=C{r}*D{r}"])
f, l = top + 1, end - 1
xm.text(ws, end, "сумма", col=4)
xm.put(ws, f"E{end}", f"=SUM(E{f}:E{l})")
r = end + xm.gap(ws)
xm.answer(ws, r, "I=", f"={p['h']}/2*E{end}")
r = xm.text(ws, r + 2, "Точное значение (по таблице) I=")
xm.put(ws, f"D{r - 1}", 0.659330)
xm.answer(ws, r, "погрешность", f"=ABS(B{r - 3}-D{r - 1})")
xm.answer(ws, r + 2, "Ответ:", f"=B{r - 3}")
xm.add_scatter_chart(ws, x=f"B{f}:B{l}", y=f"C{f}:C{l}", anchor="H6", title="f(x)=sin(x)/x")
xm.fit_columns(ws)

# ------------------------------------------------------------ задание 2 --
ws = xm.sheet(wb, "Задание 2")
r = xm.header(ws, "Задание 2. Решить систему матричным методом")
r += 1
xm.text(ws, r, "A")
xm.text(ws, r, "B", col=6)
a_rng = xm.matrix(ws, r + 1, 2, [[2, 1, -1], [1, 3, 2], [3, -1, 1]])
b_rng = xm.matrix(ws, r + 1, 6, [[3], [13], [4]])
r += 5
xm.text(ws, r, "det A=")
xm.put(ws, f"B{r}", f"=MDETERM({a_rng})")
r += xm.gap(ws) + 1
xm.text(ws, r, "A^{-1}")
inv = f"B{r + 1}:D{r + 3}"
xm.array_formula(ws, inv, f"=MINVERSE({a_rng})")
r += 5
xm.text(ws, r, "X=A^{-1}*B")
x_rng = f"B{r + 1}:B{r + 3}"
xm.array_formula(ws, x_rng, f"=MMULT({inv},{b_rng})")
for i in range(3):
    xm.put(ws, f"A{r + 1 + i}", f"x_{i + 1}=")
xs = r + 1
r += 4 + xm.gap(ws)
xm.text(ws, r, "Проверка A*X")
xm.array_formula(ws, f"B{r + 1}:B{r + 3}", f"=MMULT({a_rng},{x_rng})")
r += 5
xm.text(ws, r, "Ответ:")
xm.put(ws, f"B{r}", f"=B{xs}")
xm.put(ws, f"C{r}", f"=B{xs + 1}")
xm.put(ws, f"D{r}", f"=B{xs + 2}")
xm.fit_columns(ws)

xm.save(wb, out)
print(out)

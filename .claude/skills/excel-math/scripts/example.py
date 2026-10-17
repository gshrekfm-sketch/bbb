"""
Reference build: two tasks of a typical "численные методы" lab.
  1) ∫ sin(x)/x dx on [1; 2], trapezoid rule, n = 10 (exact ≈ 0.659330)
  2) 3x3 linear system by inverse matrix, with a check A·X = B

usage: python3 example.py out.xlsx
"""
import sys

import xlmath as xm

out = sys.argv[1] if len(sys.argv) > 1 else "example.xlsx"
wb = xm.new_book(author="Иванов И.И.")

# ------------------------------------------------------------ задание 1 --
ws = xm.sheet(wb, "Задание 1")
r = xm.header(ws, "Лабораторная работа №2. Численное интегрирование",
              "Вариант 7", "Выполнил: Иванов И.И., гр. ИВТ-21")
r = xm.text(ws, r + 1, "Условие: вычислить интеграл sin(x)/x на [1;2] методом трапеций, n = 10")
p = xm.params(ws, r + 1, [("a =", 1), ("b =", 2), ("n =", 10), ("h =", "=({b}-{a})/{n}")])
top = p["_next"] + 1
end = xm.table(ws, top, ["i", "x", "f(x)", "k"], rows=11, params=p,
               cols=["={i0}", "={a}+A{r}*{h}", "=SIN(B{r})/B{r}", "=IF(OR(A{r}=0,A{r}={n}),1,2)"],
               fmts=["General", "0.0", xm.NUM_FMT, "General"])
f, l = top + 1, end - 1
xm.text(ws, end + 1, "по формуле трапеций: I = h/2 * сумма k*f(x)")
xm.answer(ws, end + 2, "Ответ: I ≈", f"={p['h']}/2*SUMPRODUCT(C{f}:C{l},D{f}:D{l})", fmt="0.00000")
ws.cell(row=end + 4, column=1, value="Проверка:")
ws.cell(row=end + 4, column=2, value=0.659330)
ws.cell(row=end + 4, column=3, value="точное (табл.)")
xm.answer(ws, end + 5, "Погрешность", f"=ABS(B{end + 2}-B{end + 4})", fmt="0.000000", bold_only=True)
xm.add_scatter_chart(ws, x=f"B{f}:B{l}", y=f"C{f}:C{l}", anchor="G4",
                     title="График f(x) = sin(x)/x", x_title="x", y_title="f(x)")
xm.fit_columns(ws)

# ------------------------------------------------------------ задание 2 --
ws = xm.sheet(wb, "Задание 2")
r = xm.header(ws, "Задание 2. Решение СЛАУ матричным методом")
r = xm.text(ws, r + 1, "Условие: решить систему AX = B через обратную матрицу")
xm.text(ws, r + 1, "A =", bold=True)
xm.text(ws, r + 1, "B =", bold=True, col=6)
a_rng = xm.matrix(ws, r + 2, 2, [[2, 1, -1], [1, 3, 2], [3, -1, 1]])
b_rng = xm.matrix(ws, r + 2, 6, [[3], [13], [4]])
r += 6
xm.text(ws, r, "det A =", bold=True)
ws.cell(row=r, column=2, value=f"=MDETERM({a_rng})").number_format = "0.00"
r += 2
xm.text(ws, r, "A^(-1) =", bold=True)
inv = f"B{r + 1}:D{r + 3}"
xm.array_formula(ws, inv, f"=MINVERSE({a_rng})")
r += 5
xm.text(ws, r, "X = A^(-1)*B", bold=True)
x_rng = f"B{r + 1}:B{r + 3}"
xm.array_formula(ws, x_rng, f"=MMULT({inv},{b_rng})", fmt="0.00")
for i, name in enumerate(["x1", "x2", "x3"]):
    ws.cell(row=r + 1 + i, column=1, value=name + " =")
r += 5
xm.text(ws, r, "Проверка: A*X =", bold=True)
xm.array_formula(ws, f"B{r + 1}:B{r + 3}", f"=MMULT({a_rng},{x_rng})", fmt="0.00")
r += 5
xm.answer(ws, r, "Ответ: x1, x2, x3 =", f"=B{r - 9}", fmt="0.00")
ws.cell(row=r, column=3, value=f"=B{r - 8}").number_format = "0.00"
ws.cell(row=r, column=4, value=f"=B{r - 7}").number_format = "0.00"
for col in "CD":
    ws[f"{col}{r}"].fill = xm.ANSWER_FILL
    ws[f"{col}{r}"].border = xm.BORDER
xm.fit_columns(ws)

xm.save(wb, out)
print(out)

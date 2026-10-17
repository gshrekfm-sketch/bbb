"""
Small openpyxl helpers for laying out math assignments the way a student
would in Excel: header, condition, parameter block, a table filled with one
formula dragged down the rows, an answer cell, an optional chart.

Placeholders in formulas (str.format style):
 - {a}, {h}, ... -> absolute ref of a parameter from params(), e.g. $B$5
 - {r}           -> current row inside table()
 - {i0}, {i1}    -> row index inside table(), counted from 0 / from 1
"""
import datetime as dt
import re

from openpyxl import Workbook
from openpyxl.chart import Reference, ScatterChart, Series
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.formula import ArrayFormula

THIN = Side(style="thin", color="000000")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
HEAD_FONT = Font(bold=True)
TITLE_FONT = Font(bold=True, size=12)
ANSWER_FILL = PatternFill("solid", fgColor="FFFF00")
CENTER = Alignment(horizontal="center", vertical="center")
NUM_FMT = "0.0000"


def new_book(author):
    wb = Workbook()
    wb._xlmath_fresh = True
    p = wb.properties
    p.creator = author
    p.lastModifiedBy = author
    return wb


def sheet(wb, title):
    if getattr(wb, "_xlmath_fresh", False):
        wb._xlmath_fresh = False
        ws = wb.active
        ws.title = title
        return ws
    return wb.create_sheet(title)


def _fill(formula, ctx):
    return formula.format_map(ctx) if isinstance(formula, str) else formula


def _put(ws, ref, value, fmt=NUM_FMT):
    cell = ws[ref]
    cell.value = value
    if isinstance(value, float) or (isinstance(value, str) and value.startswith("=")):
        cell.number_format = fmt
    return cell


def header(ws, title, *lines):
    """Title in A1 plus a few plain lines under it. Returns next free row."""
    ws["A1"] = title
    ws["A1"].font = TITLE_FONT
    for i, line in enumerate(lines, start=2):
        ws.cell(row=i, column=1, value=line)
    return len(lines) + 2


def text(ws, row, value, bold=False, col=1):
    cell = ws.cell(row=row, column=col, value=value)
    if bold:
        cell.font = HEAD_FONT
    return row + 1


def params(ws, row, items, col=1, title="Исходные данные:", fmt=NUM_FMT):
    """
    items: [("a =", 1), ("h =", "=({b}-{a})/{n}"), ...]. Labels go in `col`,
    values right of them. Returns {key: "$B$5", ..., "_next": next_free_row};
    a key is the label up to " =" (spaces removed).
    """
    refs = {}
    if title:
        text(ws, row, title, bold=True, col=col)
        row += 1
    vcol = get_column_letter(col + 1)
    for label, value in items:
        key = re.split(r"\s*=", label)[0].replace(" ", "")
        ws.cell(row=row, column=col, value=label).alignment = Alignment(horizontal="right")
        refs[key] = f"${vcol}${row}"
        c = _put(ws, f"{vcol}{row}", _fill(value, refs), fmt)
        if not (isinstance(value, str) and value.startswith("=")):
            c.number_format = "General"
        c.border = BORDER
        row += 1
    refs["_next"] = row
    return refs


def table(ws, top, headers, rows, cols, params=None, col=1, fmts=None):
    """
    Header row at `top`, `rows` data rows below it. cols[j] is either a formula
    template (dragged down like a student would) or a list of constant values.
    fmts[j] is the number format per column ("General" for i, k, counters).
    Returns the first row after the table.
    """
    fmts = fmts or [NUM_FMT] * len(cols)
    ctx = dict(params or {})
    for j, h in enumerate(headers):
        c = ws.cell(row=top, column=col + j, value=h)
        c.font, c.alignment, c.border = HEAD_FONT, CENTER, BORDER
    for i in range(rows):
        r = top + 1 + i
        ctx.update(r=r, i0=i, i1=i + 1)
        for j, tpl in enumerate(cols):
            value = tpl[i] if isinstance(tpl, (list, tuple)) else _fill(tpl, ctx)
            c = _put(ws, f"{get_column_letter(col + j)}{r}", value, fmts[j])
            c.border = BORDER
            c.alignment = Alignment(horizontal="center")
    return top + rows + 1


def matrix(ws, top, left, values, label=None, fmt="General"):
    """Plain bordered block of constants (or formulas). Returns its range."""
    if label:
        ws.cell(row=top, column=left - 1 if left > 1 else left, value=label).alignment = Alignment(horizontal="right")
    for i, row_vals in enumerate(values):
        for j, v in enumerate(row_vals):
            c = _put(ws, f"{get_column_letter(left + j)}{top + i}", v, fmt)
            c.border = BORDER
            c.alignment = Alignment(horizontal="center")
    return (f"{get_column_letter(left)}{top}:"
            f"{get_column_letter(left + len(values[0]) - 1)}{top + len(values) - 1}")


def array_formula(ws, ref, formula, fmt=NUM_FMT):
    """Classic Ctrl+Shift+Enter formula over range `ref`, e.g. MINVERSE/MMULT."""
    first = ref.split(":")[0]
    ws[first] = ArrayFormula(ref, formula)
    for row in ws[ref]:
        for c in row:
            c.number_format = fmt
            c.border = BORDER
            c.alignment = Alignment(horizontal="center")


def answer(ws, row, label, formula, col=1, fmt=NUM_FMT, bold_only=False):
    """'Ответ:' label with the value in the next cell, highlighted."""
    ws.cell(row=row, column=col, value=label).font = HEAD_FONT
    c = _put(ws, f"{get_column_letter(col + 1)}{row}", formula, fmt)
    c.border = BORDER
    if bold_only:
        c.font = HEAD_FONT
    else:
        c.fill = ANSWER_FILL
    return row + 1


def add_scatter_chart(ws, x, y, anchor, title=None, x_title="x", y_title="y",
                      series=None, markers=False, width=14, height=8):
    """
    Scatter chart with straight lines. `series` = [(y_range, name), ...] adds
    more lines on the same x (e.g. data points + fitted line).
    """
    ch = ScatterChart()
    ch.title = title
    ch.style = 13
    ch.x_axis.title = x_title
    ch.y_axis.title = y_title
    ch.x_axis.delete = False
    ch.y_axis.delete = False
    ch.width, ch.height = width, height
    xs = Reference(ws, range_string=f"'{ws.title}'!{x}")
    for i, (rng, name) in enumerate(series or [(y, y_title)]):
        s = Series(Reference(ws, range_string=f"'{ws.title}'!{rng}"), xs, title=name)
        if markers and i == 0:
            s.marker.symbol = "circle"
            s.graphicalProperties.line.noFill = True
        else:
            s.marker.symbol = "none"
        ch.series.append(s)
    if len(ch.series) == 1:
        ch.legend = None
    ws.add_chart(ch, anchor)
    return ch


def fit_columns(ws, min_width=6, max_width=18, formula_width=11):
    """Width by content, ignoring long one-line texts that just spill right."""
    widths = {}
    for row in ws.iter_rows():
        for c in row:
            if c.value is None:
                continue
            v = c.value
            if isinstance(v, ArrayFormula) or (isinstance(v, str) and v.startswith("=")):
                n = formula_width
            else:
                n = len(str(v)) + 2
                if n > max_width + 4:
                    continue
            widths[c.column_letter] = max(widths.get(c.column_letter, min_width), min(n, max_width))
    for letter, w in widths.items():
        ws.column_dimensions[letter].width = w


def save(wb, path):
    now = dt.datetime.now().replace(microsecond=0)
    wb.properties.created = wb.properties.created or now
    wb.properties.modified = now
    wb.calculation.fullCalcOnLoad = True
    wb.save(path)
    return path

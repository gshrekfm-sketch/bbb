"""
Small openpyxl helpers for laying out math assignments the way a student
types them in Excel by hand: plain ranges with "All borders" (never
Insert > Table), General number format, no fills, real sub/superscripts via
cell formatting, slightly uneven layout.

Placeholders in formulas (str.format style):
 - {a}, {h}, ... -> absolute ref of a parameter from params(), e.g. $B$5
 - {r}           -> current row inside table()
 - {i0}, {i1}    -> row index inside table(), counted from 0 / from 1

Markup in labels (not in formulas): x_1, x_i, x_{cp} -> subscript;
x^2, A^{-1} -> superscript. Combine: x_i^2.
"""
import datetime as dt
import random
import re

from openpyxl import Workbook
from openpyxl.cell.rich_text import CellRichText, TextBlock
from openpyxl.cell.text import InlineFont
from openpyxl.chart import Reference, ScatterChart, Series
from openpyxl.styles import Alignment, Border, Font, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.formula import ArrayFormula

THIN = Side(style="thin", color="000000")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
FONT = dict(name="Calibri", size=11)
BOLD = Font(bold=True, **FONT)
DEFAULT_WIDTH = 8.43

_MARK = re.compile(r"([_^])(\{[^}]*\}|-?[0-9A-Za-zА-Яа-я]+)")


def new_book(author, seed=None):
    """
    `seed` fixes the small per-work habits (bold headers or not, centred
    headers or not, widths), so one work stays self-consistent but two works
    don't look stamped from the same template.
    """
    wb = Workbook()
    wb._xlmath_fresh = True
    rng = random.Random(seed)
    wb._xlmath = {
        "rng": rng,
        "head_bold": rng.random() < 0.6,
        "head_center": rng.random() < 0.5,
        "label_bold": rng.random() < 0.4,
    }
    p = wb.properties
    p.creator = author
    p.lastModifiedBy = author
    return wb


def sheet(wb, title):
    if getattr(wb, "_xlmath_fresh", False):
        wb._xlmath_fresh = False
        ws = wb.active
        ws.title = title
    else:
        ws = wb.create_sheet(title)
    ws._xlmath = wb._xlmath
    return ws


def _habits(ws):
    return getattr(ws, "_xlmath", None) or {"rng": random.Random(), "head_bold": True,
                                            "head_center": False, "label_bold": False}


def gap(ws):
    """Empty rows a person leaves between blocks: usually 1, sometimes 2."""
    return 1 + (_habits(ws)["rng"].random() < 0.3)


def rich(value, bold=False):
    """Plain string, or CellRichText if it has _sub / ^sup markup."""
    if not isinstance(value, str) or value.startswith("=") or not _MARK.search(value):
        return value
    parts, pos = [], 0
    base = InlineFont(rFont="Calibri", sz=11, b=bold or None)
    for m in _MARK.finditer(value):
        if m.start() > pos:
            parts.append(TextBlock(base, value[pos:m.start()]))
        txt = m.group(2).strip("{}")
        align = "subscript" if m.group(1) == "_" else "superscript"
        parts.append(TextBlock(InlineFont(rFont="Calibri", sz=11, b=bold or None, vertAlign=align), txt))
        pos = m.end()
    if pos < len(value):
        parts.append(TextBlock(base, value[pos:]))
    return CellRichText(parts)


def _fill(formula, ctx):
    return formula.format_map(ctx) if isinstance(formula, str) else formula


def put(ws, ref, value, bold=False, border=False):
    """Write a label (with markup) or a formula/number into one cell."""
    cell = ws[ref]
    cell.value = rich(value, bold)
    if bold and not isinstance(cell.value, CellRichText):
        cell.font = BOLD
    if border:
        cell.border = BORDER
    return cell


def header(ws, title, *lines):
    """Title in A1 plus a few plain lines under it. Returns next free row."""
    put(ws, "A1", title, bold=True)
    for i, line in enumerate(lines, start=2):
        put(ws, f"A{i}", line)
    return len(lines) + 2


def text(ws, row, value, bold=False, col=1):
    put(ws, f"{get_column_letter(col)}{row}", value, bold)
    return row + 1


def params(ws, row, items, col=1, title="Исходные данные:"):
    """
    items: [("a =", 1), ("h =", "=({b}-{a})/{n}"), ...]. Labels go in `col`,
    values right of them. Returns {key: "$B$5", ..., "_next": next_free_row};
    a key is the label up to "=" with markup and spaces removed (x_0 -> x0).
    """
    refs = {}
    if title:
        text(ws, row, title, bold=_habits(ws)["label_bold"], col=col)
        row += 1
    vcol = get_column_letter(col + 1)
    for label, value in items:
        key = re.sub(r"[\s_^{}]", "", label.split("=")[0])
        put(ws, f"{get_column_letter(col)}{row}", label)
        refs[key] = f"${vcol}${row}"
        put(ws, f"{vcol}{row}", _fill(value, refs))
        row += 1
    refs["_next"] = row
    return refs


def table(ws, top, headers, rows, cols, params=None, col=1):
    """
    Header row at `top`, `rows` data rows below it, "All borders" on the range.
    cols[j] is either a formula template (dragged down like a student would)
    or a list of constant values. Returns the first row after the table.
    """
    h = _habits(ws)
    ctx = dict(params or {})
    for j, title in enumerate(headers):
        c = put(ws, f"{get_column_letter(col + j)}{top}", title, bold=h["head_bold"], border=True)
        if h["head_center"]:
            c.alignment = Alignment(horizontal="center")
    for i in range(rows):
        r = top + 1 + i
        ctx.update(r=r, i0=i, i1=i + 1)
        for j, tpl in enumerate(cols):
            value = tpl[i] if isinstance(tpl, (list, tuple)) else _fill(tpl, ctx)
            put(ws, f"{get_column_letter(col + j)}{r}", value, border=True)
    return top + rows + 1


def matrix(ws, top, left, values):
    """Bordered block of constants (or formulas). Returns its range."""
    for i, row_vals in enumerate(values):
        for j, v in enumerate(row_vals):
            put(ws, f"{get_column_letter(left + j)}{top + i}", v, border=True)
    return (f"{get_column_letter(left)}{top}:"
            f"{get_column_letter(left + len(values[0]) - 1)}{top + len(values) - 1}")


def array_formula(ws, ref, formula):
    """Classic Ctrl+Shift+Enter formula over range `ref`, e.g. MINVERSE/MMULT."""
    first = ref.split(":")[0]
    ws[first] = ArrayFormula(ref, formula)
    for row in ws[ref]:
        for c in row:
            c.border = BORDER


def answer(ws, row, label, formula, col=1):
    """'Ответ:' label with the value in the next cell. No fill, no frame."""
    put(ws, f"{get_column_letter(col)}{row}", label, bold=_habits(ws)["label_bold"])
    put(ws, f"{get_column_letter(col + 1)}{row}", formula)
    return row + 1


def add_scatter_chart(ws, x, y, anchor, title=None, x_title=None, y_title=None,
                      series=None, markers=False):
    """
    Scatter chart with straight lines, default Excel look. `series` =
    [(y_range, name), ...] adds more lines on the same x.
    """
    ch = ScatterChart()
    ch.title = title
    ch.x_axis.title = x_title
    ch.y_axis.title = y_title
    ch.x_axis.delete = False
    ch.y_axis.delete = False
    xs = Reference(ws, range_string=f"'{ws.title}'!{x}")
    for i, (rng, name) in enumerate(series or [(y, y_title or "y")]):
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


def _shown_len(v):
    if isinstance(v, CellRichText):
        v = "".join(str(b) for b in v)
    return len(str(v))


def fit_columns(ws, max_width=16):
    """
    Like a person dragging column borders: columns where everything fits keep
    the default width, others get widened roughly (not to the exact text
    width). Texts with an empty cell to the right just spill over it.
    """
    rng = _habits(ws)["rng"]
    need = {}
    for row in ws.iter_rows():
        for c in row:
            if c.value is None or isinstance(c.value, ArrayFormula):
                continue
            if isinstance(c.value, str) and c.value.startswith("="):
                n = 10
            else:
                n = _shown_len(c.value) + 1
                if isinstance(c.value, (str, CellRichText)) and ws.cell(c.row, c.column + 1).value is None:
                    continue
            need[c.column_letter] = max(need.get(c.column_letter, 0), n)
    for letter, n in need.items():
        if n > DEFAULT_WIDTH:
            ws.column_dimensions[letter].width = round(min(n, max_width) + rng.uniform(0.5, 3), 2)


def save(wb, path):
    now = dt.datetime.now().replace(microsecond=0)
    wb.properties.created = wb.properties.created or now
    wb.properties.modified = now
    wb.calculation.fullCalcOnLoad = True
    wb.save(path)
    return path

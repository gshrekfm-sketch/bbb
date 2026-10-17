"""
Small openpyxl helpers for laying out math assignments the way a student
types them in Excel by hand: plain ranges with "All borders" (never
Insert > Table), no fills, real sub/superscripts via cell formatting,
slightly uneven layout. Numbers show at most 4 decimals with no padding
zeros (61,3; 0,1339; 1) through the cell format, never ROUND().

Placeholders in formulas (str.format style):
 - {a}, {h}, ... -> absolute ref of a parameter from params(), e.g. $B$5
 - {r}           -> current row inside table()
 - {i0}, {i1}    -> row index inside table(), counted from 0 / from 1
 - {c}, {j0}     -> current column letter / index from 0 inside htable()

Markup in labels (not in formulas): x_1, x_i, x_{cp} -> subscript;
x^2, A^{-1} -> superscript. Combine: x_i^2.
"""
import datetime as dt
import os
import random
import re
import subprocess
import tempfile

from openpyxl import Workbook, load_workbook
from openpyxl.cell.rich_text import CellRichText, TextBlock
from openpyxl.cell.text import InlineFont
from openpyxl.chart import BarChart, Reference, ScatterChart, Series
from openpyxl.chart.axis import ChartLines
from openpyxl.chart.legend import Legend
from openpyxl.chart.shapes import GraphicalProperties
from openpyxl.drawing.line import LineProperties
from openpyxl.chart.text import RichText, Text
from openpyxl.chart.title import Title
from openpyxl.drawing.text import (CharacterProperties, Font as DrawingFont, Paragraph,
                                   ParagraphProperties, RegularTextRun, RichTextProperties)
from openpyxl.styles import Alignment, Border, Font, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.formula import ArrayFormula

THIN = Side(style="thin", color="000000")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
FONT = dict(name="Calibri", size=11)
BOLD = Font(bold=True, **FONT)
DEFAULT_WIDTH = 8.43
CHART_FONT = None          # None = program default (Calibri / Liberation Sans); "Times New Roman" if required
Y_TITLE_HORIZONTAL = False # True if the guidelines ask for a 0 deg Y-axis title
GRID_COLOR = "B3B3B3"     # LibreOffice default grid / axis grey
SERIES_COLOR = "004586"   # first colour of the default LibreOffice Calc palette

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
    if isinstance(value, float) and value.is_integer():
        value = int(value)                     # 1.0 is typed as 1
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


def htable(ws, top, left, rows, n, params=None):
    """
    Horizontal table (data in rows, as charts want it): rows = [(label,
    template_or_list), ...], label in column `left`, n values to the right.
    Templates are dragged right: {c} is the current column letter, {j0}/{j1}
    the index. Returns {label: "B3:H3" value range, ..., "_next": next_row}.
    """
    ctx = dict(params or {})
    out = {}
    for k, (label, tpl) in enumerate(rows):
        r = top + k
        put(ws, f"{get_column_letter(left)}{r}", label, border=True)
        for j in range(n):
            letter = get_column_letter(left + 1 + j)
            ctx.update(c=letter, j0=j, j1=j + 1, r=r)
            value = tpl[j] if isinstance(tpl, (list, tuple)) else _fill(tpl, ctx)
            put(ws, f"{letter}{r}", value, border=True)
        out[label] = f"{get_column_letter(left + 1)}{r}:{get_column_letter(left + n)}{r}"
    out["_next"] = top + len(rows)
    return out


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


def _rich(text, size):
    cp = CharacterProperties(sz=size * 100, b=False, solidFill="000000")
    if CHART_FONT:
        cp.latin = DrawingFont(typeface=CHART_FONT)
    return cp, Paragraph(pPr=ParagraphProperties(defRPr=cp),
                         r=[RegularTextRun(rPr=cp, t=text)] if text is not None else [])


def _title(text, size, horizontal=False):
    text = re.sub(r"[_^{}]", "", text)   # chart titles are plain text: w_i -> wi
    _, para = _rich(text, size)
    body = RichTextProperties(rot=0, vert="horz") if horizontal else RichTextProperties()
    return Title(tx=Text(rich=RichText(bodyPr=body, p=[para])), overlay=False)


def _text_props(size):
    _, para = _rich(None, size)
    return RichText(bodyPr=RichTextProperties(), p=[para])


def _line(color, width=9360):
    return GraphicalProperties(ln=LineProperties(solidFill=color, w=width))


def _default_look(ws, ch, title, x_title, y_title, name):
    """
    A chart as LibreOffice Calc draws it straight from the wizard: square
    corners, white area without a frame, light-grey horizontal gridlines
    only, grey axis lines, default font, title 13 pt, axis titles 9 pt,
    Y-axis title turned 90 deg, legend with the series name on the right.
    Size is dragged by eye, not a round number.
    """
    ch.roundedCorners = False
    ch.graphical_properties = GraphicalProperties(solidFill="FFFFFF", ln=LineProperties(noFill=True))
    ch.plot_area.graphicalProperties = GraphicalProperties(noFill=True, ln=LineProperties(noFill=True))
    if title:
        ch.title = _title(title, 13)
    for axis, label in ((ch.x_axis, x_title), (ch.y_axis, y_title)):
        axis.delete = False
        axis.title = _title(label, 9, horizontal=Y_TITLE_HORIZONTAL and axis is ch.y_axis) if label else None
        axis.graphicalProperties = _line(GRID_COLOR)
        axis.txPr = _text_props(10)
        axis.majorTickMark = axis.minorTickMark = "none"
        axis.minorGridlines = None
    ch.x_axis.majorGridlines = None
    ch.y_axis.majorGridlines = ChartLines(spPr=_line(GRID_COLOR))
    if name:
        ch.legend = Legend(legendPos="r", overlay=False)
        ch.legend.txPr = _text_props(10)
    else:
        ch.legend = None
    rng = _habits(ws)["rng"]
    ch.width = round(rng.uniform(11, 15.5), 1)
    ch.height = round(rng.uniform(8.5, 12), 1)


def _ref(ws, rng):
    return Reference(ws, range_string=f"'{ws.title}'!{rng}")


def add_bar_chart(ws, cats, values, anchor, title=None, x_title=None, y_title=None, name=None):
    """Histogram the way the guidelines build it: Column -> Normal, one series."""
    ch = BarChart()
    ch.type, ch.grouping = "col", "clustered"
    ch.gapWidth, ch.overlap = 100, 0
    s = Series(_ref(ws, values), title=name)
    s.graphicalProperties = GraphicalProperties(solidFill=SERIES_COLOR, ln=LineProperties(noFill=True))
    ch.series.append(s)
    ch.set_categories(_ref(ws, cats))
    _default_look(ws, ch, title, x_title, y_title, name)
    ws.add_chart(ch, anchor)
    return ch


def add_scatter_chart(ws, x, y, anchor, title=None, x_title=None, y_title=None,
                      name=None, markers=True, x_from_zero=True):
    """
    XY (scatter) -> Lines and points, exactly one series with explicit X and Y
    ranges (polygon of frequencies, Gauss curve, graph of a function).
    x_from_zero: X axis starts at 0 like Excel's auto scale does for data such
    as 17..30; pass False when x can be negative (F(x), functions).
    """
    ch = ScatterChart()
    ch.scatterStyle = "lineMarker"
    s = Series(_ref(ws, y), _ref(ws, x), title=name)
    s.graphicalProperties = GraphicalProperties(ln=LineProperties(solidFill=SERIES_COLOR, w=28440))
    if markers:
        s.marker.symbol, s.marker.size = "square", 7
        s.marker.graphicalProperties = GraphicalProperties(solidFill=SERIES_COLOR,
                                                           ln=LineProperties(solidFill=SERIES_COLOR))
    else:
        s.marker.symbol = "none"
    s.smooth = False                                  # a polyline, never a smoothed curve
    ch.series.append(s)
    _default_look(ws, ch, title, x_title, y_title, name)
    if x_from_zero:
        ch.x_axis.scaling.min = 0
    ws.add_chart(ch, anchor)
    return ch


def _cell_style(c, italic=False, center=False, top=False, bottom=False):
    if italic:
        c.font = Font(italic=True, **FONT)
    if center:
        c.alignment = Alignment(horizontal="center")
    if top or bottom:
        c.border = Border(top=THIN if top else None, bottom=THIN if bottom else None)


def _excel_mode(data):
    """MODE(): first value (in input order) with the highest count, #Н/Д if none repeats."""
    counts = {}
    for v in data:
        counts[v] = counts.get(v, 0) + 1
    best = max(counts.values())
    return "#Н/Д" if best == 1 else next(v for v in data if counts[v] == best)


def descriptive_stats(ws, top, left, data, title="Столбец1"):
    """
    Output block of Данные -> Анализ данных -> Описательная статистика, as the
    add-in pastes it: plain values (no formulas), italic header between two
    lines, a line under the last row. Returns {label: value cell ref}.
    """
    n = len(data)
    m = sum(data) / n
    xs = sorted(data)
    med = xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2
    var = sum((x - m) ** 2 for x in data) / (n - 1)
    sd = var ** 0.5
    kurt = (n * (n + 1) / ((n - 1) * (n - 2) * (n - 3)) * sum(((x - m) / sd) ** 4 for x in data)
            - 3 * (n - 1) ** 2 / ((n - 2) * (n - 3))) if n > 3 else "#ДЕЛ/0!"
    skew = n / ((n - 1) * (n - 2)) * sum(((x - m) / sd) ** 3 for x in data) if n > 2 else "#ДЕЛ/0!"
    rows = [("Среднее", m), ("Стандартная ошибка", sd / n ** 0.5), ("Медиана", med),
            ("Мода", _excel_mode(data)), ("Стандартное отклонение", sd),
            ("Дисперсия выборки", var), ("Эксцесс", kurt), ("Асимметричность", skew),
            ("Интервал", xs[-1] - xs[0]), ("Минимум", xs[0]), ("Максимум", xs[-1]),
            ("Сумма", sum(data)), ("Счет", n)]
    lc, vc = get_column_letter(left), get_column_letter(left + 1)
    c = put(ws, f"{lc}{top}", title)
    _cell_style(c, italic=True, center=True, top=True, bottom=True)
    _cell_style(ws[f"{vc}{top}"], top=True, bottom=True)
    refs = {}
    for i, (label, value) in enumerate(rows, start=1):
        put(ws, f"{lc}{top + i}", label)
        put(ws, f"{vc}{top + i}", value)
        refs[label] = f"{vc}{top + i}"
    _cell_style(ws[f"{lc}{top + len(rows)}"], bottom=True)
    _cell_style(ws[f"{vc}{top + len(rows)}"], bottom=True)
    return refs


def toolpak_histogram(ws, top, left, data, bins, cumulative=False):
    """
    Output of Анализ данных -> Гистограмма: "Карман | Частота" (+ "Интегральный %"),
    counts of values <= bin and > previous bin, last row "Еще". Plain values.
    Returns the ranges of bins and frequencies (without "Еще") for a chart.
    """
    heads = ["Карман", "Частота"] + (["Интегральный %"] if cumulative else [])
    for j, h in enumerate(heads):
        c = put(ws, f"{get_column_letter(left + j)}{top}", h)
        _cell_style(c, italic=True, center=True, bottom=True)
    edges = list(bins) + ["Еще"]
    prev, acc = None, 0
    for i, b in enumerate(edges, start=1):
        if b == "Еще":
            cnt = sum(1 for x in data if x > bins[-1])
        else:
            cnt = sum(1 for x in data if x <= b and (prev is None or x > prev))
        acc += cnt
        prev = b
        put(ws, f"{get_column_letter(left)}{top + i}", b)
        put(ws, f"{get_column_letter(left + 1)}{top + i}", cnt)
        if cumulative:
            c = put(ws, f"{get_column_letter(left + 2)}{top + i}", acc / len(data))
            c.number_format = "0.00%"
    last = top + len(edges)
    for j in range(len(heads)):
        _cell_style(ws[f"{get_column_letter(left + j)}{last}"], bottom=True)
    lb, lf = get_column_letter(left), get_column_letter(left + 1)
    return {"bins": f"{lb}{top + 1}:{lb}{last - 1}", "freq": f"{lf}{top + 1}:{lf}{last - 1}",
            "_next": last + 1}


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


def _computed_values(wb):
    """Recalculate a copy in LibreOffice and read back the values."""
    with tempfile.TemporaryDirectory() as tmp:
        src = os.path.join(tmp, "calc.xlsx")
        wb.save(src)
        subprocess.run(["soffice", "--headless", "--calc", "--convert-to", "xlsx",
                        "--outdir", os.path.join(tmp, "out"), src],
                       check=True, capture_output=True, timeout=120)
        return load_workbook(os.path.join(tmp, "out", "calc.xlsx"), data_only=True)


def number_formats(wb, decimals=4):
    """
    What a student gets by trimming decimals by hand: non-integers show at
    most `decimals` places with no padding zeros ("0.####": 61,3 / 0,1339),
    integers stay General (1, not "1,"). The stored value is not rounded.
    """
    values = _computed_values(wb)
    fmt = "0." + "#" * decimals
    for ws in wb.worksheets:
        wv = values[ws.title]
        for row in ws.iter_rows():
            for c in row:
                v = wv[c.coordinate].value
                if isinstance(v, bool) or not isinstance(v, (int, float)) or "%" in c.number_format:
                    continue
                if abs(v - round(v)) < 1e-9 or abs(v) < 10 ** -decimals:
                    c.number_format = "General"       # 1 (also 0.9999999999), tiny values
                elif float(round(v, decimals)).is_integer():
                    c.number_format = "0.0" + "#" * (decimals - 1)   # 3,00004 -> "3,0", not "3,"
                else:
                    c.number_format = fmt


def save(wb, path, decimals=4):
    number_formats(wb, decimals)
    now = dt.datetime.now().replace(microsecond=0)
    wb.properties.created = wb.properties.created or now
    wb.properties.modified = now
    wb.calculation.fullCalcOnLoad = True
    wb.save(path)
    return path

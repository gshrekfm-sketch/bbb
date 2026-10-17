"""
Recalculate a workbook in LibreOffice (headless) and report what a teacher
would see on opening it: formula errors, final values, how much of the
sheet is formulas vs typed-in numbers, and things that give away a
generated file (special symbols, rounding, fills, Insert > Table objects).

usage: python3 check.py work.xlsx
"""
import csv
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

from openpyxl import load_workbook
from openpyxl.cell.rich_text import CellRichText
from openpyxl.worksheet.formula import ArrayFormula

ERRORS = ("#DIV/0!", "#NAME?", "#VALUE!", "#REF!", "#N/A", "#NUM!", "#NULL!", "Err:")
# Characters a student doesn't type from the keyboard into Excel cells
# (Σ and σ are allowed: statistics tables insert them via Insert > Symbol)
SYMBOLS = set("≈≤≥≠∫∑Δδ√·×÷→←⇒∞±πλμ—–…⁰¹²³⁴⁵⁶⁷⁸⁹⁻₀₁₂₃₄₅₆₇₈₉ᵢₙ«»∈∀∃−")
ROUNDING = re.compile(r"\b(ROUND|ROUNDUP|ROUNDDOWN|MROUND|TRUNC|FIXED|TEXT|INT)\s*\(", re.I)
# A shown number ending in a padding zero or a bare separator: 1,0000 / 0,1000 / 1,
TRAILING_ZERO = re.compile(r"^-?\d+[.,](\d*0)?$")
TOO_LONG = re.compile(r"^-?\d+[.,]\d{5,}$")
ALLOWED_FORMATS = {"General", "0.####", "0.0###", "0.00%"}   # 0.00%: Пакет анализа
DOT_NUMBER = re.compile(r"\d\.\d")
# Conclusions are never written (the user's rule)
CONCLUSION = re.compile(r"^\s*(вывод|так как|поскольку|таким образом|следовательно|итак|можно сделать|можно заключить)", re.I)
UTF8 = dict(os.environ, LANG="C.UTF-8", LC_ALL="C.UTF-8")


def recalc(path, outdir):
    src = os.path.join(outdir, "in_" + os.path.basename(path))
    shutil.copy(path, src)
    subprocess.run(["soffice", "--headless", "--calc", "--convert-to", "xlsx",
                    "--outdir", os.path.join(outdir, "out"), src],
                   check=True, capture_output=True, timeout=120)
    return os.path.join(outdir, "out", os.path.basename(src))


def shown_text(src, outdir):
    """Cell text as displayed (number formats applied), per sheet, via CSV export."""
    subprocess.run(["soffice", "--headless", "--convert-to",
                    "csv:Text - txt - csv (StarCalc):59,34,76,1,,0,false,true,true,false,false,-1",
                    "--outdir", os.path.join(outdir, "csv"), src],
                   check=True, capture_output=True, timeout=120, env=UTF8)
    stem = os.path.splitext(os.path.basename(src))[0]
    sheets = {}
    for name in os.listdir(os.path.join(outdir, "csv")):
        with open(os.path.join(outdir, "csv", name), encoding="utf-8") as fh:
            sheets[name[len(stem) + 1:-4]] = list(csv.reader(fh, delimiter=";"))
    return sheets


def chart_issues(path):
    """Things that make a chart look machine-made (see charts.md, «Вид графика»)."""
    issues = []
    with zipfile.ZipFile(path) as z:
        for name in sorted(n for n in z.namelist() if re.match(r"xl/charts/chart\d+\.xml$", n)):
            xml = z.read(name).decode("utf-8")
            short = name.rsplit("/", 1)[1]
            if len(re.findall(r"<(?:c:)?ser>", xml)) > 1:
                issues.append(f"{short}: больше одного ряда")
            if re.search(r'<(?:c:)?smooth val="(1|true)"', xml):
                issues.append(f"{short}: сглаженная линия")
            if not re.search(r'<(?:c:)?roundedCorners val="(0|false)"', xml):
                issues.append(f"{short}: скруглённые углы (нужно roundedCorners=0)")
            if len(re.findall(r"<(?:c:)?majorGridlines", xml)) > 1 or re.search(r"<(?:c:)?minorGridlines", xml):
                issues.append(f"{short}: сетка в клеточку (нужны только горизонтальные линии)")
    return issues


def main(path):
    formulas = load_workbook(path, rich_text=True)
    with tempfile.TemporaryDirectory() as tmp:
        out = recalc(path, tmp)
        values = load_workbook(out, data_only=True)
        shown = shown_text(out, tmp)
    bad = warn = 0
    for ws in formulas.worksheets:
        wv = values[ws.title]
        sv = shown.get(ws.title, [])
        n_formula = n_number = n_abs = n_rel = 0
        finals, last_label = [], ""
        print(f"== {ws.title}")
        if ws.tables:
            bad += 1
            print(f"  ОШИБКА: умные таблицы (Вставка > Таблица): {list(ws.tables)}")
        for row in ws.iter_rows():
            for c in row:
                v = c.value
                ftext = v.text if isinstance(v, ArrayFormula) else v if isinstance(v, str) and v.startswith("=") else None
                plain = "".join(str(b) for b in v) if isinstance(v, CellRichText) else v
                n_number += isinstance(v, (int, float)) and not isinstance(v, bool)
                txt = sv[c.row - 1][c.column - 1] if c.row <= len(sv) and c.column <= len(sv[c.row - 1]) else ""
                if (ftext or isinstance(v, (int, float))) and TRAILING_ZERO.match(txt):
                    warn += 1
                    print(f"  ЛИШНИЕ НУЛИ {c.coordinate}: {txt}")
                if (ftext or isinstance(v, (int, float))) and TOO_LONG.match(txt):
                    warn += 1
                    print(f"  ЛИШНИЕ ЗНАКИ {c.coordinate}: {txt} (максимум 4 после запятой)")
                if isinstance(plain, str) and not ftext and CONCLUSION.search(plain):
                    bad += 1
                    print(f"  ВЫВОД {c.coordinate}: {plain!r} (выводы не пишутся)")
                if isinstance(plain, str) and not ftext and DOT_NUMBER.search(plain):
                    warn += 1
                    print(f"  ТОЧКА В ЧИСЛЕ {c.coordinate}: {plain!r} (в тексте пиши запятую)")
                if c.fill is not None and c.fill.fill_type:
                    warn += 1
                    print(f"  ЗАЛИВКА {c.coordinate}")
                if c.number_format not in ALLOWED_FORMATS:
                    warn += 1
                    print(f"  ФОРМАТ {c.coordinate}: {c.number_format}")
                if isinstance(plain, str) and not ftext and SYMBOLS & set(plain):
                    warn += 1
                    print(f"  СИМВОЛЫ {c.coordinate}: {plain!r} -> {''.join(sorted(SYMBOLS & set(plain)))}")
                if ftext:
                    n_formula += 1
                    n_abs += "$" in ftext
                    n_rel += bool(re.search(r"(?<![$A-Z])[A-Z]{1,2}\d+", ftext))
                    if ROUNDING.search(ftext):
                        bad += 1
                        print(f"  ОКРУГЛЕНИЕ {c.coordinate}: {ftext}")
                    got = wv[c.coordinate].value
                    if got is None or any(str(got).startswith(e) for e in ERRORS):
                        bad += 1
                        print(f"  ОШИБКА {c.coordinate}: {ftext} -> {got}")
                if isinstance(plain, str) and not ftext:
                    last_label = plain
                if ftext:
                    finals.append((c.coordinate, last_label, wv[c.coordinate].value))
        for coord, label, val in finals[-3:]:
            print(f"  итог {coord} ({label}): {val}")
        total = n_formula + n_number
        share = 100 * n_formula // total if total else 0
        print(f"  формул: {n_formula} (с $: {n_abs}, с относительными: {n_rel}), "
              f"чисел-констант: {n_number} ({share}% формул)")
    for issue in chart_issues(path):
        warn += 1
        print(f"  ГРАФИК {issue}")
    props = formulas.properties
    print(f"автор: {props.creator}, изменён: {props.lastModifiedBy}")
    print(f"ошибок: {bad}, замечаний: {warn}")
    sys.exit(1 if bad or warn else 0)


if __name__ == "__main__":
    main(sys.argv[1])

"""
Recalculate a workbook in LibreOffice (headless) and report what a teacher
would see on opening it: formula errors, final values, how much of the
sheet is formulas vs typed-in numbers, and things that give away a
generated file (special symbols, rounding, fills, Insert > Table objects).

usage: python3 check.py work.xlsx
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

from openpyxl import load_workbook
from openpyxl.cell.rich_text import CellRichText
from openpyxl.worksheet.formula import ArrayFormula

ERRORS = ("#DIV/0!", "#NAME?", "#VALUE!", "#REF!", "#N/A", "#NUM!", "#NULL!", "Err:")
# Characters a student doesn't type from the keyboard into Excel cells
SYMBOLS = set("≈≤≥≠∫∑ΣΔδ√·×÷→←⇒∞±πλμσ—–…⁰¹²³⁴⁵⁶⁷⁸⁹⁻₀₁₂₃₄₅₆₇₈₉ᵢₙ«»∈∀∃")
ROUNDING = re.compile(r"\b(ROUND|ROUNDUP|ROUNDDOWN|MROUND|TRUNC|FIXED|TEXT|INT)\s*\(", re.I)


def recalc(path, outdir):
    src = os.path.join(outdir, "in_" + os.path.basename(path))
    shutil.copy(path, src)
    subprocess.run(["soffice", "--headless", "--calc", "--convert-to", "xlsx",
                    "--outdir", os.path.join(outdir, "out"), src],
                   check=True, capture_output=True, timeout=120)
    return os.path.join(outdir, "out", os.path.basename(src))


def main(path):
    formulas = load_workbook(path, rich_text=True)
    with tempfile.TemporaryDirectory() as tmp:
        values = load_workbook(recalc(path, tmp), data_only=True)
    bad = warn = 0
    for ws in formulas.worksheets:
        wv = values[ws.title]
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
                if c.fill is not None and c.fill.fill_type:
                    warn += 1
                    print(f"  ЗАЛИВКА {c.coordinate}")
                if c.number_format != "General":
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
    props = formulas.properties
    print(f"автор: {props.creator}, изменён: {props.lastModifiedBy}")
    print(f"ошибок: {bad}, замечаний: {warn}")
    sys.exit(1 if bad or warn else 0)


if __name__ == "__main__":
    main(sys.argv[1])

"""
Recalculate a workbook in LibreOffice (headless) and report what a teacher
would see on opening it: formula errors, answer values, and how much of the
sheet is formulas vs typed-in numbers.

usage: python3 check.py work.xlsx
"""
import os
import shutil
import subprocess
import sys
import tempfile

from openpyxl import load_workbook
from openpyxl.worksheet.formula import ArrayFormula

ERRORS = ("#DIV/0!", "#NAME?", "#VALUE!", "#REF!", "#N/A", "#NUM!", "#NULL!", "Err:")


def recalc(path, outdir):
    src = os.path.join(outdir, "in_" + os.path.basename(path))
    shutil.copy(path, src)
    subprocess.run(["soffice", "--headless", "--calc", "--convert-to", "xlsx",
                    "--outdir", os.path.join(outdir, "out"), src],
                   check=True, capture_output=True, timeout=120)
    return os.path.join(outdir, "out", os.path.basename(src))


def main(path):
    formulas = load_workbook(path)
    with tempfile.TemporaryDirectory() as tmp:
        values = load_workbook(recalc(path, tmp), data_only=True)
    bad = 0
    for ws in formulas.worksheets:
        wv = values[ws.title]
        n_formula = n_number = 0
        print(f"== {ws.title}")
        for row in ws.iter_rows():
            for c in row:
                v = c.value
                is_formula = isinstance(v, ArrayFormula) or (isinstance(v, str) and v.startswith("="))
                n_formula += is_formula
                n_number += isinstance(v, (int, float)) and not isinstance(v, bool)
                got = wv[c.coordinate].value
                if is_formula and (got is None or any(str(got).startswith(e) for e in ERRORS)):
                    bad += 1
                    print(f"  ОШИБКА {c.coordinate}: {v if not isinstance(v, ArrayFormula) else v.text} -> {got}")
                if isinstance(v, str) and v.strip().lower().startswith(("ответ", "проверка")):
                    vals = [wv.cell(row=c.row, column=k).value for k in range(c.column + 1, c.column + 5)]
                    vals = [x for x in vals if x is not None]
                    print(f"  {c.coordinate} {v} {vals}")
        total = n_formula + n_number
        share = 100 * n_formula // total if total else 0
        print(f"  формул: {n_formula}, чисел-констант: {n_number} ({share}% формул)")
    props = formulas.properties
    print(f"автор: {props.creator}, изменён: {props.lastModifiedBy}")
    if bad:
        print(f"Найдено ошибок: {bad}")
        sys.exit(1)
    print("OK")


if __name__ == "__main__":
    main(sys.argv[1])

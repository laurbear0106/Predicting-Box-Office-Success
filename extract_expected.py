"""Extract cached values + formula/constant kind for every non-empty cell.

Usage: python3 verify/extract_expected.py [workbook] [out.json]
"""
import os as _os
_HERE = _os.path.dirname(_os.path.abspath(__file__))
_ROOT = _os.path.dirname(_HERE)

import datetime
import json
import math
import sys

import openpyxl
from openpyxl.utils import range_boundaries, get_column_letter
from openpyxl.worksheet.formula import ArrayFormula

WB = _ROOT + "/ECMT_463_project_FINAL_DATA.xlsx"
OUT = _HERE + "/expected.json"


def json_safe(v):
    if isinstance(v, bool):
        return v
    if isinstance(v, int):
        return v
    if isinstance(v, float):
        if math.isnan(v) or math.isinf(v):
            return repr(v)
        return v
    if isinstance(v, (datetime.datetime, datetime.date, datetime.time)):
        return v.isoformat()
    if isinstance(v, datetime.timedelta):
        return v.total_seconds()
    if isinstance(v, str):
        return v
    return str(v)


def array_ranges(ws_f):
    """Return set of (row, col) covered by array formulas in sheet."""
    covered = set()
    for row in ws_f.iter_rows():
        for c in row:
            if isinstance(c.value, ArrayFormula):
                ref = c.value.ref or c.coordinate
                min_col, min_row, max_col, max_row = range_boundaries(ref)
                for r in range(min_row, max_row + 1):
                    for cc in range(min_col, max_col + 1):
                        covered.add((r, cc))
    return covered


def extract(path=WB):
    wb_v = openpyxl.load_workbook(path, data_only=True)
    wb_f = openpyxl.load_workbook(path, data_only=False)
    out = {}
    for name in wb_v.sheetnames:
        ws_v = wb_v[name]
        ws_f = wb_f[name]
        arr = array_ranges(ws_f)
        for row in ws_v.iter_rows():
            for c in row:
                v = c.value
                if v is None or (isinstance(v, str) and v == ""):
                    continue
                fv = ws_f.cell(row=c.row, column=c.column).value
                is_formula = (
                    isinstance(fv, ArrayFormula)
                    or (isinstance(fv, str) and fv.startswith("="))
                    or (c.row, c.column) in arr
                )
                key = f"{name}!{get_column_letter(c.column)}{c.row}"
                out[key] = {"value": json_safe(v),
                            "kind": "formula" if is_formula else "constant"}
    return out


if __name__ == "__main__":
    src = sys.argv[1] if len(sys.argv) > 1 else WB
    dst = sys.argv[2] if len(sys.argv) > 2 else OUT
    data = extract(src)
    with open(dst, "w") as f:
        json.dump(data, f, indent=0)
    print(f"wrote {len(data)} cells to {dst}")

"""The three Analysis ToolPak output sheets: 'Simple Regression', 'Evil Regression'
(the multiple regression) and 'Descriptive Statistics'. In Excel these are frozen
pasted output; here they are recomputed from the inputs every run."""
from __future__ import annotations

from . import excel_funcs as xl
from .constants import DUMMY_GENRES


def simple_regression(dummy: dict) -> dict:
    return xl.toolpak_regression(dummy["y"], dummy["X"][:, [0]], ["Tomatometer"])


def multiple_regression(dummy: dict) -> dict:
    return xl.toolpak_regression(dummy["y"], dummy["X"], dummy["x_labels"])


def regression_cells(sheet: str, reg: dict, y_label: str = "Gross Revenue (Worldwide)") -> dict:
    S = f"{sheet}!"
    c = {f"{S}A1": "SUMMARY OUTPUT", f"{S}A3": "Regression Statistics"}
    for k, (name, key) in enumerate([("Multiple R", "multiple_r"), ("R Square", "r_square"),
                                     ("Adjusted R Square", "adj_r_square"),
                                     ("Standard Error", "standard_error"),
                                     ("Observations", "observations")]):
        c[f"{S}A{4 + k}"], c[f"{S}B{4 + k}"] = name, reg[key]
    c[f"{S}A10"] = "ANOVA"
    for col, h in zip("BCDEF", ["df", "SS", "MS", "F", "Significance F"]):
        c[f"{S}{col}11"] = h
    for k, name in enumerate(["Regression", "Residual", "Total"]):
        c[f"{S}A{12 + k}"] = name
        for col, v in zip("BCDEF", reg["anova"][name]):
            c[f"{S}{col}{12 + k}"] = v
    pct = f"{reg['confidence'] * 100:.0f}%"
    pct1 = f"{reg['confidence'] * 100:.1f}%"
    for col, h in zip("BCDEFGHI", ["Coefficients", "Standard Error", "t Stat", "P-value",
                                   f"Lower {pct}", f"Upper {pct}", f"Lower {pct1}", f"Upper {pct1}"]):
        c[f"{S}{col}16"] = h
    nco = len(reg["coef_labels"])
    for k in range(nco):
        row = 17 + k
        c[f"{S}A{row}"] = reg["coef_labels"][k]
        vals = [reg["coefficients"][k], reg["std_errors"][k], reg["t_stats"][k], reg["p_values"][k],
                reg["lower"][k], reg["upper"][k], reg["lower"][k], reg["upper"][k]]
        for col, v in zip("BCDEFGHI", vals):
            c[f"{S}{col}{row}"] = float(v)
    top = 17 + nco + 3                       # ToolPak leaves 3 blank rows
    c[f"{S}A{top}"] = "RESIDUAL OUTPUT"
    c[f"{S}A{top + 2}"], c[f"{S}B{top + 2}"], c[f"{S}C{top + 2}"] = \
        "Observation", f"Predicted {y_label}", "Residuals"
    for i, (p, e) in enumerate(zip(reg["predicted"], reg["residuals"])):
        row = top + 3 + i
        c[f"{S}A{row}"], c[f"{S}B{row}"], c[f"{S}C{row}"] = i + 1, float(p), float(e)
    return c


# Descriptive Statistics: the workbook's ToolPak run covered these 14 columns of
# 'Dummy Data' (L:Y) only — Sci-Fi and Other were left out (QUIRKS.md Q5).
DESCRIPTIVE_VARS_EXCEL = ["Gross Revenue (Worldwide)", "Tomatometer", "Popcorn Meter",
                          "Movie Release Year", *DUMMY_GENRES[:-1]]
DESCRIPTIVE_VARS_ALL = [*DESCRIPTIVE_VARS_EXCEL, "Sci-Fi", "Other"]


def descriptive(dummy: dict, excel_compat: bool = True) -> dict:
    cols = {"Gross Revenue (Worldwide)": dummy["y"]}
    for j, lbl in enumerate(dummy["x_labels"]):
        cols[{"Tomatometer": "Tomatometer", "Popcorn Meter": "Popcorn Meter"}.get(lbl, lbl)] = dummy["X"][:, j]
    names = DESCRIPTIVE_VARS_EXCEL if excel_compat else DESCRIPTIVE_VARS_ALL
    return {n: xl.toolpak_descriptive(cols[n]) for n in names}


def _col(n: int) -> str:
    s = ""
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


def descriptive_cells(desc: dict) -> dict:
    S = "Descriptive Statistics!"
    c = {}
    for k, (name, rows) in enumerate(desc.items()):
        lc, vc = _col(2 * k + 1), _col(2 * k + 2)
        c[f"{S}{lc}1"] = name
        for i, (stat, v) in enumerate(rows):
            c[f"{S}{lc}{3 + i}"] = stat
            c[f"{S}{vc}{3 + i}"] = v
    return c

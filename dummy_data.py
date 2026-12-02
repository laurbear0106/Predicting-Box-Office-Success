"""The 'Dummy Data' sheet: regression design matrix (Comedy = omitted baseline)."""
from __future__ import annotations

import numpy as np

from . import excel_funcs as xl
from .constants import BASELINE_GENRE, DUMMY_GENRES, OTHER_GENRES
from .data_sheet import fresh_rotten
from .inputs import Films

X_LABELS = ["Tomatometer", "Popcorn Meter", "Movie Release Year", *DUMMY_GENRES, "Other"]


def other_dummy(genre: str, excel_compat: bool):
    """AA: the IFS formula. Excel returns #N/A for a genre on neither list
    (QUIRKS.md Q4), which would break the regression; corrected mode treats
    any genre that is not a named dummy or the baseline as Other."""
    if any(xl.text_eq(genre, g) for g in OTHER_GENRES):
        return 1
    if any(xl.text_eq(genre, g) for g in [*DUMMY_GENRES, BASELINE_GENRE]):
        return 0
    return xl.NA if excel_compat else 1


def compute(f: Films, excel_compat: bool = True) -> dict:
    dummies = {g: np.array([1 if xl.text_eq(x, g) else 0 for x in f.genre]) for g in DUMMY_GENRES}
    other = [other_dummy(g, excel_compat) for g in f.genre]
    if xl.NA in other:
        bad = sorted({g for g, o in zip(f.genre, other) if o == xl.NA})
        raise ValueError(f"Unmapped genre(s) {bad}: Excel's IFS would return #N/A here. "
                         "Add them to OTHER_GENRES or run with excel_compat=False.")
    dummies["Other"] = np.array(other)
    X = np.column_stack([f.tomatometer, f.popcorn_meter, f.release_year.astype(float),
                         *[dummies[g] for g in [*DUMMY_GENRES, "Other"]]])
    return {"y": f.gross_revenue_worldwide.astype(float), "X": X, "x_labels": X_LABELS,
            "dummies": dummies}


def cells(f: Films, r: dict) -> dict:
    S = "Dummy Data!"
    c = {}
    fr = fresh_rotten(f.tomatometer)
    dcols = "PQRSTUVWXYZ"
    for i in range(len(f)):
        row = i + 2
        c[f"{S}B{row}"] = int(f.release_year[i])
        c[f"{S}C{row}"] = float(f.tomatometer[i])
        c[f"{S}D{row}"] = fr[i]
        c[f"{S}E{row}"] = float(f.popcorn_meter[i])
        c[f"{S}F{row}"] = int(f.gross_revenue_worldwide[i])
        c[f"{S}G{row}"] = f.genre[i]
        c[f"{S}H{row}"] = 1                      # "Dummy Helper" (=1)
        c[f"{S}L{row}"] = int(f.gross_revenue_worldwide[i])
        c[f"{S}M{row}"] = float(f.tomatometer[i])
        c[f"{S}N{row}"] = float(f.popcorn_meter[i])
        c[f"{S}O{row}"] = int(f.release_year[i])
        for col, g in zip(dcols, DUMMY_GENRES):
            c[f"{S}{col}{row}"] = int(r["dummies"][g][i])
        c[f"{S}AA{row}"] = int(r["dummies"]["Other"][i])
    return c

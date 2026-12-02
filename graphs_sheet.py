"""The 'Graphs and Visual Data' sheet: correlation matrix, median splits and the
Welch t-tests (ToolPak output) with their summary table."""
from __future__ import annotations

import numpy as np

from . import excel_funcs as xl
from .constants import ALPHAS
from .inputs import Films
from .labels import excel_r111_label, excel_r112_label, significance_label

CORR_LABELS = ["Tomatometer Score", "Popcorn Meter Score", "Gross Worldwide Revenue", "Release Year"]


def correlation_matrix(f: Films) -> np.ndarray:
    """T41:W44. Lower triangle is CORREL; Excel's upper triangle just references it."""
    cols = [f.tomatometer, f.popcorn_meter, f.gross_revenue_worldwide, f.release_year]
    m = np.empty((4, 4))
    for i in range(4):
        for j in range(i + 1):
            m[i, j] = m[j, i] = xl.correl(cols[j], cols[i])
    return m


def median_split(score, revenue):
    """High = score >= median (ties count as High), then FILTER revenue by group,
    preserving workbook row order."""
    med = xl.median(score)
    flags = ["High" if s >= med else "Low" for s in score]
    hi = [int(v) for v, g in zip(revenue, flags) if g == "High"]
    lo = [int(v) for v, g in zip(revenue, flags) if g == "Low"]
    return med, flags, hi, lo


def compute(f: Films, excel_compat: bool = True) -> dict:
    rev = f.gross_revenue_worldwide
    tm = median_split(f.tomatometer, rev)
    pm = median_split(f.popcorn_meter, rev)
    tt = {name: {a: xl.toolpak_welch_ttest(split[2], split[3], a) for a in ALPHAS}
          for name, split in (("tomatometer", tm), ("popcorn", pm))}
    label_fns = ((excel_r111_label, excel_r112_label) if excel_compat
                 else (significance_label, significance_label))
    summary = []
    for (name, lbl), fn in zip((("tomatometer", "Tomatometer & Revenue"),
                                ("popcorn", "Popcornmeter & Revenue")), label_fns):
        t10 = tt[name][0.10]
        summary.append({
            "label": lbl, "t_stat": t10["t_stat"], "p_value": t10["p_two_tail"],
            "t_crit": {a: tt[name][a]["t_crit_two_tail"] for a in ALPHAS},
            "significant": fn(t10["p_two_tail"]),
        })
    return {"correlation": correlation_matrix(f), "tomatometer_split": tm,
            "popcorn_split": pm, "ttests": tt, "summary": summary}


def _ttest_block(c, S, title_col, top, title, res):
    """Write one ToolPak t-test block. title_col is 'L' or 'Q'; values go in the next two."""
    L = title_col
    V1 = chr(ord(L) + 1)
    V2 = chr(ord(L) + 2)
    c[f"{S}{L}{top}"] = title
    c[f"{S}{V1}{top + 2}"], c[f"{S}{V2}{top + 2}"] = "Variable 1", "Variable 2"
    pairs = [("Mean", res["mean"]), ("Variance", res["variance"]), ("Observations", res["observations"])]
    for k, (name, (a, b)) in enumerate(pairs):
        c[f"{S}{L}{top + 3 + k}"], c[f"{S}{V1}{top + 3 + k}"], c[f"{S}{V2}{top + 3 + k}"] = name, a, b
    singles = [("Hypothesized Mean Difference", res["hypothesized_mean_difference"]), ("df", res["df"]),
               ("t Stat", res["t_stat"]), ("P(T<=t) one-tail", res["p_one_tail"]),
               ("t Critical one-tail", res["t_crit_one_tail"]), ("P(T<=t) two-tail", res["p_two_tail"]),
               ("t Critical two-tail", res["t_crit_two_tail"])]
    for k, (name, v) in enumerate(singles):
        c[f"{S}{L}{top + 6 + k}"], c[f"{S}{V1}{top + 6 + k}"] = name, v


def cells(f: Films, r: dict) -> dict:
    S = "Graphs and Visual Data!"
    c = {}
    # correlation matrix
    for j, lbl in enumerate(CORR_LABELS):
        c[f"{S}{'TUVW'[j]}40"] = lbl
        c[f"{S}S{41 + j}"] = lbl
    for i in range(4):
        for j in range(4):
            c[f"{S}{'TUVW'[j]}{41 + i}"] = float(r["correlation"][i, j])
    # median splits
    for (mcol, fcol, hcol, lcol), split in ((("B", "C", "D", "E"), r["tomatometer_split"]),
                                            (("G", "H", "I", "J"), r["popcorn_split"])):
        med, flags, hi, lo = split
        c[f"{S}{mcol}60"] = med
        for i, g in enumerate(flags):
            c[f"{S}{fcol}{60 + i}"] = g
        for i, v in enumerate(hi):
            c[f"{S}{hcol}{60 + i}"] = v
        for i, v in enumerate(lo):
            c[f"{S}{lcol}{60 + i}"] = v
    # t-test blocks: 0.01 / 0.05 / 0.10, HT v LT in L:N, HP v LP in Q:S (one row lower)
    for k, a in enumerate(ALPHAS):
        tag = f"{a:.2f}"
        _ttest_block(c, S, "L", 66 + 14 * k,
                     f"t-Test: Two-Sample Assuming Unequal Variances HT v LT @ {tag} alpha",
                     r["ttests"]["tomatometer"][a])
        _ttest_block(c, S, "Q", 67 + 14 * k,
                     f"t-Test: Two-Sample Assuming Unequal Variances HP v LP @ {tag} alpha",
                     r["ttests"]["popcorn"][a])
    # summary table
    for col, h in zip("MNOPQR", ["t-Statistic", "p-Value", "t-Crit (a=0.01)", "t-Crit (a=0.05)",
                                  "t-Crit (a=0.10)", "Significant?"]):
        c[f"{S}{col}110"] = h
    for i, s in enumerate(r["summary"]):
        row = 111 + i
        c[f"{S}L{row}"] = s["label"]
        c[f"{S}M{row}"], c[f"{S}N{row}"] = s["t_stat"], s["p_value"]
        for col, a in zip("OPQ", ALPHAS):
            c[f"{S}{col}{row}"] = s["t_crit"][a]
        c[f"{S}R{row}"] = s["significant"]
    return c

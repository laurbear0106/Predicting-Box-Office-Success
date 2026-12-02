"""Significance labels for the t-test summary table (Graphs sheet R111:R112).

Two versions live here:

* ``excel_r111_label`` / ``excel_r112_label`` reproduce the workbook's IFS formulas
  exactly, including their inconsistency (see QUIRKS.md, Q3). These are used when
  ``excel_compat=True`` so the output matches the workbook cell for cell.
* ``significance_label`` is the corrected rule used when ``excel_compat=False``.
"""
from __future__ import annotations

from .excel_funcs import NA


def excel_r111_label(p: float) -> str:
    # =IFS(N111<0.01,"Significant",N111<0.05,"Significant",N111<0.1,"Significant",N111>0.1,"No")
    if p < 0.01 or p < 0.05 or p < 0.1:
        return "Significant"
    if p > 0.1:
        return "No"
    return NA  # p == 0.10 exactly matches no branch


def excel_r112_label(p: float) -> str:
    # =IFS(N112<0.01,"Significant",N112<0.05,"Significant at 5%",N112<0.1,"Significant at 10%",N112>0.1,"No")
    if p < 0.01:
        return "Significant"
    if p < 0.05:
        return "Significant at 5%"
    if p < 0.1:
        return "Significant at 10%"
    if p > 0.1:
        return "No"
    return NA


def significance_label(p: float, alphas: tuple[float, ...] = (0.01, 0.05, 0.10)) -> str:
    """Return the label for a two-tailed p-value, tested at every level in ``alphas``.

    Agreed convention: "Significant at all levels" means p < 0.01, i.e. the
    result rejects H0 at 1%, 5% AND 10%. Below that, the label should name
    the levels it does pass, so a reader never has to guess.

    Must also handle the boundary cases the Excel formula got wrong: p exactly
    equal to an alpha (Excel's IFS returned #N/A at p == 0.10).
    """
    levels = sorted(alphas)
    names = [f"{a:.0%}" for a in levels]                 # 0.01 -> '1%'
    passed = [n for a, n in zip(levels, names) if p < a]  # reject H0 only when p < alpha
    if len(passed) == len(levels):
        return f"Significant at all levels ({', '.join(names)})"
    if not passed:
        return f"Not significant at any level ({', '.join(names)})"
    if len(passed) == 1:
        return f"Significant at {passed[0]} only"
    return f"Significant at {', '.join(passed[:-1])} and {passed[-1]}"

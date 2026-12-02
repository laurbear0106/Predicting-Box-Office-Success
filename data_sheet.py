"""The 'Data' sheet: Fresh/Rotten flag, score counts, summary stats, genre counts,
revenue ranges, chart helper columns and the revenue-by-year pivot."""
from __future__ import annotations

from collections import OrderedDict

import numpy as np

from . import excel_funcs as xl
from .constants import FRESH_THRESHOLD, GENRE_TABLE, REVENUE_BIN_EDGES
from .inputs import Films


def fresh_rotten(tomatometer) -> list[str]:
    return ["Fresh" if c >= FRESH_THRESHOLD else "Rotten" for c in tomatometer]


def score_count_table(f: Films, excel_compat: bool) -> list[tuple[int, int]]:
    """J3:K103 — number of films at each Tomatometer score, 100 down to 0.

    Excel quirk (QUIRKS.md Q1): K19:K102 were filled by copy-paste, so their
    criteria cycle 100%,99%,…,85% instead of matching the score in column J."""
    rows = []
    for i, pct in enumerate(range(100, -1, -1)):          # J3..J103
        if excel_compat and pct != 0:
            criterion = 100 - (i % 16)                     # what the formula actually asks
        else:
            criterion = pct
        rows.append((pct, xl.countif_eq(f.tomatometer, criterion / 100)))
    return rows


def summary_stats(f: Films) -> "OrderedDict[str, tuple]":
    """N2:R5 — Mean, Min, Max, Std (STDEV) of the four numeric variables."""
    out = OrderedDict()
    for label, col in [("Critic Score", f.tomatometer), ("Revenue", f.gross_revenue_worldwide),
                       ("Pocorn Meter", f.popcorn_meter), ("Release Year", f.release_year)]:
        col = np.asarray(col)
        mn, mx = col.min(), col.max()
        out[label] = (xl.average(col), mn.item(), mx.item(), xl.stdev(col))
    return out


def genre_counts(f: Films) -> list[tuple[str, int, int, int]]:
    """U2:X38 — COUNTIF of each genre in Genre 1 and Genre 2, and their total."""
    rows = []
    for g in GENRE_TABLE:
        c1, c2 = xl.countif_text(f.genre, g), xl.countif_text(f.genre2, g)
        rows.append((g, c1, c2, c1 + c2))
    return rows


def avg_count_per_genre(genre_rows) -> float:
    """AC9 (typed in as 87.48): total genre tags / number of genres that occur."""
    present = [t for *_, t in genre_rows if t > 0]
    return round(sum(present) / len(present), 2)


def revenue_ranges(f: Films, excel_compat: bool) -> list[tuple[str, int]]:
    """O29:P33 — histogram of revenue into five equal-width ranges.

    Excel quirk (QUIRKS.md Q2): every range uses '< upper', including the last, so
    the single highest-grossing film is counted nowhere (total 1,009). The edges are
    also typed-in constants. The corrected version derives edges from min/max and
    closes the last range."""
    rev = f.gross_revenue_worldwide
    if excel_compat:
        edges = REVENUE_BIN_EDGES
    else:
        lo, hi = int(rev.min()), int(rev.max())
        edges = [round(lo + (hi - lo) * k / 5) for k in range(6)]
    out = []
    for k, (a, b) in enumerate(zip(edges, edges[1:])):
        last = k == len(edges) - 2
        mask = (rev >= a) & ((rev <= b) if (last and not excel_compat) else (rev < b))
        out.append((f"${a:,} - ${b:,}", int(mask.sum())))
    return out


def revenue_by_year_pivot(f: Films) -> list[tuple[int, float]]:
    """AH17:AI72 — PivotTable 'Average of Gross Revenue (Worldwide)' by year."""
    years = np.asarray(f.release_year)
    rev = np.asarray(f.gross_revenue_worldwide, dtype=float)
    return [(int(y), float(rev[years == y].mean())) for y in np.unique(years)]


def compute(f: Films, excel_compat: bool = True) -> dict:
    genre_rows = genre_counts(f)
    return {
        "fresh_rotten": fresh_rotten(f.tomatometer),
        "score_counts": score_count_table(f, excel_compat),
        "summary_stats": summary_stats(f),
        "genre_counts": genre_rows,
        "avg_count_per_genre": avg_count_per_genre(genre_rows),
        "revenue_ranges": revenue_ranges(f, excel_compat),
        "revenue_by_year": revenue_by_year_pivot(f),
        "grand_total_avg_revenue": xl.average(f.gross_revenue_worldwide),
    }


def cells(f: Films, r: dict) -> dict:
    S = "Data!"
    c = {}
    for i, v in enumerate(r["fresh_rotten"]):
        c[f"{S}D{i + 2}"] = v
    for i, (_, n) in enumerate(r["score_counts"]):
        c[f"{S}K{i + 3}"] = n
    c[f"{S}K{3 + len(r['score_counts'])}"] = sum(n for _, n in r["score_counts"])
    for i, (mean, mn, mx, sd) in enumerate(r["summary_stats"].values()):
        row = i + 2
        c[f"{S}O{row}"], c[f"{S}P{row}"], c[f"{S}Q{row}"], c[f"{S}R{row}"] = mean, mn, mx, sd
    for i, (_, c1, c2, tot) in enumerate(r["genre_counts"]):
        row = i + 2
        c[f"{S}V{row}"], c[f"{S}W{row}"], c[f"{S}X{row}"] = c1, c2, tot
    c[f"{S}AC9"] = r["avg_count_per_genre"]
    for i, (label, n) in enumerate(r["revenue_ranges"]):
        c[f"{S}O{29 + i}"], c[f"{S}P{29 + i}"] = label, n
    # chart helper columns (copies used by the box plot and the pivot source)
    for i in range(len(f)):
        row = i + 2
        c[f"{S}AA{row}"] = f.genre[i]
        c[f"{S}AB{row}"] = int(f.gross_revenue_worldwide[i])
        c[f"{S}AE{row}"] = int(f.release_year[i])
        c[f"{S}AF{row}"] = int(f.gross_revenue_worldwide[i])
    for i, (y, avg) in enumerate(r["revenue_by_year"]):
        c[f"{S}AH{17 + i}"], c[f"{S}AI{17 + i}"] = y, avg
    end = 17 + len(r["revenue_by_year"])
    c[f"{S}AH{end}"] = "(blank)"
    c[f"{S}AH{end + 1}"], c[f"{S}AI{end + 1}"] = "Grand Total", r["grand_total_avg_revenue"]
    return c

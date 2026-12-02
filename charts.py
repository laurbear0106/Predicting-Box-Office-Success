"""Matplotlib recreations of the workbook's charts.

The workbook has 7 charts plus one box-and-whisker chart, but two pairs are
duplicates (Tomatometer scatter on both sheets; revenue-over-time on both sheets),
so there are 6 distinct figures here. Settings copied from the chart XML:
- scatters: red linear trendline; the Tomatometer one displays its equation
- revenue over time: a LINE chart on a category axis, so Excel fits its trendline
  against x = 1..n (category position), not against the actual year
- correlation chart: horizontal STACKED bars, one series per variable
- box plot: quartileMethod="exclusive" (QUARTILE.EXC), mean markers, categories in
  order of first appearance in the data
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

from .graphs_sheet import CORR_LABELS  # noqa: E402

_money = FuncFormatter(lambda v, _: f"${v / 1e9:.1f}B" if abs(v) >= 1e9 else f"${v / 1e6:.0f}M")


def _excel_eq(slope, intercept) -> str:
    """Excel's default trendline label, e.g. 'y = 3E+08x + 6E+07'."""
    def g(v):
        return f"{v:.0E}"  # '3E+08' — same as Excel's default label format
    sign = "+" if intercept >= 0 else "-"
    return f"y = {g(slope)}x {sign} {g(abs(intercept))}"


def revenue_ranges(result, ax=None):
    ax = ax or plt.subplots(figsize=(9, 5))[1]
    labels, counts = zip(*result.data["revenue_ranges"])
    bars = ax.bar(range(len(counts)), counts)
    ax.bar_label(bars)
    safe = [lbl.replace("$", r"\$") for lbl in labels]   # '$…$' would trigger mathtext
    ax.set_xticks(range(len(counts)), safe, rotation=15, ha="right", fontsize=8)
    ax.set_title("Movie Count per Revenue Range")
    ax.set_ylabel("Movie Count")
    return ax


def _scatter(x, y, title, xlabel, show_eq, ax=None):
    ax = ax or plt.subplots(figsize=(8, 5))[1]
    ax.scatter(x, y, s=10, alpha=0.6)
    slope, intercept = np.polyfit(x, y, 1)
    xs = np.array([np.min(x), np.max(x)])
    ax.plot(xs, intercept + slope * xs, color="red", lw=2.5, label="Trendline")
    if show_eq:
        ax.text(0.03, 0.95, _excel_eq(slope, intercept), transform=ax.transAxes, va="top")
    ax.set_title(title)
    ax.set_xlabel(xlabel)
    ax.set_ylabel("Revenue")
    ax.yaxis.set_major_formatter(_money)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.0%}"))
    ax.legend(loc="upper right")
    return ax


def tomatometer_vs_revenue(result, ax=None):
    f = result.films
    return _scatter(f.tomatometer, f.gross_revenue_worldwide, "Tomatometer v. Revenue",
                    "Tomatometer Ranking", True, ax)


def popcorn_vs_revenue(result, ax=None):
    f = result.films
    return _scatter(f.popcorn_meter, f.gross_revenue_worldwide, "Popcornmeter v. Revenue",
                    "Popcornmeter Ranking", False, ax)


def revenue_over_time(result, ax=None):
    ax = ax or plt.subplots(figsize=(11, 5))[1]
    years, avg = zip(*result.data["revenue_by_year"])
    pos = np.arange(1, len(years) + 1)            # category axis: x = 1..n
    ax.plot(pos, avg, marker="o", ms=3, label="Average of Gross Revenue (Worldwide)")
    slope, intercept = np.polyfit(pos, avg, 1)
    ax.plot(pos, intercept + slope * pos, color="red", lw=2, label="Linear trendline")
    ax.set_xticks(pos, years, rotation=90, fontsize=7)
    ax.set_title("Avg. Worldwide Revenue Over Time")
    ax.set_xlabel("Year")
    ax.set_ylabel("Revenue")
    ax.yaxis.set_major_formatter(_money)
    ax.legend()
    return ax


def correlation_bars(result, ax=None):
    ax = ax or plt.subplots(figsize=(9, 5))[1]
    m = result.graphs["correlation"]
    ypos = np.arange(len(CORR_LABELS))
    left_pos, left_neg = np.zeros(4), np.zeros(4)
    for i, series in enumerate(CORR_LABELS):          # one series per matrix row
        vals = m[i]
        base = np.where(vals >= 0, left_pos, left_neg)
        ax.barh(ypos, vals, left=base, label=series)
        left_pos += np.clip(vals, 0, None)
        left_neg += np.clip(vals, None, 0)
    ax.set_yticks(ypos, CORR_LABELS)
    ax.axvline(0, color="black", lw=0.8)
    ax.set_title("Correlation Between Variables")
    ax.legend(fontsize=8)
    return ax


def _quartile_exc(x, q):
    """QUARTILE.EXC: rank = q*(n+1), linear interpolation."""
    x = np.sort(np.asarray(x, dtype=float))
    n = len(x)
    h = q * (n + 1)
    if h <= 1:
        return x[0]
    if h >= n:
        return x[-1]
    lo = int(np.floor(h))
    return x[lo - 1] + (h - lo) * (x[lo] - x[lo - 1])


def box_stats_exclusive(values, label):
    v = np.asarray(values, dtype=float)
    q1, med, q3 = (_quartile_exc(v, q) for q in (0.25, 0.5, 0.75))
    iqr = q3 - q1
    inside = v[(v >= q1 - 1.5 * iqr) & (v <= q3 + 1.5 * iqr)]
    return {"label": label, "q1": q1, "med": med, "q3": q3, "mean": v.mean(),
            "whislo": inside.min(), "whishi": inside.max(),
            "fliers": v[(v < q1 - 1.5 * iqr) | (v > q3 + 1.5 * iqr)]}


def revenue_by_genre_box(result, ax=None):
    ax = ax or plt.subplots(figsize=(13, 6))[1]
    f = result.films
    order = list(dict.fromkeys(f.genre))               # first-appearance order
    rev = f.gross_revenue_worldwide
    stats_ = [box_stats_exclusive([r for r, g in zip(rev, f.genre) if g == name], name)
              for name in order]
    ax.bxp(stats_, showmeans=True, meanprops={"marker": "x", "markeredgecolor": "black"},
           flierprops={"markersize": 3})
    ax.set_title("Worldwide Revenue by Genre")
    ax.set_ylabel("Gross Revenue (Worldwide)")
    ax.yaxis.set_major_formatter(_money)
    ax.tick_params(axis="x", rotation=60, labelsize=8)
    return ax


ALL_CHARTS = {
    "fig1_revenue_ranges": revenue_ranges,
    "fig2_tomatometer_vs_revenue": tomatometer_vs_revenue,
    "fig3_popcorn_vs_revenue": popcorn_vs_revenue,
    "fig4_revenue_by_genre_box": revenue_by_genre_box,
    "fig5_revenue_over_time": revenue_over_time,
    "fig6_correlation_bars": correlation_bars,
}


def save_all(result, outdir: str | Path = "charts", dpi: int = 150) -> list[Path]:
    """Render every chart to PNG. Figure numbers follow the paper."""
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    paths = []
    for name, fn in ALL_CHARTS.items():
        ax = fn(result)
        ax.figure.tight_layout()
        p = outdir / f"{name}.png"
        ax.figure.savefig(p, dpi=dpi)
        plt.close(ax.figure)
        paths.append(p)
    return paths

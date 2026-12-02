"""Excel worksheet functions and Analysis ToolPak routines, reproduced with Excel's
exact definitions (sample vs population, bias corrections, tie rules, rounding).
"""
from __future__ import annotations

from collections import Counter

import numpy as np
from scipy import stats
from scipy.linalg import solve_triangular

NA = "#N/A"  # what Excel shows when IFS/MODE find nothing


def average(x) -> float:
    return float(np.mean(np.asarray(x, dtype=float)))


def stdev(x) -> float:
    """STDEV / STDEV.S: sample standard deviation (n-1)."""
    return float(np.std(np.asarray(x, dtype=float), ddof=1))


def median(x) -> float:
    return float(np.median(np.asarray(x, dtype=float)))


def mode(x):
    """MODE / MODE.SNGL: the most frequent value; on ties, the one that appears
    FIRST in the data (not the smallest). #N/A when no value repeats."""
    x = list(x)
    counts = Counter(x)
    top = max(counts.values())
    if top < 2:
        return NA
    for v in x:
        if counts[v] == top:
            return v


def kurt(x) -> float:
    """KURT: sample excess kurtosis with Excel's small-sample correction."""
    x = np.asarray(x, dtype=float)
    n = len(x)
    z = (x - x.mean()) / x.std(ddof=1)
    return float(n * (n + 1) / ((n - 1) * (n - 2) * (n - 3)) * np.sum(z**4)
                 - 3 * (n - 1) ** 2 / ((n - 2) * (n - 3)))


def skew(x) -> float:
    """SKEW: sample skewness with Excel's n/((n-1)(n-2)) correction."""
    x = np.asarray(x, dtype=float)
    n = len(x)
    z = (x - x.mean()) / x.std(ddof=1)
    return float(n / ((n - 1) * (n - 2)) * np.sum(z**3))


def correl(x, y) -> float:
    return float(np.corrcoef(np.asarray(x, float), np.asarray(y, float))[0, 1])


def countif_eq(values, target) -> int:
    """COUNTIF(range, number): numeric equality."""
    return int(np.sum(np.asarray(values, dtype=float) == float(target)))


def countif_text(values, target: str) -> int:
    """COUNTIF(range, "text"): Excel text matching is case-insensitive."""
    t = target.casefold()
    return sum(1 for v in values if isinstance(v, str) and v.casefold() == t)


def text_eq(a: str, b: str) -> bool:
    """Excel's '=' on text is case-insensitive."""
    return a.casefold() == b.casefold()


# --------------------------------------------------------------------------- #
# Analysis ToolPak: "t-Test: Two-Sample Assuming Unequal Variances"
# --------------------------------------------------------------------------- #
def toolpak_welch_ttest(x1, x2, alpha: float, hypothesized_diff: float = 0.0) -> dict:
    """Replicates the ToolPak output block. Key quirk: the ToolPak ROUNDS the
    Welch–Satterthwaite degrees of freedom to the nearest integer and computes
    every p-value and critical value with that integer df."""
    x1 = np.asarray(x1, dtype=float)
    x2 = np.asarray(x2, dtype=float)
    n1, n2 = len(x1), len(x2)
    if min(n1, n2) < 2:
        raise ValueError(f"t-test needs at least 2 values per group (got {n1} and {n2}); "
                         "the Excel ToolPak refuses this too")
    m1, m2 = x1.mean(), x2.mean()
    v1, v2 = x1.var(ddof=1), x2.var(ddof=1)
    a, b = v1 / n1, v2 / n2
    df_raw = (a + b) ** 2 / (a**2 / (n1 - 1) + b**2 / (n2 - 1))
    df = int(np.floor(df_raw + 0.5))
    t = (m1 - m2 - hypothesized_diff) / np.sqrt(a + b)
    p_one = float(stats.t.sf(abs(t), df))
    return {
        "mean": (float(m1), float(m2)),
        "variance": (float(v1), float(v2)),
        "observations": (n1, n2),
        "hypothesized_mean_difference": hypothesized_diff,
        "df": df,
        "df_unrounded": float(df_raw),
        "t_stat": float(t),
        "p_one_tail": p_one,
        "t_crit_one_tail": float(stats.t.ppf(1 - alpha, df)),
        "p_two_tail": 2 * p_one,
        "t_crit_two_tail": float(stats.t.ppf(1 - alpha / 2, df)),
    }


# --------------------------------------------------------------------------- #
# Analysis ToolPak: "Regression"
# --------------------------------------------------------------------------- #
def toolpak_regression(y, X, x_labels: list[str], confidence: float = 0.95) -> dict:
    """OLS with intercept, laid out like the ToolPak SUMMARY OUTPUT."""
    y = np.asarray(y, dtype=float)
    X = np.asarray(X, dtype=float).reshape(len(y), -1)
    n, k = X.shape
    A = np.column_stack([np.ones(n), X])
    # Householder QR, like Excel's LINEST/ToolPak. An SVD solve (np.linalg.lstsq)
    # gives the same coefficients but ~100x more round-off in the residuals.
    Q, R = np.linalg.qr(A)
    beta = solve_triangular(R, Q.T @ y)
    fitted = A @ beta
    resid = y - fitted
    ss_res = float(resid @ resid)
    ss_tot = float(((y - y.mean()) ** 2).sum())
    ss_reg = ss_tot - ss_res
    df_reg, df_res = k, n - k - 1
    ms_reg, ms_res = ss_reg / df_reg, ss_res / df_res
    F = ms_reg / ms_res
    r2 = 1 - ss_res / ss_tot
    se = np.sqrt(np.diag(ms_res * np.linalg.inv(A.T @ A)))
    tstat = beta / se
    p = 2 * stats.t.sf(np.abs(tstat), df_res)
    tc = stats.t.ppf(1 - (1 - confidence) / 2, df_res)
    return {
        "multiple_r": float(np.sqrt(r2)),
        "r_square": float(r2),
        "adj_r_square": float(1 - (1 - r2) * (n - 1) / df_res),
        "standard_error": float(np.sqrt(ms_res)),
        "observations": n,
        "anova": {
            "Regression": (df_reg, ss_reg, ms_reg, float(F), float(stats.f.sf(F, df_reg, df_res))),
            "Residual": (df_res, ss_res, ms_res),
            "Total": (n - 1, ss_tot),
        },
        "coef_labels": ["Intercept", *x_labels],
        "coefficients": beta,
        "std_errors": se,
        "t_stats": tstat,
        "p_values": p,
        "lower": beta - tc * se,
        "upper": beta + tc * se,
        "predicted": fitted,
        "residuals": resid,
        "confidence": confidence,
    }


def toolpak_descriptive(x) -> list[tuple[str, object]]:
    """ToolPak 'Descriptive Statistics' (Summary statistics) block, in order."""
    x = np.asarray(x, dtype=float)
    n = len(x)
    sd = stdev(x)
    as_int = [int(v) if float(v).is_integer() else float(v) for v in x]
    return [
        ("Mean", average(x)),
        ("Standard Error", sd / np.sqrt(n)),
        ("Median", median(x)),
        ("Mode", mode(as_int)),
        ("Standard Deviation", sd),
        ("Sample Variance", float(np.var(x, ddof=1))),
        ("Kurtosis", kurt(x)),
        ("Skewness", skew(x)),
        ("Range", float(x.max() - x.min())),
        ("Minimum", float(x.min())),
        ("Maximum", float(x.max())),
        ("Sum", float(np.sum(x))),
        ("Count", n),
    ]

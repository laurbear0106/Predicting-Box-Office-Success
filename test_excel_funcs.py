"""Excel-exact helper functions, checked against the worked examples in Microsoft's
function documentation and against Excel behaviours the model depends on."""
import numpy as np
import pytest
from pytest import approx
from scipy import stats

from moviemodel import excel_funcs as xl

DOC_DATA = [3, 4, 5, 2, 3, 4, 5, 6, 4, 7]   # example used in Excel's SKEW and KURT help pages


def test_skew_matches_excel_doc():
    assert xl.skew(DOC_DATA) == approx(0.359543071, abs=1e-9)


def test_kurt_matches_excel_doc():
    assert xl.kurt(DOC_DATA) == approx(-0.151799637, abs=1e-9)


def test_stdev_matches_excel_doc():
    data = [1345, 1301, 1368, 1322, 1310, 1370, 1318, 1350, 1303, 1299]
    assert xl.stdev(data) == approx(27.46391572, abs=1e-8)


def test_correl_matches_excel_doc():
    assert xl.correl([3, 2, 4, 5, 6], [9, 7, 12, 15, 17]) == approx(0.997054486, abs=1e-9)


def test_median_even_count():
    assert xl.median([1, 2, 3, 4, 5, 6]) == 3.5


class TestMode:
    def test_doc_example(self):
        assert xl.mode([5.6, 4, 4, 3, 2, 4]) == 4

    def test_tie_returns_first_to_appear_not_smallest(self):
        assert xl.mode([9, 1, 1, 9]) == 9          # Excel scans in data order
        assert xl.mode([1, 9, 9, 1]) == 1

    def test_no_repeats_is_na(self):
        assert xl.mode([1, 2, 3]) == xl.NA


class TestCountif:
    def test_text_is_case_insensitive(self):
        assert xl.countif_text(["Comedy", "comedy", "COMEDY", "Drama"], "Comedy") == 3

    def test_text_ignores_non_strings(self):
        assert xl.countif_text([None, 1, "Drama"], "Drama") == 1

    def test_numeric_percent(self):
        assert xl.countif_eq([0.97, 0.97, 0.96, 1], 97 / 100) == 2


class TestWelch:
    a = np.array([10.0, 12, 9, 14, 11, 13, 15, 10])
    b = np.array([8.0, 7, 9, 6, 10, 7, 5, 8, 9, 6, 7, 8])

    def test_t_stat_matches_scipy(self):
        r = xl.toolpak_welch_ttest(self.a, self.b, 0.05)
        assert r["t_stat"] == approx(stats.ttest_ind(self.a, self.b, equal_var=False).statistic, rel=1e-12)

    def test_df_is_rounded_and_pvalue_uses_rounded_df(self):
        r = xl.toolpak_welch_ttest(self.a, self.b, 0.05)
        assert isinstance(r["df"], int) and r["df"] == round(r["df_unrounded"])
        assert r["df"] != r["df_unrounded"]
        assert r["p_two_tail"] == approx(2 * stats.t.sf(abs(r["t_stat"]), r["df"]), rel=1e-12)

    def test_critical_values(self):
        r = xl.toolpak_welch_ttest(self.a, self.b, 0.05)
        assert r["t_crit_two_tail"] == approx(stats.t.ppf(0.975, r["df"]), rel=1e-12)
        assert r["t_crit_one_tail"] == approx(stats.t.ppf(0.95, r["df"]), rel=1e-12)


class TestRegression:
    def test_simple_regression_closed_form(self):
        rng = np.random.default_rng(0)
        x = rng.uniform(0, 1, 50)
        y = 5 + 3 * x + rng.normal(0, 0.5, 50)
        r = xl.toolpak_regression(y, x, ["x"])
        slope = np.cov(x, y, ddof=1)[0, 1] / np.var(x, ddof=1)
        assert r["coefficients"][1] == approx(slope, rel=1e-12)
        assert r["coefficients"][0] == approx(y.mean() - slope * x.mean(), rel=1e-12)
        assert r["r_square"] == approx(np.corrcoef(x, y)[0, 1] ** 2, rel=1e-12)
        assert r["observations"] == 50
        assert r["anova"]["Residual"][0] == 48

    def test_residuals_sum_to_zero_and_add_up(self):
        rng = np.random.default_rng(1)
        X = rng.normal(size=(40, 3))
        y = X @ [1.0, -2.0, 0.5] + rng.normal(size=40)
        r = xl.toolpak_regression(y, X, ["a", "b", "c"])
        assert abs(r["residuals"].sum()) < 1e-9
        assert np.allclose(r["predicted"] + r["residuals"], y)
        assert r["anova"]["Total"][1] == approx(r["anova"]["Regression"][1] + r["anova"]["Residual"][1])

    def test_confidence_interval_symmetric(self):
        rng = np.random.default_rng(2)
        x = rng.normal(size=30)
        r = xl.toolpak_regression(2 * x + rng.normal(size=30), x, ["x"])
        assert np.allclose(r["coefficients"] - r["lower"], r["upper"] - r["coefficients"])


def test_descriptive_block_layout():
    rows = xl.toolpak_descriptive([1, 2, 2, 3, 10])
    assert [name for name, _ in rows] == [
        "Mean", "Standard Error", "Median", "Mode", "Standard Deviation", "Sample Variance",
        "Kurtosis", "Skewness", "Range", "Minimum", "Maximum", "Sum", "Count"]
    d = dict(rows)
    assert (d["Mean"], d["Median"], d["Mode"], d["Range"], d["Sum"], d["Count"]) == (3.6, 2, 2, 9, 18, 5)

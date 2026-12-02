"""Input scenarios beyond the shipped dataset: transformed data, subsets, edited rows,
edge cases, and the corrected mode. There is no Excel output for these, so they check
properties that must hold (invariances, totals, known answers) and each documented quirk."""
import numpy as np
import pytest
from pytest import approx

from conftest import REL, WORKBOOK, modify, subset
from moviemodel import export_inputs, load_inputs, run_all
from moviemodel.excel_funcs import NA


# ----------------------------------------------------------------- invariances
class TestInvariances:
    def test_scaling_revenue_scales_coefficients_only(self, films, model):
        big = run_all(modify(films, gross_revenue_worldwide=films.gross_revenue_worldwide * 10))
        a, b = model.multiple_regression, big.multiple_regression
        assert np.allclose(b["coefficients"], 10 * a["coefficients"], rtol=1e-9)
        assert np.allclose(b["t_stats"], a["t_stats"], rtol=1e-9)
        assert b["r_square"] == approx(a["r_square"], rel=REL)
        assert np.allclose(big.graphs["correlation"], model.graphs["correlation"], rtol=1e-9)
        assert big.graphs["ttests"]["tomatometer"][0.05]["t_stat"] == approx(
            model.graphs["ttests"]["tomatometer"][0.05]["t_stat"], rel=REL)

    def test_row_order_does_not_change_estimates(self, films, model):
        perm = np.random.default_rng(42).permutation(len(films))
        shuffled = run_all(subset(films, perm))
        assert np.allclose(shuffled.multiple_regression["coefficients"],
                           model.multiple_regression["coefficients"], rtol=1e-9)
        assert np.allclose(np.sort(shuffled.multiple_regression["residuals"]),
                           np.sort(model.multiple_regression["residuals"]), rtol=1e-6, atol=1e-3)
        assert shuffled.graphs["summary"][1]["p_value"] == approx(model.graphs["summary"][1]["p_value"], rel=1e-9)

    def test_multiple_r_is_sqrt_r_square(self, model):
        for reg in (model.simple_regression, model.multiple_regression):
            assert reg["multiple_r"] ** 2 == approx(reg["r_square"], rel=REL)

    def test_simple_regression_r_equals_correlation(self, model):
        assert model.simple_regression["multiple_r"] == approx(model.graphs["correlation"][2, 0], rel=REL)


# ----------------------------------------------------------------- subsets
@pytest.mark.parametrize("name,idx", [
    ("every other film", slice(0, None, 2)),
    ("post-2000 films", "post2000"),
    ("first 300 rows", slice(0, 300)),
])
def test_subsets_run_and_stay_consistent(films, name, idx):
    if idx == "post2000":
        idx = np.flatnonzero(films.release_year > 2000)
    else:
        idx = np.arange(len(films))[idx]
    f = subset(films, idx)
    r = run_all(f, excel_compat=False)
    n = len(f)
    assert sum(x for _, x in r.data["score_counts"]) == n
    assert sum(x for _, x in r.data["revenue_ranges"]) == n
    assert sum(1 for x in r.data["fresh_rotten"] if x == "Fresh") == int((f.tomatometer >= 0.6).sum())
    dummies = np.column_stack(list(r.dummy["dummies"].values()))
    assert dummies.sum(axis=1).max() <= 1                       # at most one genre dummy per film
    assert r.multiple_regression["observations"] == n
    assert 0 <= r.multiple_regression["r_square"] <= 1
    hi, lo = r.graphs["tomatometer_split"][2:]
    assert len(hi) + len(lo) == n


# ----------------------------------------------------------------- the documented quirks
class TestQuirks:
    def test_q1_score_counts_bug_shows_when_a_score_is_missing(self, films):
        f = subset(films, np.flatnonzero(np.round(films.tomatometer * 100) != 84))
        compat = dict(run_all(f).data["score_counts"])
        fixed = dict(run_all(f, excel_compat=False).data["score_counts"])
        assert fixed[84] == 0                     # nobody scored 84%
        assert compat[84] == 10                   # Excel's K19 actually counts 100%
        assert sum(fixed.values()) == len(f)

    def test_q2_top_film_excluded_in_compat_only(self, model, model_fixed, films):
        assert sum(n for _, n in model.data["revenue_ranges"]) == len(films) - 1
        assert [n for _, n in model_fixed.data["revenue_ranges"]] == [934, 66, 6, 2, 2]

    def test_q2_corrected_edges_follow_the_data(self, films):
        f = modify(films, gross_revenue_worldwide=films.gross_revenue_worldwide * 2)
        compat = [n for _, n in run_all(f).data["revenue_ranges"]]
        fixed = run_all(f, excel_compat=False).data["revenue_ranges"]
        assert sum(compat) < len(f)               # typed-in edges no longer cover the data
        assert sum(n for _, n in fixed) == len(f)
        assert fixed[-1][0].endswith(f"${int(f.gross_revenue_worldwide.max()):,}")

    def test_q3_labels_differ_by_mode(self, model, model_fixed):
        assert model.graphs["summary"][0]["significant"] == "Significant"
        assert model_fixed.graphs["summary"][0]["significant"] == "Significant at all levels (1%, 5%, 10%)"

    def test_q4_unknown_genre(self, films):
        g = list(films.genre)
        g[5] = "Animation"
        f = modify(films, genre=g)
        with pytest.raises(ValueError, match="Animation"):
            run_all(f)
        assert run_all(f, excel_compat=False).dummy["dummies"]["Other"][5] == 1

    def test_q5_descriptive_includes_all_regressors_when_fixed(self, model_fixed):
        names = list(model_fixed.descriptive)
        assert names[-2:] == ["Sci-Fi", "Other"] and len(names) == 16
        assert dict(model_fixed.descriptive["Sci-Fi"])["Sum"] == 56

    def test_corrected_mode_leaves_regressions_unchanged(self, model, model_fixed):
        assert np.array_equal(model.multiple_regression["coefficients"],
                              model_fixed.multiple_regression["coefficients"])


# ----------------------------------------------------------------- edge cases
class TestEdgeCases:
    def test_fresh_threshold_is_inclusive(self, films):
        tm = films.tomatometer.copy()
        tm[:2] = [0.60, 0.59]
        fr = run_all(modify(films, tomatometer=tm)).data["fresh_rotten"]
        assert fr[:2] == ["Fresh", "Rotten"]

    def test_genre_matching_ignores_case(self, films, model):
        g = ["comedy" if x == "Comedy" else x for x in films.genre]
        r = run_all(modify(films, genre=g))
        counts = {name: total for name, *_, total in r.data["genre_counts"]}
        assert counts["Comedy"] == 346
        assert np.allclose(r.multiple_regression["coefficients"],
                           model.multiple_regression["coefficients"], rtol=1e-12)

    def test_median_ties_go_to_high(self):
        from moviemodel.graphs_sheet import median_split
        med, flags, hi, lo = median_split([0.4, 0.5, 0.5, 0.5, 0.7], [1, 2, 3, 4, 5])
        assert med == 0.5 and flags == ["Low", "High", "High", "High", "High"]
        assert (hi, lo) == ([2, 3, 4, 5], [1])

    def test_one_film_below_median_gives_clear_error(self, films):
        tm = np.full(len(films), 0.5)
        tm[0] = 0.4
        with pytest.raises(ValueError, match="at least 2 values per group"):
            run_all(modify(films, tomatometer=tm))

    def test_genre2_does_not_affect_regression(self, films, model):
        r = run_all(modify(films, genre2=["N/A"] * len(films)))
        assert np.array_equal(r.multiple_regression["coefficients"], model.multiple_regression["coefficients"])
        assert {n: c2 for n, _, c2, _ in r.data["genre_counts"]}["Drama"] == 0

    def test_new_record_revenue_changes_only_what_it_should(self, films, model):
        rev = films.gross_revenue_worldwide.copy()
        rev[int(np.argmax(rev))] = 3_500_000_000
        r = run_all(modify(films, gross_revenue_worldwide=rev))
        assert r.data["summary_stats"]["Revenue"][2] == 3_500_000_000
        assert r.data["score_counts"] == model.data["score_counts"]
        assert r.multiple_regression["coefficients"][0] != model.multiple_regression["coefficients"][0]


# ----------------------------------------------------------------- inputs
class TestInputs:
    def test_shipped_csv_shape(self, films):
        assert len(films) == 1010 and films.title[0] == "#chadgetstheaxe"
        assert films.tomatometer.dtype == np.float64 and films.release_year.dtype == np.int64

    def test_duplicate_titles_kept(self, films):
        assert films.title.count("The Lion King") == 2

    @pytest.mark.skipif(not WORKBOOK.exists(), reason="workbook not present")
    def test_export_roundtrip_is_bit_exact(self, films, tmp_path):
        p = export_inputs(WORKBOOK, tmp_path / "films.csv")
        again = load_inputs(p)
        assert np.array_equal(again.tomatometer, films.tomatometer)
        assert np.array_equal(again.gross_revenue_worldwide, films.gross_revenue_worldwide)
        assert again.genre == films.genre and again.genre2 == films.genre2

    def test_missing_column_is_reported(self, tmp_path):
        p = tmp_path / "bad.csv"
        p.write_text("title,release_year\nX,2000\n")
        with pytest.raises(ValueError, match="missing columns"):
            load_inputs(p)


# ----------------------------------------------------------------- cell map
def test_to_cells_uses_workbook_addresses(model):
    c = model.to_cells()
    assert c["Evil Regression!A32"] == "Other"
    assert c["Data!K104"] == 1010
    assert c["Graphs and Visual Data!M73"] == 718
    assert NA not in c.values()

"""Golden values: hardcoded outputs of the Excel workbook, already validated cell-by-cell
against the Python port. The comment on each group gives the workbook location, so a
failure points straight at the Excel cell the model has drifted from.

These pin the DEFAULT mode (excel_compat=True) to the workbook exactly.
"""
import pytest
from pytest import approx

from conftest import REL

ALPHAS = (0.01, 0.05, 0.10)


# --------------------------------------------------------------------------- Data sheet
class TestDataSheet:
    # Data!O2:R5  (Mean, Min, Max, Std)
    SUMMARY = {
        "Critic Score": (0.5000000000000001, 0, 1, 0.29169203249932685),
        "Revenue": (182910941.0118812, 1126, 2923710709, 275596158.52596605),
        "Pocorn Meter": (0.6169405940594052, 0.11, 0.99, 0.2075728022204486),
        "Release Year": (2007.9841584158416, 1946, 2025, 11.150104175590217),
    }

    @pytest.mark.parametrize("name", SUMMARY)
    def test_summary_stats(self, model, name):
        assert model.data["summary_stats"][name] == approx(self.SUMMARY[name], rel=REL)

    def test_fresh_rotten(self, model):            # Data!D2, D1011, count of "Fresh"
        fr = model.data["fresh_rotten"]
        assert (fr[0], fr[-1], fr.count("Fresh")) == ("Fresh", "Rotten", 410)

    def test_score_counts(self, model):            # Data!K3:K104
        counts = [n for _, n in model.data["score_counts"]]
        assert counts == [10] * 101 and sum(counts) == 1010

    def test_genre_counts(self, model):            # Data!V:X
        g = {name: (c1, c2, t) for name, c1, c2, t in model.data["genre_counts"]}
        assert g["Action"] == (165, 87, 252)
        assert g["Comedy"][2] == 346
        assert g["LGBTQ+"][2] == 2
        assert g["Western"][2] == 4
        assert g["Animation"] == (0, 0, 0)
        assert model.data["avg_count_per_genre"] == 87.48   # Data!AC9

    def test_revenue_ranges(self, model):          # Data!P29:P33 (quirk Q2: sums to 1009)
        assert [n for _, n in model.data["revenue_ranges"]] == [934, 66, 6, 2, 1]

    def test_revenue_by_year_pivot(self, model):   # Data!AH17:AI74
        piv = dict(model.data["revenue_by_year"])
        assert len(piv) == 56
        assert piv[1946] == approx(23667133, rel=REL)
        assert piv[2025] == approx(202599955.3939394, rel=REL)
        assert model.data["grand_total_avg_revenue"] == approx(182910941.0118812, rel=REL)


# ---------------------------------------------------------- Graphs and Visual Data
class TestGraphsSheet:
    # Graphs!T41:W44, lower triangle
    CORR = {(1, 0): 0.7303544024806706, (2, 0): 0.26594309351009576,
            (3, 0): -0.038788200209002366, (2, 1): 0.31498267758214576,
            (3, 1): -0.006264301191066083, (3, 2): 0.10626673602276404}

    @pytest.mark.parametrize("ij", CORR)
    def test_correlations(self, model, ij):
        m = model.graphs["correlation"]
        assert m[ij] == approx(self.CORR[ij], rel=REL)
        assert m[ij] == m[ij[::-1]]                          # symmetric, like Excel's mirror cells

    def test_medians(self, model):                            # Graphs!B60, G60
        assert model.graphs["tomatometer_split"][0] == 0.5
        assert model.graphs["popcorn_split"][0] == 0.63

    # Graphs!L66:N106 (HT v LT) and Q67:S107 (HP v LP)
    TTEST = {
        "tomatometer": dict(mean=(245903042.0509804, 118658997.952),
                            variance=(1.1810525175269266e17, 2.4916653501841436e16),
                            observations=(510, 500), df=718, t_stat=7.585181516847714,
                            p_two_tail=1.0306487531014724e-13,
                            t_crit_two_tail={0.01: 2.582694033174182, 0.05: 1.963273465388162,
                                             0.10: 1.646978625634123}),
        "popcorn": dict(mean=(258746140.68836293, 106472678.11729622), observations=(507, 503),
                        df=667, t_stat=9.157144909800293, p_two_tail=6.4424945671093e-19,
                        t_crit_two_tail={0.01: 2.5832203387168087, 0.05: 1.9635269659683734,
                                         0.10: 1.6471413339955865}),
    }

    @pytest.mark.parametrize("name", TTEST)
    @pytest.mark.parametrize("alpha", ALPHAS)
    def test_welch_ttests(self, model, name, alpha):
        exp, got = self.TTEST[name], model.graphs["ttests"][name][alpha]
        assert got["observations"] == exp["observations"]
        assert got["df"] == exp["df"]                         # ToolPak's rounded df
        assert got["mean"] == approx(exp["mean"], rel=REL)
        if "variance" in exp:
            assert got["variance"] == approx(exp["variance"], rel=REL)
        assert got["t_stat"] == approx(exp["t_stat"], rel=REL)
        assert got["p_two_tail"] == approx(exp["p_two_tail"], rel=REL)
        assert got["p_one_tail"] == approx(exp["p_two_tail"] / 2, rel=REL)
        assert got["t_crit_two_tail"] == approx(exp["t_crit_two_tail"][alpha], rel=REL)

    def test_one_tail_crit_at_05_equals_two_tail_crit_at_10(self, model):   # M90 == M106
        tt = model.graphs["ttests"]["tomatometer"]
        assert tt[0.05]["t_crit_one_tail"] == approx(tt[0.10]["t_crit_two_tail"], rel=REL)

    def test_summary_labels_excel(self, model):               # Graphs!R111:R112
        assert [s["significant"] for s in model.graphs["summary"]] == ["Significant", "Significant"]


# ------------------------------------------------------------------ Regressions
class TestSimpleRegression:                                   # 'Simple Regression' sheet
    def test_statistics(self, model):
        r = model.simple_regression
        assert r["multiple_r"] == approx(0.26594309351009704, rel=REL)
        assert r["r_square"] == approx(0.07072572898572022, rel=REL)
        assert r["adj_r_square"] == approx(0.06980382990733304, rel=REL)
        assert r["standard_error"] == approx(265803339.64664313, rel=REL)
        assert r["observations"] == 1010

    def test_anova(self, model):
        df, ss, ms, F, sig = model.simple_regression["anova"]["Regression"]
        assert (df, ss, ms, F, sig) == approx((1, 5.420195087370748e18, 5.420195087370748e18,
                                               76.71743105487364, 8.210475236029988e-18), rel=REL)
        assert model.simple_regression["anova"]["Residual"][1] == approx(7.12166266902472e19, rel=REL)

    def test_coefficients(self, model):
        r = model.simple_regression
        assert r["coef_labels"] == ["Intercept", "Tomatometer"]
        assert list(r["coefficients"]) == approx([57276904.43931314, 251268073.14513606], rel=REL)
        assert list(r["std_errors"]) == approx([16603998.559913717, 28687340.188615654], rel=REL)
        assert list(r["t_stats"]) == approx([3.4495850040359666, 8.758848728849733], rel=REL)
        assert list(r["p_values"]) == approx([0.0005846943899799412, 8.210475236033952e-18], rel=REL)
        assert list(r["lower"]) == approx([24694542.52174909, 194974325.76223984], rel=REL)
        assert list(r["upper"]) == approx([89859266.3568772, 307561820.5280323], rel=REL)

    def test_residuals_first_last(self, model):
        r = model.simple_regression
        assert (r["predicted"][0], r["residuals"][0]) == approx((308544977.5844492, -308305925.5844492), rel=REL)
        assert (r["predicted"][-1], r["residuals"][-1]) == approx((57276904.43931314, -56860726.43931314), rel=REL)


class TestMultipleRegression:                                 # 'Evil Regression' sheet
    # label: (coefficient, standard error, p-value)   rows 17–32
    COEFS = {
        "Intercept": (-4674085888.042578, 1432181908.686395, 0.0011375155857969751),
        "Tomatometer": (88990864.932416, 40312222.3255959, 0.027504113426384726),
        "Popcorn Meter": (341013756.5163708, 56278747.28706776, 1.937017034144248e-09),
        "Movie Release Year": (2273693.143993409, 714167.4216991876, 0.0014992527800182245),
        "Action": (139170441.07735047, 26586438.018850405, 2.0167275298160264e-07),
        "Adventure": (59584495.00697068, 51338403.05279408, 0.24607420051079204),
        "Documentary": (-195163631.1066828, 94867991.89063887, 0.03992622864138784),
        "Drama": (-75822578.08443081, 32243483.522620715, 0.018889128963378278),
        "Fantasy": (50192358.72096015, 60574876.53878868, 0.40752955079972575),
        "Horror": (-36452964.82364581, 30963494.739856318, 0.23936220853010984),
        "Kids & Family": (150515630.37984532, 28888778.816796914, 2.293529558129872e-07),
        "Musical": (60599924.26482772, 61141414.53158002, 0.3218566510540332),
        "Mystery & Thriller": (-49085548.01627863, 40598516.60334383, 0.22693197981953683),
        "Romance": (-22857370.699560784, 29096817.396013875, 0.43231100508279474),
        "Sci-Fi": (206020096.51525575, 37528453.88894594, 5.1112454128440913e-08),
        "Other": (-35464684.9727616, 35123349.42525391, 0.31287604596385626),
    }

    def test_statistics(self, model):
        r = model.multiple_regression
        assert r["multiple_r"] == approx(0.47055162693321445, rel=REL)
        assert r["r_square"] == approx(0.22141883360949502, rel=REL)
        assert r["adj_r_square"] == approx(0.2096696208370025, rel=REL)
        assert r["standard_error"] == approx(245006438.72802234, rel=REL)

    def test_anova(self, model):
        a = model.multiple_regression["anova"]
        assert a["Regression"][0] == 15 and a["Residual"][0] == 994 and a["Total"][0] == 1009
        assert a["Regression"][1] == approx(1.6968835689538912e19, rel=REL)
        assert a["Residual"][1] == approx(5.966798608807903e19, rel=REL)
        assert a["Total"][1] == approx(7.663682177761794e19, rel=REL)
        assert a["Regression"][3] == approx(18.84541865884707, rel=REL)
        assert a["Regression"][4] == approx(1.0412724984947332e-44, rel=REL)

    @pytest.mark.parametrize("label", COEFS)
    def test_coefficient(self, model, label):
        r = model.multiple_regression
        k = r["coef_labels"].index(label)
        assert (r["coefficients"][k], r["std_errors"][k], r["p_values"][k]) == approx(self.COEFS[label], rel=REL)

    def test_coefficient_order(self, model):
        assert model.multiple_regression["coef_labels"] == list(self.COEFS)

    def test_residuals_first_last(self, model):
        r = model.multiple_regression
        assert (r["predicted"][0], r["residuals"][0]) == approx((302096311.0554106, -301857259.0554106), rel=REL)
        assert (r["predicted"][-1], r["residuals"][-1]) == approx((81323617.22914314, -80907439.22914314), rel=REL)


# ------------------------------------------------------------ Descriptive Statistics
class TestDescriptiveStatistics:
    # Mean, SE, Median, Mode, SD, Variance, Kurtosis, Skewness, Range, Min, Max, Sum, Count
    EXPECTED = {
        "Gross Revenue (Worldwide)": (182910941.0118812, 8671864.29156706, 90732639.5, 49259766,
                                      275596158.52596605, 7.59532425942694e16, 21.490495625746473,
                                      3.725487654659694, 2923709583, 1126, 2923710709, 184740050422, 1010),
        "Tomatometer": (0.5000000000000001, 0.009178334466977722, 0.5, 1, 0.29169203249932685,
                        0.08508424182358836, -1.2002340987040225, None, 1, 0, 1, 505.00000000000006, 1010),
        "Popcorn Meter": (0.6169405940594052, 0.006531452329029556, 0.63, 0.89, 0.2075728022204486,
                          0.04308646822164947, -0.9410950411493078, -0.1747262636446991, 0.88, 0.11,
                          0.99, 623.1099999999992, 1010),
        "Movie Release Year": (2007.9841584158416, 0.35084738032893675, 2009, 2010, 11.150104175590217,
                               124.32482312651437, 2.7863585288663186, -1.1004191320220356, 79, 1946,
                               2025, 2028064, 1010),
        "Action": (0.16336633663366337, 0.011638670407263865, 0, 0, 0.3698827318724258,
                   0.13681323533740886, 1.3289831227346394, 1.8238298695054322, 1, 0, 1, 165, 1010),
    }

    def test_variables_and_order(self, model):    # 14 variables; Sci-Fi and Other missing (Q5)
        names = list(model.descriptive)
        assert len(names) == 14 and names[0] == "Gross Revenue (Worldwide)" and names[-1] == "Romance"

    @pytest.mark.parametrize("var", EXPECTED)
    def test_block(self, model, var):
        got = [v for _, v in model.descriptive[var]]
        for g, e in zip(got, self.EXPECTED[var]):
            if e is None:                          # Tomatometer skew is ~-1.3e-15 (pure round-off)
                assert abs(g) < 1e-12
            else:
                assert g == approx(e, rel=REL)

    def test_romance(self, model):
        d = dict(model.descriptive["Romance"])
        assert d["Mean"] == approx(0.11683168316831684, rel=REL)
        assert d["Kurtosis"] == approx(3.715913879920188, rel=REL)
        assert d["Skewness"] == approx(2.3892592042829324, rel=REL)

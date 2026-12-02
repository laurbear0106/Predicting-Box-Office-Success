"""Tests for significance_label() in moviemodel/labels.py.

Convention agreed for the corrected mode:
  * "Significant at all levels" means p < 0.01 (passes 1%, 5% AND 10%).
  * Otherwise the label names exactly which levels it passes.
  * p equal to an alpha does NOT pass that level (reject only when p < alpha),
    and must never error out (the Excel formula returned #N/A at p == 0.10).

The checks look at what the label *says* (which levels it names); the exact wording
is pinned separately in test_exact_wording. Run with:  python -m pytest tests/test_labels.py
"""
import pytest

from moviemodel.labels import significance_label


def mentions(label: str, level: str) -> bool:
    return level in label


def test_all_levels():
    for p in (1e-19, 1e-13, 0.0099):
        assert "all levels" in significance_label(p).lower()


@pytest.mark.parametrize("p", [0.01, 0.0275, 0.0499])
def test_5_and_10_only(p):
    lbl = significance_label(p)
    assert "all levels" not in lbl.lower()
    assert mentions(lbl, "5%") and mentions(lbl, "10%") and not mentions(lbl, "1%")


@pytest.mark.parametrize("p", [0.05, 0.07, 0.0999])
def test_10_only(p):
    lbl = significance_label(p)
    assert mentions(lbl, "10%") and not mentions(lbl, "5%")


@pytest.mark.parametrize("p", [0.10, 0.25, 1.0])
def test_not_significant(p):
    lbl = significance_label(p).lower()
    assert "not" in lbl or lbl.startswith("no")


def test_never_returns_excel_error():
    for p in (0.01, 0.05, 0.10):
        assert not significance_label(p).startswith("#")


@pytest.mark.parametrize("p,label", [
    (1e-13, "Significant at all levels (1%, 5%, 10%)"),
    (0.0275, "Significant at 5% and 10%"),
    (0.07, "Significant at 10% only"),
    (0.10, "Not significant at any level (1%, 5%, 10%)"),
])
def test_exact_wording(p, label):
    assert significance_label(p) == label

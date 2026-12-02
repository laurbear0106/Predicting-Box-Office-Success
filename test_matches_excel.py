"""Full cell-by-cell check: all 47,895 workbook cells in verify/expected.json (the
workbook's saved values) against run_all().to_cells(). Every formula cell and every
ToolPak/pivot output must match to 1e-9 relative tolerance.

Regenerate expected.json after editing the workbook:  python verify/extract_expected.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "verify"))

from compare import compare  # noqa: E402


def test_every_workbook_cell_matches(model):
    report = compare(model.to_cells())
    assert report["status"] == "PASS", report

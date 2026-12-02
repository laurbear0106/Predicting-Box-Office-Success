"""Raw model inputs: the 1,010 films in columns A–H of the workbook's 'Data' sheet.

Everything else in the workbook is derived from these columns, so they are the
only thing the package needs to load. The CSV shipped in ``moviemodel/data`` is
the source of truth; ``export_inputs`` regenerates it from a workbook on demand.
"""
from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

import numpy as np

DEFAULT_CSV = Path(__file__).with_name("data") / "films.csv"

CSV_COLUMNS = [
    "title",                     # Data!A  Movie Name
    "release_year",              # Data!B  Movie Release Year
    "tomatometer",               # Data!C  Tomatometer (fraction 0–1)
    "popcorn_meter",             # Data!E  Popcorn Meter (fraction 0–1)
    "gross_revenue_worldwide",   # Data!F  Gross Revenue (Worldwide), USD
    "genre",                     # Data!G  Genre
    "genre2",                    # Data!H  Genre 2 (If Applicable); 'N/A' when none
]


@dataclass(frozen=True)
class Films:
    """Column-oriented view of the films, in workbook row order (row 2 = index 0)."""
    title: list[str]
    release_year: np.ndarray            # int64
    tomatometer: np.ndarray             # float64
    popcorn_meter: np.ndarray           # float64
    gross_revenue_worldwide: np.ndarray  # int64
    genre: list[str]
    genre2: list[str]

    def __len__(self) -> int:
        return len(self.title)


def load_inputs(path: str | Path | None = None) -> Films:
    """Load films from the shipped CSV (default), another CSV, or an .xlsx workbook."""
    path = Path(path) if path is not None else DEFAULT_CSV
    if path.suffix.lower() in (".xlsx", ".xlsm"):
        rows = _read_workbook_rows(path)
    else:
        with open(path, newline="", encoding="utf-8") as fh:
            reader = csv.DictReader(fh)
            missing = set(CSV_COLUMNS) - set(reader.fieldnames or [])
            if missing:
                raise ValueError(f"{path} is missing columns: {sorted(missing)}")
            rows = [[r[c] for c in CSV_COLUMNS] for r in reader]
    return Films(
        title=[str(r[0]) for r in rows],
        release_year=np.array([int(r[1]) for r in rows], dtype=np.int64),
        tomatometer=np.array([float(r[2]) for r in rows], dtype=np.float64),
        popcorn_meter=np.array([float(r[3]) for r in rows], dtype=np.float64),
        gross_revenue_worldwide=np.array([int(r[4]) for r in rows], dtype=np.int64),
        genre=[str(r[5]) for r in rows],
        genre2=[str(r[6]) for r in rows],
    )


def export_inputs(workbook: str | Path, csv_path: str | Path = DEFAULT_CSV) -> Path:
    """Re-extract the input columns from a workbook into a CSV. Run this only when
    the Excel data has been edited and you want the package to pick up the change."""
    rows = _read_workbook_rows(Path(workbook))
    csv_path = Path(csv_path)
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    with open(csv_path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(CSV_COLUMNS)
        for r in rows:
            # repr() keeps floats round-trippable bit-for-bit
            w.writerow([r[0], int(r[1]), repr(float(r[2])), repr(float(r[3])), int(r[4]), r[5], r[6]])
    return csv_path


def _read_workbook_rows(path: Path) -> list[list]:
    import openpyxl  # only needed for workbook input

    ws = openpyxl.load_workbook(path, data_only=True, read_only=True)["Data"]
    rows = []
    for a, b, c, _d, e, f, g, h in ws.iter_rows(min_row=2, max_col=8, values_only=True):
        if a is None and b is None:
            break
        rows.append([a, b, c, e, f, g, h])
    return rows

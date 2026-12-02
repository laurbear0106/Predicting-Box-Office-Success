"""Shared fixtures. The baseline model is computed once per test session (~1 s)."""
import dataclasses
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from moviemodel import Films, load_inputs, run_all  # noqa: E402

WORKBOOK = ROOT / "ECMT_463_project_FINAL_DATA.xlsx"
REL = 1e-9  # tolerance used throughout; the port matches Excel to ~1e-11


@pytest.fixture(scope="session")
def films() -> Films:
    return load_inputs()


@pytest.fixture(scope="session")
def model(films):
    return run_all(films)


@pytest.fixture(scope="session")
def model_fixed(films):
    return run_all(films, excel_compat=False)


def subset(f: Films, idx) -> Films:
    """New Films containing only the rows in idx (keeps workbook order of idx)."""
    idx = np.asarray(idx)
    return Films(
        title=[f.title[i] for i in idx],
        release_year=f.release_year[idx],
        tomatometer=f.tomatometer[idx],
        popcorn_meter=f.popcorn_meter[idx],
        gross_revenue_worldwide=f.gross_revenue_worldwide[idx],
        genre=[f.genre[i] for i in idx],
        genre2=[f.genre2[i] for i in idx],
    )


def modify(f: Films, **changes) -> Films:
    """Copy of f with whole columns replaced, e.g. modify(f, genre=new_list)."""
    return dataclasses.replace(f, **changes)

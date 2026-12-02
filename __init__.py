"""Python port of 'ECMT 463 project — Lauren and Ava — FINAL DATA.xlsx'.

    from moviemodel import run_all
    result = run_all()                       # matches the workbook, quirks included
    fixed = run_all(excel_compat=False)      # applies the fixes in QUIRKS.md
"""
from .inputs import Films, export_inputs, load_inputs
from .model import ModelResult, run_all

__all__ = ["run_all", "ModelResult", "Films", "load_inputs", "export_inputs"]

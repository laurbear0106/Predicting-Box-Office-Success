# Agent instructions: moviemodel

Python port of the ECMT 463 box-office workbook (`ECMT_463_project_FINAL_DATA.xlsx`).
`run_all()` (default `excel_compat=True`) must reproduce the workbook exactly;
`run_all(excel_compat=False)` applies the fixes in `moviemodel/QUIRKS.md`.

## Rules

1. **Run the tests after every change to the model.** Any edit under `moviemodel/`
   (code, constants, or `data/films.csv`) is not finished until this passes:

   ```bash
   python -m pytest -q tests
   ```

   The suite takes about 1 second. Don't report a change as done while any test fails.
   If a failure is expected, because the change intentionally alters an output, stop and
   explain which values changed and why before updating any expected value.

2. **Add tests for every new feature or bug fix,** in the same change:
   - new output or sheet logic → a test in `tests/test_scenarios.py` covering a normal case
     and at least one edge case;
   - new Excel-equivalent function → a test in `tests/test_excel_funcs.py`, using a worked
     example from Microsoft's documentation where one exists;
   - a bug fix → a test that fails on the old code and passes on the new;
   - a new workbook quirk → an entry in `moviemodel/QUIRKS.md` plus a test in
     `TestQuirks` showing both the Excel behaviour and the corrected one.

3. **Never edit golden values to make a test pass.** The numbers in
   `tests/test_golden_excel.py` and `verify/expected.json` come from the Excel workbook.
   They change only when the workbook itself changes. In that case: recalculate and
   save in Excel, re-run any Analysis ToolPak tools whose inputs changed, then run
   `python verify/extract_expected.py` and update the golden values from the new
   workbook. Never edit `verify/expected.json` by hand.

4. **Keep `excel_compat=True` byte-for-byte faithful.** Fixes go behind
   `excel_compat=False`; don't change the default mode's outputs.

## Layout

- `moviemodel/`: the package (one module per workbook sheet; `excel_funcs.py` holds the Excel-exact maths)
- `moviemodel/data/films.csv`: the inputs and source of truth; refresh with `export_inputs()`
- `tests/test_golden_excel.py`: hardcoded workbook outputs (default mode)
- `tests/test_matches_excel.py`: all 47,895 cells against `verify/expected.json`
- `tests/test_scenarios.py`: transformed and edited inputs, edge cases, quirks, corrected mode
- `tests/test_excel_funcs.py`: Excel function definitions
- `tests/test_labels.py`: significance-label wording

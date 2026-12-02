# Do Rotten Tomatoes Scores Predict Box Office Revenue? A Python Model

A Python version of the Excel model behind the ECMT 463 (Texas A&M) project, *Do Rotten
Tomato Critic Ratings Predict Box Office Success? An Empirical Analysis of Critic Scores
and Gross Worldwide Revenue*, by Ava Kimberly and Lauren Benton.

It recalculates everything in the original workbook from the raw data: summary
statistics, genre counts, correlations, median-split Welch t-tests, the simple and
multiple OLS regressions, descriptive statistics, and the charts. It reproduces the
workbook's results exactly, and it can also run with the workbook's known errors fixed.

Disclaimer: I used an AI coding assistant (Claude Code) to port the Excel model Ava and I built, then verified every output against the original workbook

## Research question

Does a film's Tomatometer (critic) score predict its worldwide box-office revenue, once
audience score (Popcorn Meter), release year and genre are controlled for?

Sample: 1,010 films from Rotten Tomatoes and Box Office Mojo, with critic scores from
0–100% (10 films at each score). Revenue is in raw US dollars.

## Key results

| | Simple regression | Multiple regression |
|---|---|---|
| Specification | Revenue ~ Tomatometer | + Popcorn Meter, Release Year, 12 genre dummies (Comedy = baseline) |
| Tomatometer coefficient | $251.3M (p < 0.0001) | $89.0M (p = 0.028) |
| R² | 0.071 | 0.221 |
| F | 76.7 | 18.85 (p ≈ 1e-44) |

- The critic-score effect shrinks by about two-thirds once audience score is added.
  Audience score is the strongest predictor ($341M, p ≈ 2e-9).
- Action, Kids & Family and Sci-Fi earn significantly more than Comedy.
  Documentary and Drama earn significantly less.
- Films above the median Tomatometer score earn significantly more than films below it
  (Welch t = 7.59, p ≈ 1e-13). The gap is wider for the Popcorn Meter (t = 9.16, p ≈ 6e-19).

## Quick start

```bash
pip install -r requirements.txt
python -m pytest -q tests          # 114 tests, about 1 second
```

```python
from moviemodel import run_all, charts

r = run_all()                                  # reproduces the Excel workbook exactly
r.multiple_regression["coefficients"]          # regression coefficients
r.graphs["summary"]                            # t-test summary table
r.to_cells()["Evil Regression!B5"]             # any value, by its Excel cell address
charts.save_all(r, "charts/")                  # Figures 1–6 as PNG files

fixed = run_all(excel_compat=False)            # the same model with the workbook's errors fixed
```

Requires Python 3.10+, numpy, scipy and matplotlib. openpyxl is only needed to read the
.xlsx file, and pytest only to run the tests.

## How the model works

Everything is calculated from one input file, `moviemodel/data/films.csv`, which holds
title, release year, Tomatometer, Popcorn Meter, worldwide revenue, genre and secondary
genre for each film. Each Python module handles one sheet of the original workbook:

| Step | Module | Workbook sheet | What it computes |
|---|---|---|---|
| 1 | `inputs.py` | `Data!A:H` | Loads the 1,010 films from the CSV (or from the .xlsx) |
| 2 | `data_sheet.py` | Data | Fresh/Rotten (≥ 60%), films per score, mean/min/max/SD, genre counts, revenue ranges, average revenue by year |
| 3 | `dummy_data.py` | Dummy Data | Regression inputs: 3 numeric variables plus 12 genre dummies. Comedy is the baseline; 8 small genres are pooled into "Other" |
| 4 | `graphs_sheet.py` | Graphs and Visual Data | Correlation matrix; high/low median splits; Welch t-tests at 1%, 5% and 10%; summary table |
| 5 | `toolpak_sheets.py` | Simple / Evil Regression, Descriptive Statistics | Regression output (statistics, ANOVA, coefficients, 95% confidence intervals, residuals) and descriptive statistics |
| 6 | `charts.py` | (charts) | The paper's Figures 1–6 |

`excel_funcs.py` contains Excel-exact versions of the statistical functions:
- `STDEV` uses the sample formula (n − 1).
- `MODE` returns the first value to appear when there's a tie, and `#N/A` when nothing repeats.
- `KURT` and `SKEW` include Excel's small-sample corrections.
- Text matching in `COUNTIF` ignores case.
- The Analysis ToolPak's Welch t-test rounds the degrees of freedom to a whole number
  (717.7 → 718) before computing p-values and critical values.
- Regressions are solved by QR decomposition, as Excel does.

## Verification against Excel

All 47,895 cells of the original workbook were checked against this model. The checker
(`verify/`) was written independently of the model code. Every formula result and every
pasted Analysis ToolPak or PivotTable output matches to within a relative error of 1e-9,
and in practice within 2e-11. The only cells not reproduced are the raw inputs, column
headers and typed notes.

```bash
python verify/run_check.py         # pass/fail report for each sheet
```

## Tests

| File | What it covers |
|---|---|
| `tests/test_golden_excel.py` | Workbook outputs hardcoded as expected values; each one notes its Excel cell |
| `tests/test_matches_excel.py` | All 47,895 cells against `verify/expected.json` |
| `tests/test_scenarios.py` | Rescaled revenue, shuffled rows, subsets of the data, edited films, unknown genres, tied scores, each known workbook error, the corrected mode, CSV round trip |
| `tests/test_excel_funcs.py` | Excel functions checked against Microsoft's documented examples |
| `tests/test_labels.py` | Wording of the significance labels |

Contributors and coding agents: see `AGENTS.md`. Run the tests after every change, add
tests for new features, and never change an Excel-derived expected value to make a test pass.

## Changes from the original Excel project

### How the model is built
- **Everything is recalculated.** In the workbook, the regressions, t-tests, descriptive
  statistics and the revenue-by-year pivot are pasted Analysis ToolPak/PivotTable output
  that doesn't update when the data changes. Here, every result is recalculated from the
  data on each run.
- **A single data file.** The films live in a CSV. The workbook's copied helper columns
  are produced by the code instead of stored. Use `export_inputs("workbook.xlsx")` to
  refresh the CSV after editing the data in Excel.
- **Charts.** The workbook has 8 charts, two of them duplicates. They're redrawn here as
  the paper's 6 figures, using the same settings (red trendlines; the box plot uses the
  "exclusive" quartile method and shows means; the trendline on the revenue-over-time line
  chart is fit by position on the axis, as Excel does).
- **Clearer errors.** An unrecognized genre, or a t-test group with fewer than two films,
  now stops the model with a plain message. In Excel these give `#N/A` or a ToolPak error.

### Errors found in the workbook
Running with `excel_compat=True` (the default) reproduces these errors so the outputs
match the workbook. Running with `excel_compat=False` fixes them. Each one is documented
in `moviemodel/QUIRKS.md` with the formula that fixes it in Excel.

| # | Workbook error | Corrected behavior |
|---|---|---|
| Q1 | Copy-pasted formulas in the films-per-score table count the wrong scores from score 84 down. The totals are only right because every score has exactly 10 films | Each row counts its own score |
| Q2 | The last revenue range uses `<` instead of `≤`, so the highest-grossing film isn't counted (total 1,009). The range boundaries were typed in by hand | Boundaries are calculated from the data; all 1,010 films are counted |
| Q3 | The two significance labels in the t-test table use different wording, and both error out at p = 0.10 exactly | One rule: "Significant at all levels (1%, 5%, 10%)", "Significant at 5% and 10%", "Significant at 10% only", or "Not significant at any level (1%, 5%, 10%)" |
| Q4 | A genre the "Other" formula doesn't list returns `#N/A` and breaks the regression | Any unlisted genre is counted as Other |
| Q5 | Descriptive Statistics leaves out Sci-Fi and Other, although both are in the regression | Both are included |

### Paper vs. workbook
These differences were found during the conversion. The workbook values are the ones
this model reproduces.

| | Paper | Workbook |
|---|---|---|
| Mean revenue (Table 1) | $182,809,603.45 | $182,910,941.01 |
| Release-year standard deviation (Table 1) | 11.14 | 11.15 |
| Sample size (Section III) | 1,000 films | 1,010 films |
| Share of films under $585M | ≈ 93% | 92.5% (934 / 1,010) |
| Table 2 significance label | "Significant at all levels" | "Significant" |
| Regression tab name (Appendix) | "Multiple Regression" | "Evil Regression" |

## Limitations
These come from the original study, not the conversion: one cross-section of films, raw
(unlogged) revenue with strong right skew, and no controls for budget, franchise status
or marketing. The coefficients are conditional correlations, not causal effects. See the
paper's Sections IV and VI.

## Repository layout

```
moviemodel/          the package (one module per workbook sheet)
  data/films.csv     input data: the source of truth
  QUIRKS.md          record of workbook errors and paper discrepancies
tests/               pytest suite
verify/              independent cell-by-cell checker; expected.json = workbook values
charts/              the paper's Figures 1–6
ECMT_463_project_FINAL_DATA.xlsx   the original workbook
AGENTS.md, CLAUDE.md               rules for coding agents
```

## Credits
Ava Kimberly and Lauren Benton: data collection, Excel model and paper. 

ECMT 463, Texas A&M University; instructor Han Xu.

Data: Rotten Tomatoes and Box Office Mojo (IMDbPro).

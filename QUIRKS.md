# Discrepancy log

`run_all()` defaults to `excel_compat=True`, which reproduces the workbook exactly,
bugs included, so the port can be verified cell by cell. `run_all(excel_compat=False)`
applies the fixes described below. Each entry says what Excel does, why it matters,
how to fix the workbook, and what the corrected Python mode does.

## Workbook bugs

### Q1. Score-count formulas point at the wrong scores — `Data!K19:K102`
- **What Excel does:** `K3:K18` count 100%…85% correctly. From `K19` down, the formulas
  were copy-pasted and repeat the criteria 100%, 99%, …, 85% in a cycle. For example,
  `K19` (score 84) counts films with 100%.
- **Why it matters:** the totals are only right by coincidence. The sample has exactly 10
  films at every score from 0–100, so every cell reads 10 either way. Edit the data and
  this table becomes wrong without any error showing.
- **Excel fix:** in `K3`, enter `=COUNTIF(C:C,J3/100)` and fill down to `K103`.
- **Python (corrected):** each row counts its own score. With today's data the output is
  identical.

### Q2. The top-grossing film is missing from the revenue ranges — `Data!P29:P33`
- **What Excel does:** every range uses `< upper`, including the last one, so the maximum
  ($2,923,710,709) falls in no range and the five counts add up to **1,009**, not 1,010.
  The boundaries are also typed in by hand. They aren't exactly equal widths; the inner
  edges are $1–2 off from (max − min)/5.
- **Why it matters:** this feeds Figure 1, so the paper's histogram is one film short.
- **Excel fix:** calculate the edges, e.g. `=MIN(F:F)+k*(MAX(F:F)-MIN(F:F))/5`, and use
  `"<="&` in the last `COUNTIFS`.
- **Python (corrected):** edges are calculated from min/max and the last range is closed.
  The counts become 934 / 66 / 6 / 2 / **2** (sum 1,010).

### Q3. Significance labels don't match each other — `Graphs and Visual Data!R111:R112`
- **What Excel does:** R111 returns plain "Significant" for p < 0.01, < 0.05 and < 0.10
  alike. R112 returns "Significant", "Significant at 5%" and "Significant at 10%". Both
  `IFS` formulas return `#N/A` when p is exactly 0.10, because no branch covers it.
  The paper (Table 2) prints "Significant at all levels", which neither cell shows.
- **Agreed convention:** "Significant at all levels" means p < 0.01 (rejects H0 at 1%,
  5% **and** 10%). Below that, the label names exactly which levels it passes.
- **Excel fix:** use one formula for both rows, with a catch-all `TRUE` branch, e.g.
  `=IFS(N111<0.01,"Significant at all levels (1%, 5%, 10%)",N111<0.05,"Significant at 5% and 10%",N111<0.1,"Significant at 10% only",TRUE,"Not significant at any level (1%, 5%, 10%)")`.
  This wording is the same as `significance_label()` in Python.
- **Python (corrected):** `moviemodel.labels.significance_label()`:

  | p-value | Label |
  |---|---|
  | p < 0.01 | Significant at all levels (1%, 5%, 10%) |
  | 0.01 ≤ p < 0.05 | Significant at 5% and 10% |
  | 0.05 ≤ p < 0.10 | Significant at 10% only |
  | p ≥ 0.10 | Not significant at any level (1%, 5%, 10%) |

### Q4. A new genre would break the regression — `Dummy Data!AA` ("Other")
- **What Excel does:** the `IFS` only lists the 20 genres in the current data. A film with
  any other primary genre (e.g. "Animation") gets `#N/A`, and the regression fails.
- **Excel fix:** add a final `TRUE,1` branch so any unlisted genre goes to Other.
- **Python:** compat mode raises a clear `ValueError` naming the unmapped genre (instead of
  silently matching Excel's `#N/A`). Corrected mode treats it as Other.

### Q5. Descriptive Statistics skips two regressors — `Descriptive Statistics` sheet
- **What Excel does:** the ToolPak run covered `Dummy Data!L:Y` only, so **Sci-Fi** and
  **Other** have no summary statistics, even though both are in the regression.
- **Excel fix:** rerun Data Analysis → Descriptive Statistics on `L1:AA1011`.
- **Python (corrected):** adds both variables (16 columns instead of 14).

## Behaviours that are faithful, not bugs (same in both modes)

| Item | Detail |
|---|---|
| Frozen outputs | Both regressions, the t-tests, Descriptive Statistics and the year pivot are pasted ToolPak/PivotTable output in Excel. They go stale if the data changes. Python always recalculates them. |
| `Data!AC9` = 87.48 | Typed in by hand. It equals 1,837 genre tags / 21 genres present, rounded to 2 dp. Python calculates it. |
| Welch degrees of freedom | The ToolPak rounds Welch's df to an integer (717.73 → 718, 667.36 → 667) before computing p-values and critical values. Python does the same. |
| Median split ties | "High" means score ≥ median, so films exactly at the median count as High (510 vs 500, 507 vs 503). |
| Revenue-over-time trendline | It's a line chart on a category axis, so Excel fits the trendline against positions 1…58, not the actual years (the year gaps are ignored). The Python chart does the same. |
| Text matching | Excel's `COUNTIF` and `=` on text ignore case; Python does too. |

## Paper vs. workbook

| # | Paper says | Workbook shows |
|---|---|---|
| P1 | Mean revenue $182,809,603.45 (Table 1) | $182,910,941.01 |
| P2 | Release-year Std. 11.14 (Table 1) | 11.15 |
| P3 | "1,000 films" (Section III) | 1,010 films (elsewhere the paper also says 1,010) |
| P4 | "≈93% of films earn under $585 million" | 934 / 1,010 = 92.5% (or 92.6% of the 1,009 counted, see Q2) |
| P5 | Table 2: "Significant at all levels" for both rows | R111 "Significant", R112 "Significant" (see Q3) |
| P6 | Appendix: tab named "Multiple Regression" | Tab is named "Evil Regression" |
| P7 | Section III: Genre 2 is not mentioned | Genre 2 counts toward the genre totals and the 87.48 average, but isn't used in the regression |

Minor: the label "Pocorn Meter" (`Data!N4`) is a typo. It's kept in compat mode so the
cells match. The data has 13 duplicate titles (remakes such as *The Lion King*), so
rows are tracked by position, never by title.

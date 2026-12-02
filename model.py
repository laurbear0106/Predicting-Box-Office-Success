"""Top-level entry point: run the whole workbook in one call."""
from __future__ import annotations

from dataclasses import dataclass, field

from . import data_sheet, dummy_data, graphs_sheet, toolpak_sheets
from .inputs import Films, load_inputs


@dataclass
class ModelResult:
    films: Films
    excel_compat: bool
    data: dict
    dummy: dict
    graphs: dict
    simple_regression: dict
    multiple_regression: dict
    descriptive: dict
    _cells: dict | None = field(default=None, repr=False)

    def to_cells(self) -> dict:
        """Map 'Sheet!A1' -> value, laid out exactly like the workbook."""
        if self._cells is None:
            c = {}
            c.update(data_sheet.cells(self.films, self.data))
            c.update(dummy_data.cells(self.films, self.dummy))
            c.update(graphs_sheet.cells(self.films, self.graphs))
            c.update(toolpak_sheets.regression_cells("Simple Regression", self.simple_regression))
            c.update(toolpak_sheets.regression_cells("Evil Regression", self.multiple_regression))
            c.update(toolpak_sheets.descriptive_cells(self.descriptive))
            self._cells = c
        return self._cells


def run_all(inputs: str | Films | None = None, excel_compat: bool = True) -> ModelResult:
    """Run every sheet.

    inputs:        None (shipped CSV), a path to a CSV/.xlsx, or a Films object.
    excel_compat:  True reproduces the workbook exactly, quirks included;
                   False applies the fixes documented in QUIRKS.md.
    """
    films = inputs if isinstance(inputs, Films) else load_inputs(inputs)
    dummy = dummy_data.compute(films, excel_compat)
    return ModelResult(
        films=films,
        excel_compat=excel_compat,
        data=data_sheet.compute(films, excel_compat),
        dummy=dummy,
        graphs=graphs_sheet.compute(films, excel_compat),
        simple_regression=toolpak_sheets.simple_regression(dummy),
        multiple_regression=toolpak_sheets.multiple_regression(dummy),
        descriptive=toolpak_sheets.descriptive(dummy, excel_compat),
    )

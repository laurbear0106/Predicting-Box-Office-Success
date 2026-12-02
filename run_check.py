"""Run the moviemodel port and compare against expected.json.

CLI: python3 verify/run_check.py [--rel-tol X] [--abs-tol Y]
"""
import os as _os
_HERE = _os.path.dirname(_os.path.abspath(__file__))
_ROOT = _os.path.dirname(_HERE)

import argparse
import json
import math
import sys

sys.path.insert(0, _HERE)
sys.path.insert(0, _ROOT)

from compare import compare, format_report, EXPECTED, REPORT  # noqa: E402

ACTUAL = _HERE + "/actual.json"


def _safe(v):
    try:
        import numpy as np
        if isinstance(v, np.generic):
            v = v.item()
    except Exception:
        pass
    if isinstance(v, float) and (math.isnan(v) or math.isinf(v)):
        return repr(v)
    if v is None or isinstance(v, (bool, int, float, str)):
        return v
    if hasattr(v, "isoformat"):
        return v.isoformat()
    return repr(v)


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--rel-tol", type=float, default=1e-9)
    p.add_argument("--abs-tol", type=float, default=1e-9)
    a = p.parse_args(argv)

    from moviemodel import run_all
    cells = run_all().to_cells()
    cells = {str(k): _safe(v) for k, v in cells.items()}
    with open(ACTUAL, "w") as f:
        json.dump(cells, f)
    rep = compare(cells, EXPECTED, a.rel_tol, a.abs_tol, REPORT)
    print(format_report(rep))
    return 0 if rep["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())

"""Compare a port's cell dict against expected.json.

CLI: python3 verify/compare.py --actual actual.json
"""
import os as _os
_HERE = _os.path.dirname(_os.path.abspath(__file__))
_ROOT = _os.path.dirname(_HERE)

import argparse
import json
import math
import re
import sys
from collections import defaultdict

EXPECTED = _HERE + "/expected.json"
REPORT = _HERE + "/report.json"
MAX_LIST = 25
_KEY_RE = re.compile(r"^(.*)!([A-Z]+)(\d+)$")


def col2n(s):
    n = 0
    for ch in s:
        n = n * 26 + ord(ch) - 64
    return n


def n2col(n):
    s = ""
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


def normalize_key(k):
    """Accept "'Sheet'!$A$1" variants; return canonical "Sheet!A1"."""
    k = str(k).replace("$", "")
    if "!" in k:
        sh, ref = k.rsplit("!", 1)
        if len(sh) >= 2 and sh[0] == "'" and sh[-1] == "'":
            sh = sh[1:-1].replace("''", "'")
        k = f"{sh}!{ref.upper()}"
    return k


def split_key(k):
    m = _KEY_RE.match(k)
    if not m:
        return k.split("!")[0] if "!" in k else "?", None, None
    return m.group(1), col2n(m.group(2)), int(m.group(3))


def is_num(x):
    if isinstance(x, bool):
        return False
    if isinstance(x, (int, float)):
        return True
    try:  # numpy scalars
        import numpy as np
        return isinstance(x, (np.integer, np.floating))
    except Exception:
        return False


def values_match(a, e, rel_tol, abs_tol):
    """Return (match: bool, rel_err or None)."""
    if isinstance(e, bool) or isinstance(a, bool):
        # bools only match bools (Excel TRUE/FALSE are distinct from 1/0)
        if isinstance(e, bool) and isinstance(a, bool):
            return a == e, None
        try:
            import numpy as np
            if isinstance(e, bool) and isinstance(a, np.bool_):
                return bool(a) == e, None
        except Exception:
            pass
        return False, None
    if is_num(e):
        if not is_num(a):
            return False, None
        a, e = float(a), float(e)
        if math.isnan(a) or math.isnan(e):
            return False, None
        ok = math.isclose(a, e, rel_tol=rel_tol, abs_tol=abs_tol)
        rel = abs(a - e) / abs(e) if e != 0 else abs(a - e)
        return ok, rel
    if isinstance(e, str):
        return isinstance(a, str) and a == e, None
    return a == e, None


def compress(cells):
    """cells: iterable of (col, row). Return list of range strings.
    Group runs of consecutive rows per column, then merge identical
    row-runs across adjacent columns into rectangles."""
    by_col = defaultdict(list)
    for c, r in cells:
        by_col[c].append(r)
    runs = defaultdict(list)  # (r0, r1) -> [cols]
    for c, rows in by_col.items():
        rows.sort()
        start = prev = rows[0]
        for r in rows[1:]:
            if r == prev + 1:
                prev = r
                continue
            runs[(start, prev)].append(c)
            start = prev = r
        runs[(start, prev)].append(c)
    rects = []
    for (r0, r1), cols in runs.items():
        cols.sort()
        cs = cp = cols[0]
        for c in cols[1:]:
            if c == cp + 1:
                cp = c
                continue
            rects.append((cs, r0, cp, r1))
            cs = cp = c
        rects.append((cs, r0, cp, r1))
    rects.sort(key=lambda t: (t[0], t[1]))
    out = []
    for c0, r0, c1, r1 in rects:
        a = f"{n2col(c0)}{r0}"
        b = f"{n2col(c1)}{r1}"
        out.append(a if a == b else f"{a}:{b}")
    return out


def _jsonable(v):
    if is_num(v) and not isinstance(v, (int, float)):
        return v.item()
    if v is None or isinstance(v, (bool, int, float, str)):
        return v
    return repr(v)


def compare(actual, expected_path=EXPECTED, rel_tol=1e-9, abs_tol=1e-9,
            report_path=REPORT):
    with open(expected_path) as f:
        expected = json.load(f)
    act = {normalize_key(k): v for k, v in actual.items()}

    sheets = defaultdict(lambda: {
        "expected": 0, "expected_formula": 0, "expected_constant": 0,
        "covered": 0, "matched": 0, "mismatched": 0, "mismatches": [],
        "_unc_f": [], "_unc_c": [], "extra": []})

    for key, info in expected.items():
        sh, c, r = split_key(key)
        s = sheets[sh]
        e, kind = info["value"], info["kind"]
        s["expected"] += 1
        s["expected_" + kind] += 1
        if key not in act or act[key] is None:
            (s["_unc_f"] if kind == "formula" else s["_unc_c"]).append((c, r))
            continue
        s["covered"] += 1
        a = act[key]
        ok, rel = values_match(a, e, rel_tol, abs_tol)
        if ok:
            s["matched"] += 1
        else:
            s["mismatched"] += 1
            if len(s["mismatches"]) < MAX_LIST:
                s["mismatches"].append({"key": key, "kind": kind,
                                        "expected": e,
                                        "actual": _jsonable(a),
                                        "rel_err": rel})
    for key in act:
        if key not in expected:
            sh = split_key(key)[0]
            sheets[sh]["extra"].append(key)

    total_mis = total_unc_f = 0
    for sh, s in sheets.items():
        s["uncovered_formula_count"] = len(s["_unc_f"])
        s["uncovered_constant_count"] = len(s["_unc_c"])
        s["uncovered_formula"] = compress(s.pop("_unc_f")) if s["uncovered_formula_count"] else []
        s["uncovered_constant"] = compress(s.pop("_unc_c")) if s["uncovered_constant_count"] else []
        s.pop("_unc_f", None)
        s.pop("_unc_c", None)
        s["extra_count"] = len(s["extra"])
        s["extra"] = sorted(s["extra"])[:200]
        total_mis += s["mismatched"]
        total_unc_f += s["uncovered_formula_count"]

    report = {
        "status": "PASS" if total_mis == 0 and total_unc_f == 0 else "FAIL",
        "rel_tol": rel_tol, "abs_tol": abs_tol,
        "total_expected": len(expected),
        "total_mismatched": total_mis,
        "total_uncovered_formula": total_unc_f,
        "sheets": dict(sheets),
    }
    if report_path:
        with open(report_path, "w") as f:
            json.dump(report, f, indent=1, default=repr)
    return report


def _clip(lst, n=40):
    s = ", ".join(lst[:n])
    return s + (f", ... (+{len(lst) - n} more ranges)" if len(lst) > n else "")


def format_report(rep):
    L = [f"OVERALL: {rep['status']}  (expected cells={rep['total_expected']}, "
         f"mismatches={rep['total_mismatched']}, "
         f"uncovered formula cells={rep['total_uncovered_formula']}, "
         f"rel_tol={rep['rel_tol']}, abs_tol={rep['abs_tol']})", ""]
    for sh, s in rep["sheets"].items():
        L.append(f"== {sh} ==")
        L.append(f"  expected: {s['expected']} (formula {s['expected_formula']}, "
                 f"constant {s['expected_constant']})  covered: {s['covered']}  "
                 f"matched: {s['matched']}  mismatched: {s['mismatched']}")
        for m in s["mismatches"]:
            rel = "" if m["rel_err"] is None else f"  rel_err={m['rel_err']:.3g}"
            L.append(f"    MISMATCH {m['key']} [{m['kind']}]: expected={m['expected']!r} "
                     f"actual={m['actual']!r}{rel}")
        if s["mismatched"] > len(s["mismatches"]):
            L.append(f"    ... {s['mismatched'] - len(s['mismatches'])} more mismatches")
        if s["uncovered_formula_count"]:
            L.append(f"  UNCOVERED formula cells ({s['uncovered_formula_count']}): "
                     + _clip(s["uncovered_formula"]))
        if s["uncovered_constant_count"]:
            L.append(f"  uncovered constant cells ({s['uncovered_constant_count']}): "
                     + _clip(s["uncovered_constant"]))
        if s["extra_count"]:
            L.append(f"  extra keys not in expected ({s['extra_count']}): "
                     + _clip(s["extra"], 25))
        L.append("")
    return "\n".join(L)


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--actual", required=True)
    p.add_argument("--expected", default=EXPECTED)
    p.add_argument("--rel-tol", type=float, default=1e-9)
    p.add_argument("--abs-tol", type=float, default=1e-9)
    p.add_argument("--report", default=REPORT)
    a = p.parse_args(argv)
    with open(a.actual) as f:
        actual = json.load(f)
    rep = compare(actual, a.expected, a.rel_tol, a.abs_tol, a.report)
    print(format_report(rep))
    return 0 if rep["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())

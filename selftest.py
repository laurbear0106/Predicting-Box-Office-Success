import os as _os
_HERE = _os.path.dirname(_os.path.abspath(__file__))
_ROOT = _os.path.dirname(_HERE)

import json, sys
sys.path.insert(0, _HERE)
from compare import compare, format_report
exp = json.load(open(_HERE + '/expected.json'))
act = {k: v['value'] for k, v in exp.items()}
# identity -> PASS
r = compare(act, report_path=None); assert r['status'] == 'PASS', r['status']
# int vs float equality and tiny noise -> still PASS
k_int = next(k for k, v in exp.items() if type(v['value']) is int and v['kind']=='formula')
act[k_int] = float(act[k_int])
k_f = 'Graphs and Visual Data!T41' if 'Graphs and Visual Data!T41' in exp else next(k for k,v in exp.items() if type(v['value']) is float and v['kind']=='formula')
act[k_f] = exp[k_f]['value'] * (1 + 1e-12)
assert compare(act, report_path=None)['status'] == 'PASS'
# perturbations
act[k_f] = exp[k_f]['value'] * 1.001
k_sr = next(k for k,v in exp.items() if k.startswith('Simple Regression') and isinstance(v['value'], float))
act[k_sr] = exp[k_sr]['value'] + 1
k_str = next(k for k,v in exp.items() if k.startswith('Dummy Data') and v['kind']=='formula' and isinstance(v['value'], str))
act[k_str] = act[k_str] + ' '
k_bool = k_int; act[k_bool] = True if exp[k_int]['value'] != 1 else False
# drops: a formula block, some constants
for r_ in range(100, 200): act.pop(f'Dummy Data!P{r_}', None); act.pop(f'Dummy Data!Q{r_}', None)
act.pop('Graphs and Visual Data!D60', None)
for r_ in range(2, 1012): act.pop(f'Data!A{r_}', None)
act["'Data'!$ZZ$9"] = 5
act['Evil Regression!Z1'] = 'x'
r = compare(act)
print(format_report(r))
print('perturbed:', k_f, k_sr, k_str, k_bool)
assert r['status'] == 'FAIL'
mm = {m['key'] for s in r['sheets'].values() for m in s['mismatches']}
assert {k_f, k_sr, k_str, k_bool} <= mm, mm
assert r['total_mismatched'] == 4
assert 'P100:Q199' in r['sheets']['Dummy Data']['uncovered_formula']
assert 'D60' in r['sheets']['Graphs and Visual Data']['uncovered_formula']
assert r['sheets']['Data']['uncovered_constant'] == ['A2:A1011'], r['sheets']['Data']['uncovered_constant']
assert r['sheets']['Data']['extra'] == ['Data!ZZ9']
assert r['sheets']['Evil Regression']['extra'] == ['Evil Regression!Z1']
# constants-only drop with no mismatch -> PASS
act2 = {k: v['value'] for k, v in exp.items() if v['kind']=='formula'}
assert compare(act2, report_path=None)['status'] == 'PASS'
print('SELFTEST OK')

#!/usr/bin/env python3
"""Gates for t-2026-12-01-mettadinc-wx-graded (T-GRADED): Div/Rat into a value carrier (E3) and
type-form maps (E4) in a Graded module, beyond-release only; the release build keeps refusing them."""
import os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
DC = os.environ.get('DCALC') or os.path.join(ROOT, 'build', 'dcalc', 'dcalc')
FXD = os.path.join(HERE, 'fixtures')
fails = 0
def report(name, ok, extra=''):
    global fails
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  ' + extra[:300]))
    fails += 0 if ok else 1
def rows(fx, beyond):
    args = [DC] + (['--beyond-release'] if beyond else []) + [os.path.join(FXD, fx)]
    p = subprocess.run(args, capture_output=True, text=True, timeout=300)
    out = {}
    for l in p.stdout.splitlines():
        if ' => ' not in l: continue
        k, v = l.split(' => ', 1)
        m = re.search(r'\(Status (\w+)\)', v); out[k.strip()] = (m.group(1) if m else '?', v)
    return p.returncode, out
POS = {  # beyond: expected status (+ substring) per request
    'WG1 (Defects Grid)': ('Checked', None),
    'WG1 (MeasureBehavioral Grid (Horizon (Steps 1)))': ('Checked', '(Defect (Interval 1/2 1/2)'),
    'WG1 (CheckBehavioral Grid (Horizon (Steps 0)))': ('Refuted', '(Left (Rat 1 2)) (Right (Rat 0 1))'),
}
NEG = {  # beyond: Div into a non-value carrier stays out of the fragment
    'WGN1 (Defects Id)': ('Unsupported', 'outside the M2 fragment'),
    'WGN1 (CheckBehavioral Id (Horizon (Steps 0)))': ('Unsupported', 'outside the M2 fragment'),
}
for fx, exp in (('wg_pos.metta', POS), ('wg_neg.metta', NEG)):
    rc, got = rows(fx, True)
    report('%s beyond: ran, %d rows' % (fx, len(exp)), rc == 0 and len(got) == len(exp), str(sorted(got)))
    for k, (st, sub) in exp.items():
        g = got.get(k, ('missing', ''))
        report('%s beyond: %s -> %s' % (fx, k, st), g[0] == st and (sub is None or sub in g[1]), g[1])
    rc, got = rows(fx, False)
    report('%s release: every row Unsupported (NatArith outside first release)' % fx,
           rc == 0 and len(got) == len(exp) and all(s == 'Unsupported' and 'outside the first release' in v for s, v in got.values()),
           str(got)[:300])
REL = ('WGR1 (Defects Same)', 'WGR1 (CheckBehavioral Same (Horizon (Steps 0)))')
rc, got = rows('wg_rel.metta', True)   # Graded, no NatArith: type-form To + crisp If/Eq
report('wg_rel.metta beyond: both rows Checked', rc == 0 and all(got.get(k, ('?',))[0] == 'Checked' for k in REL), str(got)[:300])
rc, got = rows('wg_rel.metta', False)  # release keeps type-form maps Crisp-only (kills an ungated logic_profile)
report('wg_rel.metta release: both rows Unsupported (outside the M2 fragment)',
       rc == 0 and all(got.get(k, ('?', ''))[0] == 'Unsupported' and 'outside the M2 fragment' in got[k][1] for k in REL), str(got)[:300])
# wl_pos: crisp And/Or/Not/Eq conditions + NatArith Le/Lt/Max/Rem/Sub heads in Graded Cases; WL1C = same maps as literal rows.
WL = {'(Defects R)': ('Checked', None),
      '(CheckBehavioral R (Horizon (Steps 1)))': ('Checked', None),
      '(CheckBehavioral R2 (Horizon (Steps 1)))': ('Refuted', '(Pair 0 1) (Codes no no) (Word) (Query obs) (Left no) (Right yes)')}
rc, got = rows('wl_pos.metta', True)
report('wl_pos.metta beyond: ran, 6 rows', rc == 0 and len(got) == 6, str(sorted(got)))
for mod in ('WL1', 'WL1C'):
    for r, (st, sub) in WL.items():
        g = got.get(mod + ' ' + r, ('missing', ''))
        report('wl_pos.metta beyond: %s %s -> %s' % (mod, r, st), g[0] == st and (sub is None or sub in g[1]), g[1])
def _mask(v, mod): return re.sub(r'\(Digest [^)]*\)', '', v).replace('(Module %s)' % mod, '(Module X)')
report('wl_pos.metta beyond: lowered WL1 == literal WL1C (masked)',
       all(_mask(got.get('WL1 ' + r, ('', 'a'))[1], 'WL1') == _mask(got.get('WL1C ' + r, ('', 'b'))[1], 'WL1C') for r in WL))
rc, got = rows('wl_pos.metta', False)
report('wl_pos.metta release: every row Unsupported (NatArith outside first release)',
       rc == 0 and len(got) == 6 and all(s == 'Unsupported' and 'outside the first release' in v for s, v in got.values()), str(got)[:300])
# Graded Body maps (beyond only): each module X has a literal-rows twin XC; beyond answers must be equal (masked).
_m = _mask   # same digest/module mask as wl_pos
def twin(fx, mod, reqs, beyond_exp, rel_mod_exp, rel_twin_exp):
    rc, got = rows(fx, True)
    for r, st in zip(reqs, beyond_exp):
        a = got.get(mod + ' ' + r, ('missing', 'a')); b = got.get(mod + 'C ' + r, ('missing', 'b'))
        report('%s beyond: %s %s -> %s, == twin' % (fx, mod, r, st), rc == 0 and a[0] == st and _m(a[1], mod) == _m(b[1], mod + 'C'), a[1])
    rc, got = rows(fx, False)
    for r, st in zip(reqs, rel_twin_exp):
        report('%s release: %sC %s -> %s' % (fx, mod, r, st), got.get(mod + 'C ' + r, ('missing',))[0] == st, str(got.get(mod + 'C ' + r)))
    for r in reqs:
        g = got.get(mod + ' ' + r, ('missing', ''))
        report('%s release: %s %s Unsupported%s' % (fx, mod, r, ' (' + rel_mod_exp + ')' if rel_mod_exp else ''), g[0] == 'Unsupported' and rel_mod_exp in g[1], g[1])
twin('wb_pos.metta', 'WB1', ['(Defects R)', '(CheckBehavioral R (Horizon (Steps 1)))', '(CheckBehavioral R2 (Horizon (Steps 0)))'],
     ['Checked', 'Refuted', 'Refuted'], 'outside the first release', ['Unsupported'] * 3)
twin('wb_rel.metta', 'WBR1', ['(Defects R)', '(CheckBehavioral R (Horizon (Steps 1)))'], ['Checked', 'Refuted'], '', ['Checked', 'Refuted'])
twin('wb_rel2.metta', 'WBQ1', ['(Defects R)'], ['Checked'], '', ['Checked'])
rc, got = rows('ws_neg.metta', True)
g = got.get('WS1 (Defects R)', ('missing', ''))
report('ws_neg.metta beyond: Sub leaving carrier Count -> InvalidInput', g[0] == 'InvalidInput', g[1])
rc, got = rows('ws_neg.metta', False)
report('ws_neg.metta release: Unsupported', got.get('WS1 (Defects R)', ('missing',))[0] == 'Unsupported', str(got))
rc, got = rows('wo_neg.metta', True)   # 64-bit overflow in nested NatArith Sub
g = got.get('WO1 (Defects R)', ('missing', ''))
report('wo_neg.metta beyond: Sub 64-bit overflow -> InvalidInput', g[0] == 'InvalidInput', g[1])
rc, got = rows('wo_neg.metta', False)
report('wo_neg.metta release: Unsupported', got.get('WO1 (Defects R)', ('missing',))[0] == 'Unsupported', str(got))
WLN = ['WLN1 (Defects R)', 'WLN2 (Defects R)', 'WLN3 (Defects R)', 'WLN4 (Defects R)', 'WLN5 (Defects R)',
       'WLN6 (CheckBehavioral R (Horizon (Steps 1)))', 'WLN7 (Defects R)', 'WLN8 (Defects R)']
rc, got = rows('wl_neg.metta', True)   # And/Or/Not on non-Bool, Le/Lt/Rem/Quot on a Symbol, Max out of carrier
report('wl_neg.metta beyond: every row InvalidInput (never Checked/Refuted)', rc == 0 and all(got.get(k, ('?',))[0] == 'InvalidInput' for k in WLN), str(got)[:300])
rc, got = rows('wl_neg.metta', False)
report('wl_neg.metta release: every row Unsupported', rc == 0 and all(got.get(k, ('?',))[0] == 'Unsupported' for k in WLN), str(got)[:300])
print('wx_graded: %s (%d failures)' % ('PASS' if not fails else 'FAIL', fails))
sys.exit(1 if fails else 0)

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
# review 1 F1: wg_body = wg_pos with the strength map (If/Eq/Add/Div/Rat) in Body form over GetTuple
POSB = {k.replace('WG1 ', 'WGB1 ', 1): v for k, v in POS.items()}
# review 1 F3: wg_eqn = wg_pos where strength is 1 when (Eq (Div p (Add p n)) (Rat 2 4)); Eq must compare normalised
# rationals, so belief (1,1) maps to 1 and the defect is 2/3 (an unnormalised Eq gives 1/2).
EQN = {
    'WGQ1 (Defects Grid)': ('Checked', '(Defects (Current (Interval 2/3 2/3))'),
    'WGQ1 (MeasureBehavioral Grid (Horizon (Steps 1)))': ('Checked', '(Defect (Interval 2/3 2/3))'),
    'WGQ1 (CheckBehavioral Grid (Horizon (Steps 0)))': ('Refuted', '(Defect (Interval 2/3 2/3))'),
}
for fx, exp in (('wg_pos.metta', POS), ('wg_body.metta', POSB), ('wg_eqn.metta', EQN), ('wg_neg.metta', NEG)):
    rc, got = rows(fx, True)
    report('%s beyond: ran, %d rows' % (fx, len(exp)), rc == 0 and len(got) == len(exp), str(sorted(got)))
    for k, (st, sub) in exp.items():
        g = got.get(k, ('missing', ''))
        report('%s beyond: %s -> %s' % (fx, k, st), g[0] == st and (sub is None or sub in g[1]), g[1])
    rc, got = rows(fx, False)
    report('%s release: every row Unsupported (NatArith outside first release)' % fx,
           rc == 0 and len(got) == len(exp) and all(s == 'Unsupported' and 'outside the first release' in v for s, v in got.values()),
           str(got)[:300])
_, gp = rows('wg_pos.metta', True); _, gb = rows('wg_body.metta', True)
_m = lambda v, mod: re.sub(r'\(Digest [^)]*\)', '', v).replace('(Module %s)' % mod, '(Module X)')
report('wg_body.metta beyond: Body-form Div answers == Cases-form wg_pos (masked)',
       len(gp) == 3 and all(_m(gp[k][1], 'WG1') == _m(gb.get(k.replace('WG1 ', 'WGB1 ', 1), ('', 'x'))[1], 'WGB1') for k in POS), str(gb)[:300])
# review 1 F2 (WX-GRADED): Sub was a Graded-only head. WX-TRANSFER-2 (t-2026-12-04-mettadinc-wx-transfer-2-v2) also lowers it
# in Crisp NatArith modules, beyond release only (ex3's cell maps need it). So in the Crisp ItemGoals module (ws_crisp)
# DaysLeft stays Unsupported in release and is Checked beyond, as doc04 Table 7; the six *Memory goals (no Sub) stay Checked.
for beyond in (True, False):
    rc, gs = rows('ws_crisp.metta', beyond); md = 'beyond' if beyond else 'release'
    g = gs.get('WSC1 (CheckNow DaysLeft)', ('missing', ''))
    want = 'Checked' if beyond else 'Unsupported'
    report('ws_crisp.metta %s: Crisp (CheckNow DaysLeft) with Sub -> %s' % (md, want), rc == 0 and g[0] == want, g[1])
    if beyond:
        mem = ['WSC1 ' + g + 'Memory' for g in ('Reply', 'Nag', 'Triage', 'ReplyNag', 'AllGoals', 'ReplyTriage')]
        report('ws_crisp.metta beyond: the 6 Sub-free *Memory goals stay Checked', all(gs.get(k, ('missing',))[0] == 'Checked' for k in mem), str([(k, gs.get(k, ('missing',))[0]) for k in mem]))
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
# v2 review 1 F2: the ordered NatArith failure value under Profile Graded (wg_fail). GFP = positive divisor control (Checked);
# GZQ/GZR/GNQ = Quot by 0, Rem by 0, Quot by -2: Unsupported naming (Failed NonPositiveDivisor) (engine limit: no carrier holds it),
# never Checked/Refuted/InvalidInput. Release: all Unsupported (NatArith beyond-only).
FV = ['GZQ (CheckNow R)', 'GZR (CheckNow R)', 'GNQ (CheckNow R)']
rc, got = rows('wg_fail.metta', True)
g = got.get('GFP (CheckNow R)', ('missing', ''))
report('wg_fail.metta beyond: Graded (Quot 5 2) = 2 -> Checked', rc == 0 and g[0] == 'Checked', g[1][:300])
for k in FV:
    g = got.get(k, ('missing', ''))
    report('wg_fail.metta beyond: Graded %s -> Unsupported naming (Failed NonPositiveDivisor)' % k.split()[0],
           rc == 0 and g[0] == 'Unsupported' and 'tagged failure value (Failed NonPositiveDivisor)' in g[1], g[1][:300])
rc, got = rows('wg_fail.metta', False)
report('wg_fail.metta release: every row Unsupported', rc == 0 and len(got) == 4 and all(v[0] == 'Unsupported' for v in got.values()), str(got)[:300])
print('wx_graded: %s (%d failures)' % ('PASS' if not fails else 'FAIL', fails))
sys.exit(1 if fails else 0)

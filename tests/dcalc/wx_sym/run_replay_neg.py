#!/usr/bin/env python3
"""t-2026-12-16-mettadinc-wx-sym: the independent replay (replay.py -> replay_sym_wx.py) must reject corrupted
WX-SYM answers.  Runs dcalc on ex2 once, then for each case changes one field of one result line and replays
that line alone: the control (all 15 unchanged lines) must replay as 14 replayed, 1 not Checked/Refuted, 0 failed, every corrupted line must fail.
Needs the proof backend (DCALC_CADICAL, DCALC_CAKE_LPR) so the new rows are Checked; exit 1 on any FAIL."""
import os, re, sys, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
DC = os.environ.get('DCALC_FAMILIES_DC') or os.path.join(ROOT, 'build', 'dcalc', 'dcalc')
EX2 = os.path.join(ROOT, 'docs', 'e0', 'docs', '03_four_worked_examples', 'validation_bundles', 'ex2_access_policy', 'access_policy.metta')
OUT = os.path.join(ROOT, 'build', 'wx_sym_replay_neg'); os.makedirs(OUT, exist_ok=True)
# (case, request head of the line, pattern, replacement): the first match on that line is replaced
CASES = [
    ('cone_classes',     'BobQuotient',               r'\(Classes 114250\)', '(Classes 114251)'),
    ('cone_rounds',      'BobLiveQuotient',           r'\(Rounds 8\)', '(Rounds 7)'),
    ('cone_reach_count', 'BobLiveQuotient',           r'\(ReachableConeConfigurations 1528\)', '(ReachableConeConfigurations 1527)'),
    ('cone_bits',        'BobQuotient',               r'34 39\) \(ActingActions', '34 38) (ActingActions'),
    ('readoff_reads',    'WholeInterface',            r'\(Reads Plain\)', '(Reads Negated)'),
    ('readoff_classes',  'WholeInterface',            r'\(Classes 1099511627776\)', '(Classes 1099511627775)'),
    ('readoff_no_proof', 'LiveInterface',             r'\(Proof \(Solver', '(Xroof (Solver'),
    ('update_pair',      '(InduceExact BobOnly)',     r'\(Pair 0 512\)', '(Pair 0 256)'),
    ('behavioral_pair',  '(Defects BobOnly)',         r'\(Pair 131072 131584\)', '(Pair 131072 131073)'),
    ('defect_zeroed',    '(Defects BobOnly)',         r'\(Update \(Interval 1 1\)\)', '(Update (Interval 0 0))'),
    ('proj_bits',        'BobSlice',                  r'34 39\) \(Obligations', '34 38) (Obligations'),
    ('proj_states',      'BobSlice',                  r'\(States 131072\)', '(States 131073)'),
    ('proj_no_proof',    'BobSlice',                  r'\(Proof \(Solver', '(Xroof (Solver'),
    ('now_pair_equal',   '(CheckNow AssignmentsOnly)', r'\(Pair 0 32\)', '(Pair 0 0)'),
]
def replay(lines, tag):
    f = os.path.join(OUT, tag + '.out'); open(f, 'w').write(''.join(lines))
    r = subprocess.run([sys.executable, os.path.join(ROOT, 'tests', 'dcalc', 'replay.py'), EX2, f], capture_output=True, text=True, timeout=600)
    return r.returncode, (r.stdout.strip().splitlines() or [''])
need_bk = bool(os.environ.get('DCALC_CADICAL')) and bool(os.environ.get('DCALC_CAKE_LPR'))
if not need_bk: print('FAIL  proof backend not configured (DCALC_CADICAL, DCALC_CAKE_LPR)'); print('run_replay_neg: FAIL'); sys.exit(1)
out = subprocess.run([DC, EX2], capture_output=True, text=True, timeout=600).stdout
lines = [l + '\n' for l in out.splitlines() if ' => ' in l]
rows = {l.split(' => ', 1)[0]: l for l in lines if l.startswith('AccessPolicyFixed ')}   # key: module and request
CASES = [(n, 'AccessPolicyFixed ' + r, p, x) for n, r, p, x in CASES]
bad = 0
rc, msg = replay(lines, 'control')
ok = rc == 0 and len(lines) == 15 and msg[-1] == 'replay: 14 replayed, 1 not Checked/Refuted, 0 failed' and all(c[1] in rows for c in CASES)
print('%s  control: %s' % ('PASS' if ok else 'FAIL', msg[-1])); bad += not ok
for name, req, pat, rep in CASES:
    line = rows.get(req, ''); n = len(re.findall(pat, line))
    if n < 1: print("FAIL  %s: pattern not found on %s" % (name, req)); bad += 1; continue
    rc, msg = replay([re.sub(pat, rep, line, count=1)], name)
    ok = rc == 1 and any(m.startswith('REPLAY FAIL') for m in msg)
    print('%s  %s: %s' % ('PASS' if ok else 'FAIL', name, (msg[0] if ok else msg[-1])[:160])); bad += not ok
print('run_replay_neg: %s (%d cases)' % ('FAIL' if bad else 'PASS', len(CASES) + 1)); sys.exit(1 if bad else 0)

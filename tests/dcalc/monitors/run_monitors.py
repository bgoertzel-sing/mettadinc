#!/usr/bin/env python3
"""Monitors gates (t-2026-11-27-mettadinc-monitors): exact CheckMonitor / Detect answers from dcalc
against hand-checked rationals (fixtures) and against the claims of the documents on their pinned streams
(doc04 StaleMonitor, doc05 LiveReceipts, doc06 WMTMReceipts). Any other answer than the exact one FAILs."""
import os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
DCALC = os.environ.get('DCALC', os.path.join(ROOT, 'build', 'dcalc', 'dcalc'))
fails = 0
def report(name, ok, detail=''):
    global fails
    print('%s %s%s' % ('PASS' if ok else 'FAIL', name, '' if ok else '  -- %r' % (str(detail)[:300],)))
    fails += 0 if ok else 1
def run(path, beyond=True, cwd=None):
    p = subprocess.run([DCALC] + (['--beyond-release'] if beyond else []) + [os.path.basename(path)],
                       capture_output=True, text=True, timeout=300, cwd=cwd or os.path.dirname(path))
    return p.returncode, [l for l in p.stdout.splitlines() if ' => (Result ' in l]
def has(line, *frags):
    return all(f in line for f in frags)
FIX = os.path.join(HERE, 'fixtures')
# ---- fixtures: hand-checked exact answers.  Up: Bernoulli 1/4 vs 1/2, factors 2 (x=1) and 2/3 (x=0);
# chi2 = (1/2)^2/(1/4) + (1/2)^2/(3/4) - 1 = 1/3.
WANT = [
 ('CheckMonitor Up',      ['(Status Checked)', '(Valid True)', '(Blind False)', '(ChiSquare (Table (Row one (Rat 1 3))))', '(NullMean (Table (Row one 1)))']),
 ('CheckMonitor Same',    ['(Status Checked)', '(Blind True)', '(ChiSquare (Table (Row one 0)))']),
 ('CheckMonitor Direct',  ['(Status Checked)', '(Blind False)', '(ChiSquare (Table (Row one (Rat 1 3))))']),
 ('Detect Up fires on Hot (2^4 >= 10)', ['(Status Estimated)', '(Fired Up) (Step 4) (Observations 4) (EValue 16) (Threshold 10)', '(Estimand "whether stream Hot follows the null law of monitor Up (Union', '(Ground Statistical)']),
 ('Detect Up never fires on Cold', ['(Status Estimated)', '(Fired None) (Step None) (Observations 6) (EValue (Rat 64 243)) (Largest 2) (LargestAt 1) (Threshold 10)']),
 ('Detect Up Same, Union k/Level = 20', ['(Status Estimated)', '(Fired Up) (Step 5) (Observations 5) (EValue 32) (Threshold 20)', '(Combine Union)']),
 ('Detect Up Same, Mixture (32+1)/2 >= 10', ['(Status Estimated)', '(Fired Mixture) (Step 5) (Observations 5) (EValue (Rat 33 2)) (Threshold 10)', '(Estimand "whether stream Hot follows the null laws of monitors Up, Same (Mixture', '(Combine Mixture)']),
 # wx-mon Do4: ShiryaevRoberts is executed in beyond mode (doc06 wx_registry_patch); it needs Combine Mixture + MeanTimeToFalseAlarm
 ('Detect Scheme ShiryaevRoberts without Mixture/MeanTimeToFalseAlarm', ['(Status InvalidInput)', 'ShiryaevRoberts needs Combine Mixture and MeanTimeToFalseAlarm']),
 ('Detect Level 0',       ['(Status InvalidInput)', 'Level must be a rational in (0,1)']),
 # monitors-followups item 2: Union, no firing: EValue is the e-value of the monitor largest at the end
 # (Same at 1, Up at 64/243), not the first monitor's
 ('Detect Up Same on Cold, Union, none fires: EValue of the largest-at-end monitor', ['(Status Estimated)', '(Fired None) (Step None) (Observations 6) (EValue 1) (Largest 2) (LargestAt 1) (Threshold 20)', '(Estimand "whether stream Cold follows the null laws of monitors Up, Same (Union']),
]
rc, out = run(os.path.join(FIX, 'mon_values.metta'))
report('values: dcalc exit 0, %d requests' % len(WANT), rc == 0 and len(out) == len(WANT), (rc, len(out)))
for i, (nm, frags) in enumerate(WANT):
    got = out[i] if i < len(out) else ''
    report('values: ' + nm, has(got, *frags), got)
# monitors-followups item 3: a two-element context carrier with an If-bodied law; CheckMonitor's per-context
# loop runs once per context (Contexts 2, one ChiSquare row per context, different values)
rc, out = run(os.path.join(FIX, 'mon_ctx.metta'))
report('context: CheckMonitor Split runs both contexts', len(out) == 2 and has(out[0], '(Status Checked)', '(Blind False)', '(ChiSquare (Table (Row a (Rat 1 3)) (Row b 0)))', '(NullMean (Table (Row a 1) (Row b 1)))', '(Contexts 2)'), out[:1])
report('context: CheckMonitor Flat is blind in both contexts', len(out) == 2 and has(out[1], '(Status Checked)', '(Blind True)', '(ChiSquare (Table (Row a 0) (Row b 0)))', '(Contexts 2)'), out[1:2])
rc, out = run(os.path.join(FIX, 'mon_unsup.metta'))
# wx-mon Do1: a Body-map call on constants inside a monitor law is evaluated in beyond mode; Callmap's laws reduce
# to Bernoulli 1/4 vs 1/2, i.e. the same as Up (chi2 1/3; on Hot 2^4 = 16 >= 10 at step 4)
report('callmap: CheckMonitor Callmap evaluates the map call (= Up)', len(out) == 2 and has(out[0], '(Status Checked)', '(Valid True)', '(Blind False)', '(ChiSquare (Table (Row one (Rat 1 3))))'), out[:1])
report('callmap: Detect Callmap fires on Hot (= Up)', len(out) == 2 and has(out[1], '(Status Estimated)', '(Fired Callmap) (Step 4) (Observations 4) (EValue 16) (Threshold 10)'), out[1:2])
rc, out = run(os.path.join(FIX, 'mon_neg.metta'))
report('negative: undeclared Context carrier is InvalidInput', len(out) == 1 and has(out[0], '(Status InvalidInput)', 'undeclared name Missing'), out)
# t-2026-12-02-mettadinc-wx-mon: imported and Product contexts, a non-finite context, Shiryaev-Roberts (doc06 s5.4).
# SR on Hot: Up factor 2, Same factor 1, R_0 = 0, R_n = (1 + R_{n-1}) L_n; mean R = 3/2, 4, 17/2, 17, 67/2.
WX = [
 ('CheckMonitor Imp: imported context Two runs both contexts', ['(Status Checked)', '(Blind False)', '(ChiSquare (Table (Row a (Rat 1 3)) (Row b 0)))', '(NullMean (Table (Row a 1) (Row b 1)))', '(Contexts 2)']),
 ('CheckMonitor Prod: Product context Two x Side has 4 contexts', ['(Status Checked)', '(ChiSquare (Table (Row (Tuple a u) (Rat 1 3)) (Row (Tuple a v) (Rat 1 3)) (Row (Tuple b u) (Rat 1 3)) (Row (Tuple b v) (Rat 1 3))))', '(Contexts 4)']),
 ('CheckMonitor Inf: non-finite context is refused', ['(Status Unsupported)', 'the context carrier Many is not an enumerated carrier']),
 ('Detect SR MeanTimeToFalseAlarm 17 fires at step 4 (mean R = 17 >= 17)', ['(Status Estimated)', '(Fired Mixture) (Step 4)', '(Statistic 17)', '(Threshold 17)']),
 ('Detect SR MeanTimeToFalseAlarm 18 fires at step 5 (no reset: 67/2)', ['(Status Estimated)', '(Fired Mixture) (Step 5)', '(Statistic (Rat 67 2))', '(Threshold 18)']),
 ('Detect SR without Combine Mixture is InvalidInput', ['(Status InvalidInput)', 'ShiryaevRoberts needs Combine Mixture and MeanTimeToFalseAlarm']),
 ('Detect SR MeanTimeToFalseAlarm 0 is InvalidInput', ['(Status InvalidInput)', 'MeanTimeToFalseAlarm must be a positive natural number']),
 ('CheckMonitor ImpInf: imported non-finite context is refused with a precise reason (review 1 F2)', ['(Status Unsupported)', 'the imported context carrier Big is not an enumerated carrier']),
 ('Detect Scheme Page is refused at admission (registry enum Ville|ShiryaevRoberts)', ['(Status InvalidInput)', 'Detect Scheme: expected one of Ville|ShiryaevRoberts, found Page']),
]
rc, out = run(os.path.join(FIX, 'mon_wx.metta'))
report('wx-mon: dcalc exit 0, %d requests' % len(WX), rc == 0 and len(out) == len(WX), (rc, len(out)))
for i, (nm, frags) in enumerate(WX):
    got = out[i] if i < len(out) else ''
    report('wx-mon: ' + nm, has(got, *frags), got)
rc, out = run(os.path.join(FIX, 'mon_wx.metta'), beyond=False)
report('wx-mon release: every request Unsupported except Scheme Page (admission InvalidInput)', len(out) == len(WX) and all('(Status Unsupported)' in l for l in out[:-1]) and '(Status InvalidInput)' in out[-1], out[-1:])
# wx-mon Do4: Shiryaev-Roberts (doc06 wx_registry_patch, ls_eval.detect): R_0 = 0, R_n = (1 + R_{n-1}) L_n, Mixture
# averages the monitors' R, alarm when the average >= MeanTimeToFalseAlarm.  Up on Hot: L = 2, R = 2, 6, 14, 30;
# Up on Cold: L = 2 then 2/3, R stays 2; Up Same on Hot: Same has L = 1, R = 1, 2, 3, 4, average 3/2, 4, 17/2, 17.
rc, out = run(os.path.join(FIX, 'mon_sr.metta'))
SR = [
 ('SR Up on Hot, MTTFA 14 fires at 3 (R = 2, 6, 14)', ['(Status Estimated)', '(Fired Mixture) (Step 3) (Observations 3) (Statistic 14) (Threshold 14)', '(Scheme ShiryaevRoberts) (MeanTimeToFalseAlarm 14)']),
 ('SR Up on Hot, MTTFA 15 fires at 4 (R = 30)', ['(Status Estimated)', '(Fired Mixture) (Step 4) (Observations 4) (Statistic 30) (Threshold 15)']),
 ('SR Up on Cold never fires (R stays 2)', ['(Status Estimated)', '(Fired None) (Step None) (Observations 6) (Statistic 2)', '(Largest 2)', '(Threshold 14)']),
 ('SR Up Same on Hot, Mixture average 17 at 4', ['(Status Estimated)', '(Fired Mixture) (Step 4) (Observations 4) (Statistic 17) (Threshold 10)']),
 ('SR with Combine Union is InvalidInput', ['(Status InvalidInput)', 'ShiryaevRoberts needs Combine Mixture and MeanTimeToFalseAlarm']),
 ('SR with MeanTimeToFalseAlarm 0 is InvalidInput', ['(Status InvalidInput)', 'MeanTimeToFalseAlarm must be a positive natural number']),
 ('SR with MeanTimeToFalseAlarm (Rat 1 2) is InvalidInput', ['(Status InvalidInput)', 'expected a natural number']),
 # wx-mon review 1 F3/F4
 ('Ville with MeanTimeToFalseAlarm is InvalidInput in beyond mode', ['(Status InvalidInput)', 'MeanTimeToFalseAlarm is a field of Scheme ShiryaevRoberts']),
 ('SR with a 20-digit MeanTimeToFalseAlarm is refused, not saturated', ['(Status InvalidInput)', 'MeanTimeToFalseAlarm 99999999999999999999 is too large']),
]
report('sr: dcalc exit 0, %d requests' % len(SR), rc == 0 and len(out) == len(SR), (rc, len(out)))
for i, (nm, frags) in enumerate(SR):
    got = out[i] if i < len(out) else ''
    report('sr: ' + nm, has(got, *frags), got)
# wx-mon Do2/Do3: a Product context P = A x B of Enum carriers (4 Tuple contexts), a Cases map on the Tuple
# context, and Detect reading the context from stream columns.  Pm: on (a, _) Bernoulli 1/4 vs 1/2 (chi2 1/3,
# factor 2 on x=1), on (b, _) 1/2 vs 1/2 (chi2 0, factor 1).  Ctx rows (a,x,1) (b,y,1) (a,y,1) (b,x,0) (a,x,1):
# E = 2, 2, 4, 4, 8.  A posted context outside A x B, and a Product with a non-Enum factor, are refused.
rc, out = run(os.path.join(FIX, 'mon_prod.metta'))
PROD = [
 ('product: CheckMonitor Pm over 4 Tuple contexts', ['(Status Checked)', '(Valid True)', '(Blind False)', '(ChiSquare (Table (Row (Tuple a x) (Rat 1 3)) (Row (Tuple a y) (Rat 1 3)) (Row (Tuple b x) 0) (Row (Tuple b y) 0)))', '(Contexts 4)']),
 ('product: Detect Pm on Ctx, Level 1/8 fires at 5 (E = 8)', ['(Status Estimated)', '(Fired Pm) (Step 5) (Observations 5) (EValue 8) (Threshold 8)']),
 ('product: Detect Pm on Ctx, Level 1/9 never fires', ['(Status Estimated)', '(Fired None) (Step None) (Observations 5) (EValue 8) (Largest 8)', '(Threshold 9)']),
 ('product: a posted context outside A x B is refused', ['(Status Unsupported)', 'row 2 of Stream Bad posts a context outside the contexts of Monitor Pm']),
 ('product: a Product with a non-Enum factor is refused', ['(Status Unsupported)', 'the context carrier Q is a Product with a factor that is not an (Enum ..) carrier']),
]
report('product: dcalc exit 0, %d requests' % len(PROD), rc == 0 and len(out) == len(PROD), (rc, len(out)))
for i, (nm, frags) in enumerate(PROD):
    got = out[i] if i < len(out) else ''
    report(nm, has(got, *frags), got)
# ---- release mode: Monitors stays outside the first release
rc, out = run(os.path.join(FIX, 'mon_values.metta'), beyond=False)
report('release: every request Unsupported (not admitted in release 1)', len(out) == len(WANT) and all('(Status Unsupported)' in l for l in out), out[:1])
# ---- documents on their pinned streams
D = os.path.join(ROOT, 'docs/e0/docs')
DOC = [
 ('04_omega_memory_goals_part1/validation_bundle/memory_goals.metta', [
   ('(CheckMonitor Stale)', ['(Status Checked)', '(Blind False)', '(ChiSquare (Table (Row one (Rat 9 19))))']),
   ('(On LiveSuggestions)', ['(Status Estimated)', '(Fired Stale) (Step 21) (Observations 21) (EValue (Rat %d %d)) (Threshold 100)' % (2**72, 19**15)]),
   ('(On QuietSuggestions)', ['(Status Estimated)', '(Fired None) (Step None) (Observations 400)', '(LargestAt 36) (Threshold 100)'])]),
 ('05_live_memory_part2/validation_bundle/live_memory.metta', [
   ('(CheckMonitor StaleFifth)', ['(Status Checked)', '(ChiSquare (Table (Row one (Rat 9 19))))']),
   ('(Detect StaleFifth (On TenPercent)', ['(Status Estimated)', '(Fired StaleFifth) (Step 27) (Observations 27) (EValue (Rat %d %d))' % (2**96, 19**21)]),
   ('(Combine Mixture))', ['(Status Estimated)', '(Fired Mixture) (Step 132) (Observations 132)', '(Threshold 100)'])]),
 ('06_wmtm_worked_example/validation_bundle/wmtm_example.metta', [
   ('(CheckMonitor MissTenth)', ['(Status Checked)', '(ChiSquare (Table (Row one (Rat 1 19))))']),
   ('(CheckMonitor MissFifth)', ['(Status Checked)', '(ChiSquare (Table (Row one (Rat 9 19))))']),
   ('(CheckMonitor MissTwoFifths)', ['(Status Checked)', '(ChiSquare (Table (Row one (Rat 49 19))))']),
   ('(Combine Mixture)) =>', ['(Status Estimated)', '(Fired None) (Step None) (Observations 916)', '(Largest (Rat 46 57)) (LargestAt 1) (Threshold 100)']),
   ('ShiryaevRoberts', ['(Status Estimated)', '(Fired Mixture) (Step 399)', '(Scheme ShiryaevRoberts) (MeanTimeToFalseAlarm 100000)'])]),
]
for rel, checks in DOC:
    rc, out = run(os.path.join(D, rel))
    for key, frags in checks:
        hits = [l for l in out if key in l and ('Detect' in l or 'CheckMonitor' in l)]
        report('doc %s %s' % (rel.split('/')[0][:2], key), len(hits) == 1 and has(hits[0], *frags), hits[:1] or 'no row')
print('run_monitors: %s' % ('PASS' if not fails else 'FAIL (%d)' % fails))
sys.exit(1 if fails else 0)

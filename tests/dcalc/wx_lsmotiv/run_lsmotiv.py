#!/usr/bin/env python3
"""T-LS-MOTIVATION (worked examples step 21): gates for the symbolic CheckBlockPartition and the graded
CheckImplementation over real states (docs/LS_MOTIVATION.md).
  canary:   fixtures/lm_canary.metta, hand-derived answers under our own names, both modes; Refuted witnesses replayed.
  release:  fixtures/lm_release.metta reaches the Families For refusal in release mode and keeps it.
  docs:     doc05 rows ls 26-30: beyond mode equals the document's expected answer, Refuted witnesses replayed by Ben's
            ls_eval.py (not dcalc); release mode equals the committed release table.
  fm2:      fm2_diff.c, the second elimination routine against step 15's on random systems.
  names:    the new C files hold no document declaration name as a string.
DCALC_LM_DC overrides the binary and DCALC_LM_ROOT the tree read by names (run_lsmotiv_mutants.py)."""
import csv, os, re, subprocess, sys
from fractions import Fraction as Q
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
DC = os.environ.get('DCALC_LM_DC') or os.path.join(ROOT, 'build', 'dcalc', 'dcalc'); AROOT = os.environ.get('DCALC_LM_ROOT') or ROOT
FX = os.path.join(HERE, 'fixtures'); E2E = os.path.join(ROOT, 'tests', 'dcalc', 'examples_e2e')
BUNDLE = os.path.join(ROOT, 'docs', 'e0', 'docs', '05_live_memory_part2', 'validation_bundle')
sys.path.insert(0, HERE)
import replay   # noqa: E402
fails = 0
def report(name, ok, det=''):
    global fails
    print('%s  %s%s' % ('PASS' if ok else 'FAIL', name, '' if ok else '  :: %s' % (det,)))
    if not ok: fails += 1
def run(args, cwd):
    p = subprocess.run([DC] + args, cwd=cwd, capture_output=True, text=True, timeout=1200)
    return p.returncode, [l for l in p.stdout.splitlines() if ' => (Result ' in l]
def status(l): m = re.search(r'\(Result \(Status (\w+)\)', l); return m.group(1) if m else None
def reason(l): m = re.search(r'\(Reason "((?:[^"\\]|\\.)*)"\)', l); return m.group(1) if m else ''
def obl(l, n): m = re.search(r'\("%s" (\w+)\)' % re.escape(n), l); return m.group(1) if m else None
def COND(l): return '(TrustedBackend dcalc-lra' in l and '(Replayed False)' in l

# ---------- canary: (request, status, extra check) ----------
CAN = os.path.join(FX, 'lm_canary.metta')
BP = lambda p, m, k=None: 'CheckBlockPartition %s (Of %s)%s' % (p, m, '' if k is None else ' (Budget (Unrollings %d))' % k)
CI = lambda n, L, e: 'CheckImplementation %s (Grade %s %s)' % (n, L, e)
CANARY = [
    (BP('MixLow', 'WMix'), 'Conditional', lambda l: obl(l, 'step mix') == 'Unsat'),
    (BP('SpillLow', 'WSpill'), 'Unknown', lambda l: obl(l, 'step spill') == 'Sat' and Q(re.search(r'\("\$k" ([\d/]+)\)', l).group(1)) > Q(9999, 10000)),
    (BP('SpillLow', 'WSpill', 3), 'Unsupported', lambda l: 'at most 64 values' in reason(l)),
    (BP('HopLow', 'WHop', 4), 'Refuted', lambda l: 'run of 4 actions' in reason(l)),
    (BP('HopLow', 'WHop', 3), 'Unknown', lambda l: '(Search (Unrollings 3)' in l and '(Complete False)' in l),
    (BP('HopWeak', 'WHop'), 'Unknown', lambda l: obl(l, 'step hop') == 'Sat' and obl(l, 'stable hop Low') == 'Unsat'),
    (BP('TrapLow', 'WTrap', 5), 'Unknown', lambda l: '(Complete True)' in l),
    (BP('JumpLow', 'WJump'), 'Unknown', lambda l: obl(l, 'init') == 'False' and obl(l, 'step jump') == 'Unsat'),
    (BP('JumpLow', 'WJump', 1), 'Refuted', lambda l: 'run of 1 actions' in reason(l)),
    (BP('MixOdd', 'WMix'), 'Refuted', lambda l: '(Representative 6)' in l),
    (CI('Tent', 1, '(Rat 1 2)'), 'Conditional', None),
    (CI('Tent', 1, '(Rat 499999 1000000)'), 'Refuted', None),
    (CI('Twice', 2, 0), 'Conditional', None),
    (CI('Twice', '(Rat 3 2)', 0), 'Refuted', None),
    (CI('Square', 1, '(Rat 1 4)'), 'Unsupported', lambda l: 'nonlinear' in reason(l)),
    (CI('TwiceSame', 0, 0), 'Conditional', None),
    # each fails one obligation only: every other one is Unsat
    (BP('Fine', 'WFine'), 'Unknown', lambda l: obl(l, 'constant fine Low') == 'Sat' and l.count('" Sat)') == 1),
    (BP('Twin', 'WMix'), 'Unknown', lambda l: obl(l, 'disjoint One Two') == 'Sat' and l.count('" Sat)') == 1),
    (BP('Split', 'WMix'), 'Unknown', lambda l: obl(l, 'stable mix Lo') == 'Sat' and l.count('" Sat)') == 1),
    (BP('Hole', 'WStay'), 'Unknown', lambda l: obl(l, 'coverage') == 'Sat' and l.count('" Sat)') == 1)]
def rat(t): m = re.fullmatch(r'\(Rat (\d+) (\d+)\)', t); return Q(int(m.group(1)), int(m.group(2))) if m else Q(t)
def replay_line(paths, l):
    mod, rq = re.match(r'(\S+) \((.*)\) => \(Result', l).groups()
    m = re.fullmatch(r'CheckBlockPartition (\S+) \(Of (\S+)\)(?: \(Budget \(Unrollings (\d+)\)\))?', rq)
    if m: return replay.replay_run(paths, mod, m.group(1), m.group(2), int(m.group(3)), l)
    m = re.fullmatch(r'CheckImplementation (\S+) \(Grade (\([^)]*\)|\S+) (\([^)]*\)|\S+)\)', rq)
    return replay.replay_pair(paths, mod, m.group(1), rat(m.group(2)), rat(m.group(3)), l)
rc, out = run(['--beyond-release', 'lm_canary.metta'], FX)
report('Canary (beyond): exit 0, %d results' % len(CANARY), rc == 0 and len(out) == len(CANARY), (rc, len(out)))
for (rq, st, f), l in zip(CANARY, out):
    ok = l.startswith('LmTank (%s) => ' % rq) and status(l) == st and (st != 'Conditional' or COND(l)) and (f is None or bool(status(l) == st and f(l)))
    report('Canary (beyond): %s -> %s' % (rq, st), ok, l[-300:])
    if rq.startswith('CheckBlockPartition MixOdd '):
        ok, det = replay.replay_rep([CAN], 'LmTank', 'MixOdd', l) if status(l) == 'Refuted' else (False, status(l))
        report('Canary (beyond): %s representative evaluated by ls_eval: outside its block' % rq, ok, det)
        # the replay itself must refuse: a printed value that is not the declared one, and a representative inside its block
        ok, det = replay.replay_rep([CAN], 'LmTank', 'MixOdd', l.replace('(Representative 6)', '(Representative 4)'))
        report('Canary: representative replay refuses a value that is not the declared one', not ok and 'declared' in str(det), det)
        ok, det = replay.replay_rep([CAN], 'LmTank', 'MixLow', l.replace('(Representative 6)', '(Representative 1)'))
        report('Canary: representative replay refuses a representative inside its block', not ok and 'is True' in str(det), det)
    elif st == 'Refuted':
        ok, det = replay_line([CAN], l) if status(l) == 'Refuted' else (False, status(l))
        report('Canary (beyond): %s witness replayed by ls_eval' % rq, ok, det)
rc, out = run(['lm_canary.metta'], FX)
report('Canary (release): %d results, all Unsupported (RationalArith outside the first release)' % len(CANARY),
       len(out) == len(CANARY) and all(status(l) == 'Unsupported' and reason(l) == 'library RationalArith is outside the first release' for l in out), out[:1])

# ---------- release reaches the For refusal ----------
FAM = 'Families: (For $v C) on a machine entry needs a symbol carrier C'
rc, out = run(['lm_release.metta'], FX)
report('Release fixture (release): both rows keep the Families For refusal', len(out) == 2 and all(status(l) == 'Unsupported' and reason(l) == FAM for l in out), [(status(l), reason(l)) for l in out])
rc, out = run(['--beyond-release', 'lm_release.metta'], FX)
report('Release fixture (beyond): Bool parameter Conditional, Int parameter Unsupported',
       len(out) == 2 and status(out[0]) == 'Conditional' and COND(out[0]) and status(out[1]) == 'Unsupported' and 'carrier type Int is outside' in reason(out[1]), [l[-300:] for l in out])

# ---------- doc05 rows ls 26-30 ----------
exp = {}
for r in csv.reader(open(os.path.join(E2E, 'doc_expected.tsv')), delimiter='\t'):
    if len(r) >= 3 and r[0] == 'ls' and r[1].isdigit(): exp[int(r[1])] = r[2]
FILES = ['live_memory.metta', 'memory_goals.metta']; PATHS = [os.path.join(BUNDLE, f) for f in FILES]
rc, out = run(['--beyond-release'] + FILES, BUNDLE)
for i in range(26, 31):
    l = out[i - 1] if len(out) >= i else ''; name = 'Docs ls %d (beyond)' % i
    report('%s: %s as the document, never Checked' % (name, exp.get(i)), status(l) == exp.get(i) and status(l) in ('Conditional', 'Refuted') and (status(l) != 'Conditional' or COND(l)), (status(l), reason(l)[:200]))
    if exp.get(i) == 'Refuted':
        ok, det = replay_line(PATHS, l) if status(l) == 'Refuted' else (False, status(l))
        report('%s: witness replayed by ls_eval' % name, ok, det)
# the document's own numbers, recomputed by ls_eval: the maximum 9/10 is attained, so <= and < differ at that grade
d = replay.pair_distance(PATHS, 'LiveMotivation', 'OrderSwapGoals', (Q(1), Q(2, 5), Q(1), Q(0), Q(0), Q(1)))
report('Docs: ls_eval gives output distance 9/10 at the document\'s maximal state (1, 2/5, 1, 0, 0, 1)', d == Q(9, 10), d)
rc, out = run(FILES, BUNDLE)
tab = list(csv.reader(open(os.path.join(E2E, 'out', 'ls_release.tsv')), delimiter='\t'))[1:]
report('Docs ls (release): every row equals the committed release table (%d rows)' % len(tab), len(out) == len(tab) and all(status(l) == t[2] for l, t in zip(out, tab)), len(out))

# ---------- the second elimination routine against step 15's, on random systems ----------
bd = os.path.join(os.path.dirname(DC), 'lsmotiv'); os.makedirs(bd, exist_ok=True); exe = os.path.join(bd, 'fm2_diff')
cc = subprocess.run([os.environ.get('CC', 'gcc'), '-std=c11', '-O1', '-w', '-I', os.path.join(AROOT, 'src', 'dcalc'), '-o', exe, os.path.join(HERE, 'fm2_diff.c'),
                     os.path.join(os.path.dirname(DC), 'libdcalc.a'), '-lm'], capture_output=True, text=True)
p = subprocess.run([exe, '20000'], capture_output=True, text=True) if cc.returncode == 0 else cc
report('fm2: same answer as step 15\'s fm on 20000 random systems, every model satisfies its system', p.returncode == 0 and 'fm2_diff: PASS' in p.stdout, (p.stdout + p.stderr)[-300:])

# ---------- names ----------
src = ''.join(open(os.path.join(AROOT, 'src', 'dcalc', f)).read() for f in ('ops_symbp.c', 'ops_symimpl.c', 'ops_lra.h'))
st = open(os.path.join(AROOT, 'src', 'dcalc', 'ops_stats.c')).read(); src += st[st.find('T-LS-MOTIVATION (beyond release only): the interface'):]
names = set(re.findall(r'^\s*\((?:Carrier|Map|Machine|BlockPartition|Implementation|Tolerance|Const|DC\.Module|Derive) ([A-Za-z][\w-]*)', open(PATHS[0]).read(), re.M))
hit = sorted(n for n in names if '"%s"' % n in src)
report('Names: the added code compares with no document declaration name (%d names)' % len(names), len(names) > 50 and not hit, hit)
print('wx_lsmotiv gates: %s (%d failed)' % ('PASS' if fails == 0 else 'FAIL', fails))
sys.exit(1 if fails else 0)

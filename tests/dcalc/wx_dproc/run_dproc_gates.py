#!/usr/bin/env python3
"""t-2026-12-17-mettadinc-wx-dproc-lawmap gates (T-DPROC + T-LAWMAP).  Runs build/dcalc/dcalc (or $DCALC):
  1. ex4 (doc03 sec. 6, market_maker.metta) beyond release: rows 1-21 have doc03 Table 19's status (doc_expected.tsv)
     and value, and every DecisionProcess answer replays through replay_dproc.py (Ben's metta_eval/mm/kantorovich);
     release: rows 1-21 refuse as at the start commit (release 1 unchanged, decision 2).
  2. fixtures/dproc_gates.metta: a 10^-12 near tie CheckOptimal must refute, a pullback along an arrow that breaks only
     on the last action must refute, hand-checked optima; replayed by replay_dproc.py.
  3. fixtures/lawmap_gates.metta: Families Switch and Tuple-pattern Cases calls inside Coin / Image / Indep law terms
     give the reference evaluator's law (metta_eval.py) beyond release; release refuses the profile.
  4. negative replay: corrupted ex4 answers must fail replay_dproc.py.
Prints PASS/FAIL per check; exit 1 on any FAIL."""
import os, re, subprocess, sys
from fractions import Fraction as F
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
DC = os.path.abspath(os.environ.get('DCALC', os.path.join(ROOT, 'build', 'dcalc', 'dcalc')))
B4 = os.path.join(ROOT, 'docs/e0/docs/03_four_worked_examples/validation_bundles/ex4_market_maker')
EX4 = os.path.join(B4, 'market_maker.metta')
RP = os.path.join(HERE, 'replay_dproc.py')
OUT = os.path.join(ROOT, 'build', 'wx_dproc'); os.makedirs(OUT, exist_ok=True)
fails = 0
def report(name, ok, detail=''):
    global fails
    print('%s  %s%s' % ('PASS' if ok else 'FAIL', name, '' if ok else '  -- %s' % str(detail)[:300])); fails += 0 if ok else 1
def run(path, beyond=True):
    p = subprocess.run([DC] + (['--beyond-release'] if beyond else []) + [path], capture_output=True, text=True, timeout=900, cwd=os.path.dirname(path))
    return p.returncode, [l for l in p.stdout.splitlines() if ' => ' in l]
def status(l): m = re.search(r'\(Status (\w+)\)', l); return m.group(1) if m else None
def replay(path, lines, tag):
    f = os.path.join(OUT, tag + '.out'); open(f, 'w').write(''.join(l + '\n' for l in lines))
    r = subprocess.run([sys.executable, RP, path, f], capture_output=True, text=True, timeout=900)
    return r.returncode, (r.stdout.strip().splitlines() or [''])

# ---- 1. ex4: doc03 Table 19 (mettadinc_worked_examples.tex l.2636-2674), rows 1-21 in module order
T19 = [('Checked', ['(Classes 3)']), ('Checked', ['(Kind Quotient)']), ('Checked', ['(Optimum (Rat 2513 352))']),
       ('Checked', ['(Optimum (Rat 2513 352))']), ('Checked', []), ('Checked', ['(Optimal True)']),
       ('Checked', ['(PolicyValue (Rat 2181 704))']),
       ('Refuted', ['(Pair -2 2)', '(Query (reward tight))', '(Values (Rat -3 16) (Rat 7 16))']),
       ('Refuted', ['(Pair -2 2)', '(Action tight)', '(Code 1)', '(Masses (Rat 1 4) (Rat 3 4))']),
       ('Checked', ['(BehavioralDefect (Rat 56601 73472))']),
       ('Refuted', ['(State 1)', '(PolicyAction lean (Rat 489418779 101884448))', '(BetterAction tight (Rat 503574367 101884448))']),   # lean 4.804, tight 4.943
       ('Checked', ['(Optimum (Rat 92970729 21404480))']), ('Checked', ['(Optimum (Rat 438585327 101884448))']),
       ('Checked', ['(Kind Quotient)']), ('Checked', ['(OptimalForSource True)']),   # the buyers' optimum: checked by replay_dproc
       ('Checked', ['(Equal True)', '(Compare Means)']),
       ('Refuted', ['(State -2)', '(Action tight)', '(RewardValue (Rat -1 4))', '(Masses (Rat 1 4) 0)']),
       ('Refuted', ['(Query (reward tight))', '(Values (Rat 1 8) (Rat -3 8))']),
       ('Checked', ['(Optimum (Rat 2181 704))']), ('Checked', ['(Optimum (Rat 401605 96926))']),
       ('Checked', ['(NetValue (Rat 165927 48463))'])]
doc = [l.rstrip('\n').split('\t') for l in open(os.path.join(ROOT, 'tests/dcalc/examples_e2e/doc_expected.tsv')) if l.startswith('ex4\t')]
doc = {int(r[1]): r[2] for r in doc}
rc, ex4 = run(EX4)
report('ex4 beyond: dcalc exit 0, at least 21 answers', rc == 0 and len(ex4) >= 21, (rc, len(ex4)))
for i, (st, frags) in enumerate(T19):
    l = ex4[i] if i < len(ex4) else ''
    miss = [f for f in frags if f not in l]
    report('ex4 row %d beyond: %s (doc_expected %s) with Table 19 values' % (i + 1, st, doc.get(i + 1)), status(l) == st == doc.get(i + 1) and not miss, (status(l), miss, l[:200]))
rc, msg = replay(EX4, ex4, 'ex4_beyond')
report('ex4 beyond: replay_dproc.py "replay_dproc: 21 replayed, %d not Checked/Refuted, 0 failed"' % (len(ex4) - 21),
       rc == 0 and msg[-1] == 'replay_dproc: 21 replayed, %d not Checked/Refuted, 0 failed' % (len(ex4) - 21), msg[-3:])
rc, ex4r = run(EX4, False)
START = 'Profile Dynamics Stochastic is outside the first release'   # the start commit's release reason for rows 1-21
report('ex4 release: rows 1-21 Unsupported with the start reason (release 1 unchanged)',
       rc == 0 and len(ex4r) >= 21 and all(status(l) == 'Unsupported' and START in l for l in ex4r[:21]), [l[:160] for l in ex4r[:21] if START not in l][:2])

# ---- 2. dproc_gates.metta
DG = os.path.join(HERE, 'fixtures', 'dproc_gates.metta')
WANT = [('(CheckOptimal Near (Policy lazy))', 'Refuted', ['(State 0)', '(PolicyAction stay 0)', '(BetterAction go (Rat 1 1000000000000))']),
        ('(CheckOptimal Near (Policy eager))', 'Checked', ['(Optimal True)']),
        ('(OptimizePolicy Near (Under At0))', 'Checked', ['(Optimum (Rat 1 500000000000))', '(Policy (0 go) (1 stay))']),
        ('(PullbackPolicy SameDot (Policy dot-policy))', 'Checked', ['(Policy (0 go) (1 go))', '(Values (0 4) (1 4))', '(OptimalForSource True)']),
        ('(PullbackPolicy OffDot (Policy dot-policy))', 'Refuted', ['(Witness (Reward) (State 1) (Action go) (Rewards 3 2))']),
        ('(CheckAbstractionMap OffDot)', 'Refuted', ['(Kind None)', '(State 1) (Action go)']),
        ('(InduceExact All)', 'Refuted', ['(Pair 0 1)', '(Query (reward go))', '(Values 2 3)']),
        ('(InduceExact FlatAll)', 'Checked', ['(Classes 1)']),
        ('(MeasureBehavioral All (Discount (Rat 1 2)))', 'Checked', ['(BehavioralDefect 1)', '(Pair 0 1)']),
        ('(MeasureBehavioral FlatAll (Discount (Rat 1 2)))', 'Unsupported', ['need (Values T) with T a OneMinusAbsoluteDifference tolerance']),
        ('(EvaluatePolicy Near (Policy eager) (Under At0))', 'Checked', ['(PolicyValue (Rat 1 500000000000))'])]
rc, dg = run(DG)
report('dproc_gates beyond: %d answers' % len(WANT), rc == 0 and len(dg) == len(WANT), (rc, len(dg)))
got = {l.split(' => ', 1)[0].split(' ', 1)[1]: l for l in dg}
for claim, st, frags in WANT:
    l = got.get(claim, ''); miss = [f for f in frags if f not in l]
    report('dproc_gates %s -> %s' % (claim, st), status(l) == st and not miss, (status(l), miss, l[:200]))
rc, msg = replay(DG, dg, 'dproc_gates')
report('dproc_gates: replay_dproc.py "replay_dproc: 10 replayed, 1 not Checked/Refuted, 0 failed"', rc == 0 and msg[-1] == 'replay_dproc: 10 replayed, 1 not Checked/Refuted, 0 failed', msg[-3:])
rc, dgr = run(DG, False)
report('dproc_gates release: every answer Unsupported (release 1 unchanged)', rc == 0 and len(dgr) == len(WANT) and all(status(l) == 'Unsupported' for l in dgr), [status(l) for l in dgr])

# ---- 3. lawmap_gates.metta: laws equal the reference evaluator's
sys.path.insert(0, B4)
from metta_eval import World   # noqa: E402  (Ben's reference evaluator)
def q(s):
    m = re.fullmatch(r'\(Rat (-?\d+) (\d+)\)', s.strip()); return F(int(m.group(1)), int(m.group(2))) if m else F(int(s))
LG = os.path.join(HERE, 'fixtures', 'lawmap_gates.metta'); W = World(LG)
rc, lg = run(LG)
MODS = ['SwCoin', 'SwImage', 'SwIndep', 'SwAny', 'BindCase', 'BindCoin']
report('lawmap_gates beyond: %d answers' % len(MODS), rc == 0 and len(lg) == len(MODS), (rc, len(lg)))
for i, mod in enumerate(MODS):
    l = lg[i] if i < len(lg) else ''
    m = re.search(r'\(Law ((?:\((?:\w+) (?:\(Rat -?\d+ \d+\)|-?\d+)\) ?)*)\) \(Mean ((?:\(Rat -?\d+ \d+\)|-?\d+))\)', l)
    law = {int(v): q(w) for v, w in re.findall(r'\((\w+) (\(Rat -?\d+ \d+\)|-?\d+)\)', m.group(1)) if q(w)} if m else None
    if mod == 'SwAny': ref = {0: F(1, 3), 2: F(2, 3)}   # by hand: metta_eval.py has no Any arm (Families doc [L] does)
    else: _, rl = W.lookup(mod, 'rl'); ref = {v: w for v, w in W.apply(mod, rl, [('A', 'K')]).items() if w}
    report('lawmap_gates %s beyond: Checked, law = reference evaluator (SwAny: by hand) %s' % (mod, ref), status(l) == 'Checked' and law == ref and q(m.group(2)) == sum(v * w for v, w in ref.items()), (status(l), law))
rc, lgr = run(LG, False)
report('lawmap_gates release: every answer Unsupported', rc == 0 and len(lgr) == len(MODS) and all(status(l) == 'Unsupported' for l in lgr), [status(l) for l in lgr])

# ---- 4. negative replay: a corrupted answer must fail replay_dproc.py
NEG = [('optimum',        2,  r'\(Optimum \(Rat 2513 352\)\)', '(Optimum (Rat 2514 352))'),
       ('policy_entry',   11, r'\(Policy \(-2 tight\)', '(Policy (-2 wide)'),
       ('checkopt_better', 10, r'\(BetterAction tight', '(BetterAction wide'),
       ('behav_distance', 9,  r'\(Distances \(Pair -2 -1 \(Rat (\d+) ', r'(Distances (Pair -2 -1 (Rat 1\1 '),
       ('equal_masses',   16, r'\(Masses \(Rat 1 4\) 0\)', '(Masses (Rat 1 4) (Rat 1 8))'),
       ('netvalue',       20, r'\(NetValue \(Rat 165927 48463\)\)', '(NetValue (Rat 165928 48463))'),
       ('induce_values',  7,  r'\(Values \(Rat -3 16\)', '(Values (Rat -1 16)'),
       ('pullback_policy', 14, r'\(Policy \(-2 tight\)', '(Policy (-2 lean)'),
       ('quotient_kind',  13, r'\(Kind Quotient\)', '(Kind Homomorphism)')]
for name, i, pat, rep in NEG:
    l = ex4[i] if i < len(ex4) else ''
    if not re.search(pat, l): report('neg %s: pattern found on ex4 row %d' % (name, i + 1), False, l[:200]); continue
    rc, msg = replay(EX4, [re.sub(pat, rep, l, count=1)], 'neg_' + name)
    report('neg %s: corrupted ex4 row %d fails replay_dproc.py' % (name, i + 1), rc == 1 and any(m.startswith('REPLAY FAIL') for m in msg), msg[-2:])
print('run_dproc_gates: %s' % ('PASS' if not fails else 'FAIL (%d)' % fails))
sys.exit(1 if fails else 0)

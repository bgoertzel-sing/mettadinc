#!/usr/bin/env python3
"""t-2026-12-19-mettadinc-wx-residue gates for (Refine .. (Until (Steps k))) (docs/UNTIL_STEPS.md), beyond release only.
  canary:  fixtures/until_canary.metta (6-state machine, hand-computed): P_k has min(k+2, 6) classes, stable after
           4 rounds; staged P_1 / P_3 are Refuted by InduceExact (Output ..) with the canonical witness; the stable
           partition is Checked as before; k negative, > 4096, a symbol, a fraction, missing, or a variable
           (until_canary_var.metta) is InvalidInput.  Release: every Until (Steps k) request is InvalidInput with
           the release reason, as at the start commit.
  oracle:  BeliefMemory (doc03 ex1) copied with extra Derives, beyond: P_1, P_2, P_3, P_6, P_7 class counts
           (3, 17, 68, 144, 206, 220, 225), the P_1/P_2/P_3 update witnesses of ex1_oracle.py
           (ex1_results.json "staged partition P_h"), and the weakness ledger by round (Under Uniform).
  docs:    ex1 beyond: Staged2 Checked with 68 classes, Staged2Machine Refuted ((0, 0), (0, 1)), pos, as doc03
           Table 8; every other ex1 row equals the committed beyond table.  ex1 release: every row equals the
           committed release table.
DCALC_UNTIL_DC overrides the build dir; DCALC_UNTIL_NODOCS=1 skips the docs section (run_until_mutants.py)."""
import csv, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'tools')); import dcalc_rescache   # runall-speed: shares the ex1 run between sections
BD = os.environ.get('DCALC_UNTIL_DC') or os.path.join(ROOT, 'build', 'dcalc')
DC = os.path.join(BD, 'dcalc')
FX = os.path.join(HERE, 'fixtures')
EX1 = os.path.join(ROOT, 'docs', 'e0', 'docs', '03_four_worked_examples', 'validation_bundles', 'ex1_belief_memory')
OUTDIR = os.path.join(ROOT, 'tests', 'dcalc', 'examples_e2e', 'out')
REL = 'Refine: field 2 is not (Preserve Encoding), (Until Stable) or (Under Law)'
BADK = 'Refine: (Until (Steps k)) needs k a literal integer from 0 to 4096'
ADM = 'Refine Until: expected AllFiniteWords or (Steps k)'
fails = 0
def report(name, ok, det=''):
    global fails
    print('%s  %s%s' % ('PASS' if ok else 'FAIL', name, '' if ok else '  :: %s' % (det,)))
    if not ok: fails += 1
def status(l): m = re.search(r'\(Result \(Status (\w+)\)', l); return m.group(1) if m else 'MISSING'
def reason(l): m = re.search(r'\(Reason "((?:[^"\\]|\\.)*)"\)', l); return m.group(1) if m else ''
def run(args, cwd):
    p = dcalc_rescache.run([DC] + args, cwd, 5400)
    rows = {}
    for l in p.stdout.splitlines():
        m = re.match(r'^(\S+) (.*?) => \(Result ', l)
        if m: rows[(m.group(1), m.group(2))] = l
    return p.returncode, rows
def classes(l): m = re.search(r'\(Classes (\d+)\)', l); return int(m.group(1)) if m else None
def hist(l): m = re.search(r'\(ClassesByRound ([\d ]+)\)', l); return [int(x) for x in m.group(1).split()] if m else None
def rounds(l): m = re.search(r'\(Rounds (\d+)\)', l); return int(m.group(1)) if m else None
TOK = r'(?:\([^()]*\)|[^()\s]+)'
def wit(l): m = re.search(r'\(UpdateWitness \(Pair (%s %s)\) \(Do (\S+?)\) \(Results (%s %s)\)\)' % (TOK, TOK, TOK, TOK), l); return m.groups() if m else None
def replayed(l): return '(Replayed True)' in l

# ---------------------------------------------------------------- canary
for mode, args in (('beyond', ['--beyond-release']), ('release', [])):
    rc, R = run(args + ['until_canary.metta'], FX)
    rc2, R2 = run(args + ['until_canary_var.metta'], FX)
    R.update(R2)
    g = lambda d, mod='StagedCanary': R.get((mod, d), '')
    tag = 'Canary (%s): ' % ('--beyond-release' if mode == 'beyond' else 'release')
    report(tag + 'dcalc exit 0 and 16 rows', rc == 0 and rc2 == 0 and len(R) == 16, (rc, rc2, len(R)))
    if mode == 'beyond':
        for d, c, r in (('S0', 2, 0), ('S1', 3, 1), ('S3', 5, 3), ('S4', 6, 4), ('S9', 6, 4)):
            l = g(d); want_h = [min(j + 2, 6) for j in range(r + 1)]
            report(tag + 'UC %s Checked, %d classes, %d rounds, replayed' % (d, c, r),
                   status(l) == 'Checked' and classes(l) == c and rounds(l) == r and hist(l) == want_h and replayed(l), (status(l), classes(l), rounds(l), hist(l)))
        report(tag + 'UC S1 partition {s0 s1 s2 s3} {s4} {s5}', '(Partition (Block s0 s1 s2 s3) (Block s4) (Block s5))' in g('S1'), g('S1')[:200])
        report(tag + 'UC S1Machine Refuted (s0, s3) step -> (s1, s4)', status(g('S1Machine')) == 'Refuted' and wit(g('S1Machine')) == ('s0 s3', 'step', 's1 s4'), wit(g('S1Machine')))
        report(tag + 'UC S3Machine Refuted (s0, s1) step -> (s1, s2)', status(g('S3Machine')) == 'Refuted' and wit(g('S3Machine')) == ('s0 s1', 'step', 's1 s2'), wit(g('S3Machine')))
        report(tag + 'UC S9Machine Checked, 6 states (P_9 is stable)', status(g('S9Machine')) == 'Checked' and '(States 6)' in g('S9Machine'), status(g('S9Machine')))
        for d, why in (('BadNeg', BADK), ('BadBig', BADK), ('BadSym', ADM), ('BadFrac', ADM), ('BadEmpty', ADM), ('BadVar', 'unbound variable $k')):
            l = g(d, 'Staged' + d if d != 'BadVar' else 'StagedCanaryVar')
            report(tag + 'UC %s InvalidInput (%s)' % (d, why[:40]), status(l) == 'InvalidInput' and why in reason(l), (status(l), reason(l)[-120:]))
    else:
        for d in ('S0', 'S1', 'S3', 'S4', 'S9'):
            report(tag + 'UC %s InvalidInput, release reason' % d, status(g(d)) == 'InvalidInput' and REL in reason(g(d)), (status(g(d)), reason(g(d))[-100:]))
        for d in ('BadNeg', 'BadBig'):
            l = g(d, 'Staged' + d)
            report(tag + 'UC %s InvalidInput, release reason' % d, status(l) == 'InvalidInput' and REL in reason(l), (status(l), reason(l)[-100:]))
        for d in ('S1Machine', 'S3Machine', 'S9Machine'):
            report(tag + 'UC %s not answered (Unsupported)' % d, status(g(d)) == 'Unsupported', status(g(d)))
    report(tag + 'UC Fixpoint Checked, 6 blocks (Until Stable unchanged)', status(g('Fixpoint')) == 'Checked' and g('Fixpoint').count('(Block ') >= 6, status(g('Fixpoint')))

# ---------------------------------------------------------------- oracle (ex1_oracle.py / ex1_results.json)
src = open(os.path.join(EX1, 'belief_memory.metta')).read()
mod = src.split(';; @excerpt belief-memory\n', 1)[1].split(';; @end', 1)[0].rstrip()
assert mod.endswith(')')
extra = ''.join('\n  (Derive OracleP%d (Refine StatusOnly (Preserve Encoding) (Until (Steps %d))))'
                '\n  (Derive OracleP%dMachine (InduceExact (Output OracleP%d Representation)))' % (h, h, h, h) for h in (0, 1, 2, 3, 6, 7))
extra += '\n  (Derive OracleP2Ledger (Refine StatusOnly (Preserve Encoding) (Until (Steps 2)) (Under Uniform)))'
fx = mod[:-1] + extra + ')\n' + ''.join('!(dc.run BeliefMemory OracleP%d)\n!(dc.run BeliefMemory OracleP%dMachine)\n' % (h, h) for h in (0, 1, 2, 3, 6, 7)) + '!(dc.run BeliefMemory OracleP2Ledger)\n'
fdir = os.path.join(BD, 'until_oracle'); os.makedirs(fdir, exist_ok=True)
open(os.path.join(fdir, 'until_oracle.metta'), 'w').write(fx)
rc, R = run(['--beyond-release', 'until_oracle.metta'], fdir)
g = lambda d: R.get(('BeliefMemory', d), '')
H = [3, 17, 68, 144, 206, 220, 225]   # ex1_results.json "floor-halve: decision refinement classes by round"
for h in (0, 1, 2, 3, 6, 7):
    l = g('OracleP%d' % h); r = min(h, 6)
    report('Oracle: ex1 P_%d Checked, %d classes, classes by round %s' % (h, H[r], H[:r + 1]),
           status(l) == 'Checked' and classes(l) == H[r] and hist(l) == H[:r + 1] and replayed(l), (status(l), classes(l), hist(l)))
W = {1: ('(Tuple 0 0) (Tuple 0 2)', 'pos'), 2: ('(Tuple 0 0) (Tuple 0 1)', 'pos'), 3: ('(Tuple 0 0) (Tuple 6 6)', 'pos')}   # ex1_results.json "staged partition P_h"
for h, (pair, act) in W.items():
    w = wit(g('OracleP%dMachine' % h))
    report('Oracle: ex1 P_%d machine Refuted, witness (%s) %s' % (h, pair, act), status(g('OracleP%dMachine' % h)) == 'Refuted' and w is not None and w[:2] == (pair, act), w)
report('Oracle: ex1 P_0 machine Refuted (StatusOnly update witness (0,0) (0,3) pos)', wit(g('OracleP0Machine')) is not None and wit(g('OracleP0Machine'))[:2] == ('(Tuple 0 0) (Tuple 0 3)', 'pos'), wit(g('OracleP0Machine')))
for h in (6, 7):
    report('Oracle: ex1 P_%d machine Checked, 225 states (the quotient)' % h, status(g('OracleP%dMachine' % h)) == 'Checked' and '(States 225)' in g('OracleP%dMachine' % h), status(g('OracleP%dMachine' % h)))
l = g('OracleP2Ledger')
report('Oracle: ex1 P_2 ledger Before 11931/32768 After 3953/32768', '(Before 11931/32768) (After 3953/32768)' in l, re.findall(r'\(Ledger .*?\)\)\)', l)[:1])

# ---------------------------------------------------------------- docs (ex1)
def table(f):
    with open(f) as fh: rows = list(csv.reader(fh, delimiter='\t'))[1:]
    return rows
for mode, args in (() if os.environ.get('DCALC_UNTIL_NODOCS') else (('beyond', ['--beyond-release']), ('release', []))):
    rc, R = run(args + ['belief_memory.metta'], EX1)
    T = table(os.path.join(FX, 'ex1_%s_start.tsv' % mode))   # the committed tables at the start commit 9db0c33
    rows = list(R.items())
    report('Docs ex1 (%s): exit 0, %d rows as the start table' % (mode, len(T)), rc == 0 and len(rows) == len(T), (rc, len(rows), len(T)))
    diff = []
    for i, (row, ((mn, rq), l)) in enumerate(zip(T, rows), 1):
        if (row[0], row[1]) != (mn, rq): diff.append((i, 'request', row[1], rq)); continue
        if (row[2], row[3]) != (status(l), reason(l)): diff.append((i, row[1], row[2], status(l)))
    if mode == 'beyond':
        l6, l7 = rows[5][1] if len(rows) > 6 else '', rows[6][1] if len(rows) > 6 else ''
        report('Docs ex1 6 (beyond): Staged2 Checked, 68 classes (doc03 Table 8)', 'Staged2 =>' in l6 and status(l6) == 'Checked' and classes(l6) == 68 and hist(l6) == [3, 17, 68], (status(l6), classes(l6)))
        report('Docs ex1 7 (beyond): Staged2Machine Refuted ((0, 0), (0, 1)), pos (doc03 Table 8)', 'Staged2Machine =>' in l7 and status(l7) == 'Refuted' and wit(l7) == ('(Tuple 0 0) (Tuple 0 1)', 'pos', '(Tuple 1 0) (Tuple 1 1)'), (status(l7), wit(l7)))
        for i, rq, n in ((20, 'FewestAtFifth', 225), (21, 'FewestAtHalf', 17)):   # doc03 Table 8 l.1086: '225 and 17 codes'
            l = rows[i - 1][1] if len(rows) >= i else ''; m = re.search(r'\(Codes (\d+)\)', l)
            report('Docs ex1 %d (beyond): %s Checked, %d codes (doc03 Table 8 l.1086)' % (i, rq, n), (rq + ' =>') in l and status(l) == 'Checked' and m is not None and int(m.group(1)) == n, (status(l), m and m.group(1)))
        # step 3 (plain imports, run_plainimport.py) also changes the rows of modules with a same-file Import and no
        # (Use Contracts|Transfers|Families): read from the source, not named here
        plain = set()
        for blk in src.split('(DC.Module ')[1:]:
            uses = ' '.join(re.findall(r'\(Use ([^)]*)\)', blk))
            if '(Import ' in blk and not re.search(r'\b(Contracts|Transfers|Families)\b', uses): plain.add(blk.split()[0])
        # t-2026-12-24-mettadinc-wx-ex1-forkunion-wide: these rows were Unsupported in the start table and are answered
        # now, as doc03 states; exactly these statuses.  27 is in a plain-import module, so 'other' alone would skip it
        now = {13: 'Checked', 27: 'Checked', 54: 'Refuted', 55: 'Checked'}
        # t-2026-12-29-mettadinc-ex1-fewest-codes: rows 20 FewestAtFifth and 21 FewestAtHalf were InvalidInput in the start
        # table ((Objective Codes) was not built) and answer Checked now, as doc03 Table 8 l.1086 'FewestAtFifth,
        # FewestAtHalf  Checked  225 and 17 codes'; exactly this status
        was = {i: 'Unsupported' for i in now}
        now.update({20: 'Checked', 21: 'Checked'}); was.update({20: 'InvalidInput', 21: 'InvalidInput'})
        got = {d[0]: tuple(d[2:]) for d in diff if d[0] in now}
        other = [d for d in diff if d[0] not in (6, 7) and d[0] not in now and rows[d[0] - 1][0][0] not in plain]
        report('Docs ex1 (beyond): rows 6 and 7 differ from the start table; 13, 27, 55 Unsupported -> Checked, 54 Unsupported -> Refuted; 20, 21 InvalidInput -> Checked; any other changed row is in a plain-import module (%s)' % ' '.join(sorted(plain)),
               [d[0] for d in diff if d[0] in (6, 7)] == [6, 7] and got == {i: (was[i], st) for i, st in now.items()} and not other, (got, other[:6], diff[:3]))
    else:
        report('Docs ex1 (release): every row equals the start table', not diff, diff[:6])
print('wx-residue until gates: %s (%d failed)' % ('PASS' if not fails else 'FAIL', fails))
sys.exit(1 if fails else 0)

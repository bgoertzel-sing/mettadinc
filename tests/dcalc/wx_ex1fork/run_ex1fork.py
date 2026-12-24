#!/usr/bin/env python3
"""t-2026-12-24-mettadinc-wx-ex1-forkunion-wide Do 4: fork-union gate.
1. canary (fixtures/fork_canary.metta, names not doc03's): expected status, audited pairs and witness are recomputed here by a
   separate model over Python integers; two branches swapped, either branch dropped, carriers at and just past each bound.
2. release mode: every canary request is Unsupported.
3. doc03 ex1 rows 54 and 55 (belief_memory.metta, ReceiptLedger only): status equal to doc_expected.tsv; 54's witness and gap
   recomputed here with exact fractions.
usage: run_ex1fork.py [DCALC]"""
import csv, os, re, subprocess, sys, tempfile
from fractions import Fraction as F
from itertools import product
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
DC = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(ROOT, 'build', 'dcalc', 'dcalc')
RELWHY = 'is outside the first release'   # the reason the release library check gives
bad = 0
def say(ok, what):
    global bad
    print('%-4s %s' % ('ok' if ok else 'FAIL', what), flush=True); bad += not ok
def run(flags, path):
    r = subprocess.run([DC] + flags + [path], capture_output=True, text=True, timeout=900)
    return r.returncode, [l for l in r.stdout.splitlines() if ' => ' in l]
def run_text(flags, text):
    with tempfile.NamedTemporaryFile('w', suffix='.metta', delete=False) as f: f.write(text)
    try: return run(flags, f.name)
    finally: os.unlink(f.name)
def field(rx, l):
    m = re.search(rx, l); return m.group(1) if m else None
def tup(t): return '(Tuple %s)' % ' '.join('#b' + format(x, '06b') for x in t)
R = range(64); cube = list(product(R, R, R))
hist = [t for t in cube if t[0] & t[1] == t[0] and t[0] & t[2] == t[0]]
def expect(car, actual, ideal):
    """Discrete input distance, Grade (1, 0): only equal inputs bind, so a violation is a diagonal pair."""
    for t in car:
        if actual(t) != ideal(t): return 'Refuted', None, tup(t)
    return 'Checked', str(len(car) ** 2), None
one, two, both = (lambda t: t[1]), (lambda t: t[2]), (lambda t: t[1] | t[2])
CANARY = [('Swap', expect(hist, both, both)), ('DropRight', expect(hist, one, both)), ('DropLeft', expect(hist, two, both)),
          ('LeftRight', expect(hist, two, one)),
          ('FlatOk', expect([t for t in cube if t[2] == 0], one, both)),
          ('PlusBad', expect([t for t in cube if t[2] == 0 or t == (0, 0, 1)], one, both)),
          ('AtBad', expect([t for t in cube if t[2] < 4], one, both)),
          ('Past', ('Unsupported', None, None)), ('OverP', ('Unsupported', None, None))]
fx = os.path.join(HERE, 'fixtures', 'fork_canary.metta')
rc, lines = run(['--beyond-release'], fx)
say(rc == 0 and len(lines) == len(CANARY), 'canary rc=%d lines=%d' % (rc, len(lines)))
for (name, (st, ap, wit)), l in zip(CANARY, lines):
    got = field(r'\(Result \(Status (\w+)\)', l), field(r'\(AuditedPairs (\d+)\)', l), field(r'\(Audited (\(Tuple [^()]*\))\)', l)
    ref = field(r'\(Reference (\(Tuple [^()]*\))\)', l)
    say('CheckImplementation %s ' % name in l and got == (st, ap, wit) and ref == wit, 'canary %s %s pairs=%s witness=%s' % ((name,) + got))
rc, lines = run([], fx)
say(rc == 0 and len(lines) == len(CANARY) and all('(Status Unsupported)' in l and RELWHY in l for l in lines), 'release: canary all Unsupported, ' + RELWHY)
# small carriers, expected answers by brute force over all pairs; f = f^ in Same*, so every violation there is off the diagonal
def small(name, dist, f, g): return '''(DC.Module %s
  (Profile Graded)
  (Use Contracts)
  (Carrier X (Of Nat) (Enum 0 1 2 3))
  (Map act (From X) (To X) (Table %s))
  (Map ide (From X) (To X) (Table %s))
  (Tolerance In (On X) (%s))
  (Tolerance Out (On X) (Discrete))
  (Implementation I (Ideal ide) (Actual act) (Audit X) (InputDistance In) (OutputDistance Out)))
''' % (name, ' '.join('(%d %d)' % p for p in enumerate(f)), ' '.join('(%d %d)' % p for p in enumerate(g)), dist)
SMALL = [('SameDiscrete', 'Discrete', (0, 1, 2, 3), (0, 1, 2, 3), F(1)), ('SameHalf', 'Discrete', (0, 0, 0, 1), (0, 0, 0, 1), F(1, 2)),
         ('SameTrivial', 'Trivial', (2, 2, 2, 3), (2, 2, 2, 3), F(1)), ('ConstTrivial', 'Trivial', (1, 1, 1, 1), (1, 1, 1, 1), F(1)),
         ('DiagTrivial', 'Trivial', (1, 1, 1, 1), (1, 1, 1, 0), F(1))]
rc, lines = run_text(['--beyond-release'], ''.join(small(n, d, f, g) for n, d, f, g, _ in SMALL)
                     + ''.join('!(dc.run %s (CheckImplementation I (Grade (Rat %d %d) 0)))\n' % (n, L.numerator, L.denominator) for n, _, _, _, L in SMALL))
say(rc == 0 and len(lines) == len(SMALL), 'small rc=%d lines=%d' % (rc, len(lines)))
for (n, d, f, g, L), l in zip(SMALL, lines):
    w = next(((x, y) for x in range(4) for y in range(4) if (f[x] != g[y]) > L * (d == 'Discrete' and x != y)), None)
    want = ('Refuted', None, str(w[0]), str(w[1])) if w else ('Checked', '16', None, None)
    got = tuple(field(p, l) for p in (r'\(Result \(Status (\w+)\)', r'\(AuditedPairs (\d+)\)', r'\(Audited \(Rat (\d+) 1\)\)', r'\(Reference \(Rat (\d+) 1\)\)'))
    say(l.startswith(n + ' ') and got == want, 'small %s %s (expected %s)' % (n, got, want))
# doc03
doc = os.path.join(ROOT, 'docs/e0/docs/03_four_worked_examples/validation_bundles/ex1_belief_memory/belief_memory.metta')
src = open(doc).read(); a = src.index('(DC.Module ReceiptLedger'); b = src.index(';; @end', a)
req = ['(CheckImplementation ThreeWay (Grade 1 0))', '(CheckImplementation ThreeWayClean (Grade 1 0))']
for q in req: assert '!(dc.run ReceiptLedger %s)' % q in src
exp = {int(r[1]): r[2].split()[0] for r in csv.reader(open(os.path.join(ROOT, 'tests/dcalc/examples_e2e/doc_expected.tsv')), delimiter='\t') if r and r[0] == 'ex1'}
def cnt(r): return bin(r & 15).count('1'), bin(r >> 4).count('1')
def ts(t): return F(1, 2) if sum(t) == 0 else F(t[0], sum(t))
def tc(t): return F(sum(t), sum(t) + 4)
def gap(t):
    x = tuple(p + q - z for p, q, z in zip(cnt(t[1]), cnt(t[2]), cnt(t[0]))); y = cnt(t[1] | t[2])
    return max(abs(ts(x) - ts(y)), abs(tc(x) - tc(y)))
w54 = next(t for t in hist if gap(t) > 0); clean = [t for t in hist if (t[1] ^ t[0]) & (t[2] ^ t[0]) == 0]
assert all(gap(t) == 0 for t in clean)
with tempfile.NamedTemporaryFile('w', suffix='.metta', delete=False) as f:
    f.write(src[a:b] + '\n' + ''.join('!(dc.run ReceiptLedger %s)\n' % q for q in req))
try:
    rc, lines = run(['--beyond-release'], f.name); rrc, rel = run([], f.name)
finally: os.unlink(f.name)
say(rc == 0 and len(lines) == 2, 'doc03 rc=%d lines=%d' % (rc, len(lines)))
if len(lines) == 2:
    st = [field(r'\(Result \(Status (\w+)\)', l) for l in lines]; g = gap(w54)
    say(st[0] == exp[54] == 'Refuted' and field(r'\(Audited (\(Tuple [^()]*\))\)', lines[0]) == tup(w54)
        and '(OutputGap (Rat %d %d))' % (g.numerator, g.denominator) in lines[0], 'doc03 ex1 54 %s (doc03 %s) witness %s gap %s' % (st[0], exp[54], tup(w54), g))
    say(st[1] == exp[55] == 'Checked' and field(r'\(AuditedPairs (\d+)\)', lines[1]) == str(len(clean) ** 2), 'doc03 ex1 55 %s (doc03 %s) %d elements' % (st[1], exp[55], len(clean)))
say(rrc == 0 and len(rel) == 2 and all('(Status Unsupported)' in l and RELWHY in l for l in rel), 'release: doc03 54, 55 Unsupported, ' + RELWHY)
print('ex1fork: %d failures' % bad); sys.exit(1 if bad else 0)

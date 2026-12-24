#!/usr/bin/env python3
"""t-2026-12-24-mettadinc-wx-ex1-forkunion-wide Do 4: wide-rational gate (MeasureBehavioral with a Discount).
Canary: two chains a_0..a_K and b_0..b_K that step in parallel and stop at the end; b reports 0 everywhere, a reports 1 at the
listed steps.  Only a_0 and b_0 share a code, so the defect is g^(first listed step).  Expected values are computed here.
usage: run_ex1wide.py [DCALC]"""
import os, re, subprocess, sys, tempfile
from fractions import Fraction as F
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
DC = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(ROOT, 'build', 'dcalc', 'dcalc')
bad = 0
def say(ok, what):
    global bad
    print('%-4s %s' % ('ok' if ok else 'FAIL', what), flush=True); bad += not ok
def run(flags, text):
    with tempfile.NamedTemporaryFile('w', suffix='.metta', delete=False) as f: f.write(text)
    try: r = subprocess.run([DC] + flags + [f.name], capture_output=True, text=True, timeout=1800)
    finally: os.unlink(f.name)
    return r.returncode, [l for l in r.stdout.splitlines() if ' => ' in l]
def module(name, K, ones):
    n = K + 1; T = lambda f: ' '.join('(%d %s)' % (i, f(i)) for i in range(2 * n))
    return '''(DC.Module %s
  (Profile Graded)
  (Carrier S (Of Nat) (Enum %s))
  (Map step (From S) (To S) (Table %s))
  (Map report (From S) (To Rational01) (Table %s))
  (Map code (From S) (To S) (Table %s))
  (Tolerance Gap (On Rational01) (OneMinusAbsoluteDifference))
  (Machine Chains (States S) (Observe report report (Values Gap)) (Action step step))
  (Representation Code (Of Chains) (Encode code)))
''' % (name, ' '.join(map(str, range(2 * n))), T(lambda i: i + 1 if i % n < K else i),
       T(lambda i: '(Rat 1 1)' if i in ones else '(Rat 0 1)'), T(lambda i: 0 if i == n else i))
def verdict(l):
    st = re.search(r'\(Result \(Status (\w+)\)', l); v = re.search(r'\(Interval (-?\d+(?:/\d+)?) (-?\d+(?:/\d+)?)\)', l)
    return st and st.group(1), v and (F(v.group(1)), F(v.group(2)))
G = F(1, 2)
CASES = [  # name, chain length, steps where a reports 1, expected defect (None: Unsupported)
    ('Fits', 10, [10], G ** 10),
    ('AtLimit', 62, [62], G ** 62),            # denominator 2^62: the last power of 1/2 that fits
    ('Past64', 63, [63], None),                # denominator 2^63: one bit too many
    ('Past65', 64, [64], None),                # needs 65 bits
    ('LongWords', 70, [2, 40, 70], G ** 2),    # words of 70 steps: g^70 leaves 64 bits, every pair's maximum fits
]
text = ''.join(module(n, K, o) for n, K, o, _ in CASES)
req = ''.join('!(dc.run %s (MeasureBehavioral Code (Discount (Rat 1 2))))\n' % c[0] for c in CASES)
rc, lines = run(['--beyond-release'], text + req)
say(rc == 0 and len(lines) == len(CASES), 'canary rc=%d lines=%d' % (rc, len(lines)))
for (n, K, o, want), l in zip(CASES, lines):
    st, v = verdict(l)
    say(l.startswith(n + ' ') and ((st == 'Unsupported' and '64-bit exact range' in l) if want is None else (st == 'Checked' and v == (want, want))),
        'canary %s %s %s (expected %s)' % (n, st, v and str(v[0]), 'Unsupported' if want is None else want))
rc, rel = run([], text + req)
say(rc == 0 and len(rel) == len(CASES), 'release rc=%d lines=%d' % (rc, len(rel)))
if len(rel) == len(CASES): say(verdict(rel[4])[0] == 'Unsupported', 'release LongWords %s (expected Unsupported, as before)' % verdict(rel[4])[0])
# doc03 rows 13 and 27, against an exact model of the two memories
src = open(os.path.join(ROOT, 'docs/e0/docs/03_four_worked_examples/validation_bundles/ex1_belief_memory/belief_memory.metta')).read()
S = [(p, n) for p in range(16) for n in range(16)]; ix = {s: i for i, s in enumerate(S)}; N = len(S)
st_ = lambda p, n: F(1, 2) if p + n == 0 else F(p, p + n)
co = lambda p, n: F(p + n, p + n + 4)
cd = lambda p, n: (10 if p + n == 0 else (41 * p + n) // (2 * (p + n)), (41 * (p + n) + 4) // (2 * (p + n) + 8))
def defect(decay, g):
    acts = [[ix[f(*s)] for s in S] for f in (lambda p, n: (min(p + 1, 15), n), lambda p, n: (p, min(n + 1, 15)), decay)]
    val = [max(abs(st_(*a) - st_(*b)), abs(co(*a) - co(*b))) for a in S for b in S]; pred = [[] for _ in val]
    for x in range(N):
        for y in range(N):
            for a in acts: pred[a[x] * N + a[y]].append(x * N + y)
    todo = list(range(N * N))
    while todo:
        nxt = set()
        for i in todo:
            v = g * val[i]
            for j in pred[i]:
                if v > val[j]: val[j] = v; nxt.add(j)
        todo = list(nxt)
    return max(val[x * N + y] for x in range(N) for y in range(N) if cd(*S[x]) == cd(*S[y]))
DOC = [('BeliefMemory', 13, lambda p, n: (p // 2, n // 2), F(9, 10) ** 6),
       ('GentleMemory', 27, lambda p, n: ((p + 1) // 2, (n + 1) // 2) if p + n >= 8 else (p, n), F(27, 220))]
q = '(MeasureBehavioral RoundedTV20 (Discount (Rat 9 10)))'; text = ''
for m, _, _, _ in DOC:
    i = src.index('(DC.Module ' + m); text += src[i:src.index(';; @end', i)] + '\n'
for m, _, _, _ in DOC:
    r = '!(dc.run %s %s)' % (m, q); assert r in src; text += r + '\n'
rc, lines = run(['--beyond-release'], text); rrc, rel = run([], text)
say(rc == 0 and len(lines) == 2, 'doc03 rc=%d lines=%d' % (rc, len(lines)))
for (m, row, dec, doc), l in zip(DOC, lines):
    st, v = verdict(l); model = defect(dec, F(9, 10))
    say(st == 'Checked' and v == (doc, doc) and model == doc, 'doc03 ex1 %d %s %s (doc03 %s, model %s)' % (row, st, v and str(v[0]), doc, model))
say(rrc == 0 and len(rel) == 2 and all(verdict(l)[0] == 'Unsupported' for l in rel), 'release: doc03 13, 27 Unsupported')
print('ex1wide: %d failures' % bad); sys.exit(1 if bad else 0)

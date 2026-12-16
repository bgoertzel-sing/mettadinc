#!/usr/bin/env python3
"""t-2026-12-16-mettadinc-wx-bvtable Do 4: writes fixtures/bvt_ops.metta from fixtures/bvt_ops_src.metta.

Every map of the source module is evaluated on its whole From carrier by Ben's reference evaluator (doc03 ex1
bundle, metta_eval.py, which reads (BitVector n) (All) as range(2^n) and defines SetBit, Slice, PopCount, BitOr,
BitAnd, BitXor and IsZero on integers).  The values become Table maps exp-<map>, written in the engine's notation
(#b + n binary digits, most significant first), and each map gets (Implementation agree-<map> (Ideal map)
(Actual exp-map) (Audit From) (InputDistance Same..) (OutputDistance Same..)) with Discrete distances: its
(CheckImplementation agree-<map> (Grade 1 0)) is Checked exactly when the engine agrees with the reference at
every input.  One table is altered at one input (agree-or-wrong, expected Refuted), and the Meet tolerance is
checked at its exact worst distance (Checked) and just below it (Refuted).  Expected statuses: EXPECTED below,
read by run_bvt_gates.py.  Usage: python3 tests/dcalc/wx_bvtable/make_bvt_fixture.py [--check]"""
import os, sys
from fractions import Fraction as F
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'docs/e0/docs/03_four_worked_examples/validation_bundles/ex1_belief_memory'))
from metta_eval import World   # Ben's reference evaluator (unchanged)
SRC = os.path.join(HERE, 'fixtures', 'bvt_ops_src.metta'); OUT = os.path.join(HERE, 'fixtures', 'bvt_ops.metta')
MOD = 'BvtOps'
WIDTH = {'W': 4, 'W2': 2, 'W1': 1}             # BitVector carriers of the source module
CARRIER_OF = {'W': 'W', 'WW': ('W', 'W'), 'W2': 'W2', 'W1': 'W1', 'Cnt': None}
MAPS = [('set2', 'W', 'W'), ('clr0', 'W', 'W'), ('set3', 'W', 'W'), ('mid', 'W', 'W2'), ('top', 'W', 'W2'), ('low', 'W', 'W1'),
        ('pop', 'W', 'Cnt'), ('pop-lo', 'W', 'Cnt'), ('even', 'W', 'Cnt'), ('or', 'WW', 'W'), ('and', 'WW', 'W'), ('xor', 'WW', 'W'),
        ('pop-or', 'WW', 'Cnt'), ('same-top', 'WW', 'Cnt'), ('pop-next', 'W', 'Cnt')]
def bv(k, w): return '#b' + format(k, '0%db' % w)
def show(v, car):
    if car in WIDTH: return bv(v, WIDTH[car])
    if car == 'WW': return '(Tuple %s %s)' % (bv(v[0], 4), bv(v[1], 4))
    return str(int(v))
def elems(car):
    if car in WIDTH: return list(range(1 << WIDTH[car]))
    if car == 'WW': return [(a, b) for a in range(16) for b in range(16)]
    raise ValueError(car)
def build():
    w = World(SRC); decls = []; reqs = []; expected = []
    for name, fr, to in MAPS:
        f = w.instance(MOD, name); rows = []
        for x in elems(fr):
            y = f(x)
            if isinstance(y, bool): y = int(y)
            rows.append((show(x, fr), show(y, to)))
        for tag, rr in (('', rows),) + ((('-wrong', [(a, b) if i != 5 else (a, show((int(b[2:], 2) ^ 1), to)) for i, (a, b) in enumerate(rows)]),) if name == 'or' else ()):
            decls.append('  (Map exp-%s%s (From %s) (To %s) (Table %s))' % (name, tag, fr, to, ' '.join('(%s %s)' % r for r in rr)))
            decls.append('  (Implementation agree-%s%s (Ideal %s) (Actual exp-%s%s) (Audit %s) (InputDistance Same%s) (OutputDistance Same%s))' % (name, tag, name, name, tag, fr, fr, to))
            reqs.append('!(dc.run %s (CheckImplementation agree-%s%s (Grade 1 0)))' % (MOD, name, tag)); expected.append(('agree-%s%s' % (name, tag), 'Refuted' if tag else 'Checked'))
    # Meet: worst CntMeet distance between pop-next and pop over W, from the reference values
    fr_, cf = w.instance(MOD, 'frac'), w.instance(MOD, 'conf'); pop, nxt = w.instance(MOD, 'pop'), w.instance(MOD, 'pop-next')
    d = lambda a, b: min(F(1), abs(F(a) - F(b)))
    meet = max(max(d(fr_(nxt(x)), fr_(pop(x))), d(cf(nxt(x)), cf(pop(x)))) for x in range(16))
    join = max(min(d(fr_(nxt(x)), fr_(pop(x))), d(cf(nxt(x)), cf(pop(x)))) for x in range(16))
    below = meet * F(99, 100); assert join < below, (meet, join)   # the Meet-as-join mutant then turns the Refuted check Checked
    decls.append('  (Implementation meet-pop (Ideal pop) (Actual pop-next) (Audit W) (InputDistance SameW) (OutputDistance CntMeet))')
    rat = lambda q: '(Rat %d %d)' % (q.numerator, q.denominator)
    reqs.append('!(dc.run %s (CheckImplementation meet-pop (Grade 1 %s)))' % (MOD, rat(meet))); expected.append(('meet-pop exact', 'Checked'))
    reqs.append('!(dc.run %s (CheckImplementation meet-pop (Grade 1 %s)))' % (MOD, rat(below))); expected.append(('meet-pop below', 'Refuted'))
    # IsZero through a Subset audit: low is #b0 on every element of Evens
    decls.append('  (Map exp-zero (From W) (To W1) (Table %s))' % ' '.join('(%s #b0)' % bv(x, 4) for x in range(16)))
    decls.append('  (Implementation evens-low (Ideal low) (Actual exp-zero) (Audit Evens) (InputDistance SameW) (OutputDistance SameW1))')
    reqs.append('!(dc.run %s (CheckImplementation evens-low (Grade 1 0)))' % MOD); expected.append(('evens-low', 'Checked'))
    src = open(SRC).read().rstrip(); assert src.endswith('))')
    head = ';; GENERATED by tests/dcalc/wx_bvtable/make_bvt_fixture.py from bvt_ops_src.metta; do not edit.\n'
    text = head + src[:-1] + '\n  ;; generated: reference tables (Ben\'s metta_eval.py) and the checks\n' + '\n'.join(decls) + ')\n' + '\n'.join(reqs) + '\n'
    return text, expected, (meet, join)
if __name__ == '__main__':
    text, expected, mj = build()
    if '--check' in sys.argv:
        ok = os.path.exists(OUT) and open(OUT).read() == text; print('bvt_ops.metta %s' % ('fresh' if ok else 'STALE')); sys.exit(0 if ok else 1)
    open(OUT, 'w').write(text); print('wrote %s: %d requests; Meet worst %s, join worst %s' % (OUT, len(expected), mj[0], mj[1]))

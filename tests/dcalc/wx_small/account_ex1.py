#!/usr/bin/env python3
"""WX-SMALL (t-2026-12-16-mettadinc-wx-small) Do 6: accounting of the ex1 rows in this task's scope (7, 39, 40, 41; beyond mode)
against doc03 (doc_expected.tsv) and the start commit b3098f5.
usage: account_ex1.py BEFORE_OUT_DIR [AFTER_OUT_DIR]   (run_e2e.py --out directories; AFTER default: the committed
examples_e2e/out); writes TSV to stdout and the verdict counts to stderr.
verdict: 'equals document' (status word equal), 'DIFFERS FROM DOCUMENT', or 'not answered' (Unsupported), as in before_after.py; the reason dcalc gives is printed for every row."""
import csv, os, sys
H = os.path.dirname(os.path.abspath(__file__)); E = os.path.join(H, '..', 'examples_e2e')
before = sys.argv[1]; after = sys.argv[2] if len(sys.argv) > 2 else os.path.join(E, 'out')
ROWS = (7, 39, 40, 41)
exp = {int(r[1]): r[2] for r in csv.reader(open(os.path.join(E, 'doc_expected.tsv')), delimiter='\t') if len(r) >= 3 and r[0] == 'ex1'}
def load(d): return [(r + ['', '', '', ''])[:4] for r in list(csv.reader(open(os.path.join(d, 'ex1_beyond.tsv')), delimiter='\t'))[1:]]
b, a = load(before), load(after)
assert len(b) == len(a), 'ex1 row counts differ: %d before, %d after' % (len(b), len(a))
print('\t'.join(['row', 'request', 'doc_answer', 'start_status', 'start_reason', 'final_status', 'verdict', 'final_reason']))
n = {'equals document': 0, 'DIFFERS FROM DOCUMENT': 0, 'not answered': 0}
for row in ROWS:
    (_, req, st0, why0), (_, req1, st, why) = b[row - 1], a[row - 1]   # doc_expected.tsv numbers the rows from 1, in file order
    assert req == req1, 'row %d request changed: %r -> %r' % (row, req, req1)
    doc = exp[row].split()[0]
    v = ('equals document' if st == doc else 'DIFFERS FROM DOCUMENT') if st != 'Unsupported' else 'not answered'
    n[v] += 1
    print('\t'.join([str(row), req, exp[row], st0, why0[:300], st, v, why[:300]]))
sys.stderr.write('ex1 rows %s: %s\n' % (','.join(map(str, ROWS)), ', '.join('%d %s' % (k, v) for v, k in n.items())))

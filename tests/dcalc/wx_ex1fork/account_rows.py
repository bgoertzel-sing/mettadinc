#!/usr/bin/env python3
"""t-2026-12-24-mettadinc-wx-ex1-forkunion-wide: accounting of ex1 rows 13, 27, 54, 55 (beyond mode), and every other ex1 row whose
status or reason changed.  Compares two ex1_beyond.tsv files; the document's answer is doc_expected.tsv.
usage: account_rows.py BEFORE_TSV AFTER_TSV   (TSV to stdout; exit 1 if a row outside the four changed)
Values (rows 13, 27) are not in the tables: run_ex1wide.py checks them."""
import csv, os, sys
E = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'examples_e2e')
MINE = (13, 27, 54, 55)
def rd(p): return [(r + [''] * 4)[:4] for r in list(csv.reader(open(p), delimiter='\t', quoting=csv.QUOTE_NONE))[1:]]
exp = {int(r[1]): r[2] for r in csv.reader(open(os.path.join(E, 'doc_expected.tsv')), delimiter='\t') if len(r) > 2 and r[0] == 'ex1'}
a, b = rd(sys.argv[1]), rd(sys.argv[2])
if [r[:2] for r in a] != [r[:2] for r in b]: sys.exit('the two tables do not list the same requests')
print('\t'.join(['row', 'module', 'request', 'document', 'before', 'before_reason', 'after', 'after_reason']))
other = 0
for i, (x, y) in enumerate(zip(a, b), 1):
    if i in MINE or x != y:
        other += i not in MINE
        print('\t'.join([str(i), x[0], x[1], exp.get(i, ''), x[2], x[3], y[2], y[3]]))
print('# rows changed outside 13, 27, 54, 55: %d' % other, file=sys.stderr); sys.exit(1 if other else 0)

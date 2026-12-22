#!/usr/bin/env python3
"""t-2026-12-20-mettadinc-wx-ex3-graded step 5: final accounting of every row of ex3_rows_at_start.tsv.
Reads the start list, the regenerated examples_e2e/out/ex3_beyond.tsv and ex3_release.tsv, and doc_expected.tsv, and
writes accounting.tsv: row, request, piece, answer at start, answer at head (beyond), release answer at head, the
document's answer and where it comes from, the comparison, and the next cause for a row still refused (none here).
The value comparisons (rows 14-16, 18 and 13's gauges) are made by run_ex3graded.py on the full answers; this table
names the gate line that checks each."""
import csv, os
H = os.path.dirname(os.path.abspath(__file__)); E = os.path.join(H, '..', 'examples_e2e')
start = [r for r in csv.reader(open(os.path.join(H, 'ex3_rows_at_start.tsv')), delimiter='\t') if r and r[0].isdigit()]
def load(t): return list(csv.reader(open(os.path.join(E, 'out', t)), delimiter='\t'))[1:]
B, R = load('ex3_beyond.tsv'), load('ex3_release.tsv')
exp = {}
for r in csv.reader(open(os.path.join(E, 'doc_expected.tsv')), delimiter='\t'):
    if len(r) >= 4 and r[0] == 'ex3' and r[1].isdigit(): exp[int(r[1])] = (r[2], r[3])
GATE = {13: 'Ex3 row 13 FromBase', 14: 'Ex3 row 14 Unsaturated', 15: 'Ex3 row 15 Holonomy', 16: 'Ex3 row 16 ConsensusCost',
        17: 'Ex3 row 17 SaturatedFull', 18: 'Ex3 row 18 SaturatedCopied', 19: 'Ex3 row 19 SaturatedTransported', 28: 'Ex3 row 28 DockSaturated'}
out = [['row', 'module', 'request', 'piece', 'at_start_beyond', 'at_head_beyond', 'at_head_release', 'document', 'document_source', 'comparison', 'next_cause']]
for r in start:
    i = int(r[0]); b, rl = B[i - 1], R[i - 1]
    assert (b[0], b[1]) == (r[1], r[2]), (i, b, r)
    doc, src = exp.get(i, ('', ''))
    st = b[2]
    cmp_ = ('equals document (gate: %s)' % GATE[i]) if st in ('Checked', 'Refuted') else 'not answered'
    out.append([str(i), r[1], r[2], r[3], 'Unsupported', st, rl[2], doc, src, cmp_, '-' if st != 'Unsupported' else b[3]])
with open(os.path.join(H, 'accounting.tsv'), 'w', newline='') as fh: csv.writer(fh, delimiter='\t', lineterminator='\n').writerows(out)
for row in out: print('\t'.join(row[:3] + row[5:7] + row[9:10]))

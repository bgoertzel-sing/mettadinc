#!/usr/bin/env python3
"""t-2026-12-19-mettadinc-wx-for-nonsym: write accounting.tsv, the final accounting of every row in for_rows_at_start.tsv:
its answer at head (examples_e2e/out/<doc>_beyond.tsv), the document's expected answer (doc_expected.tsv), whether they
agree, and for a row still refused, its next cause (the RESIDUE.md line).  Exit 1 if a row is answered and differs."""
import csv, os, re, sys
H = os.path.dirname(os.path.abspath(__file__)); E2E = os.path.join(H, '..', 'examples_e2e')
exp = {(r[0], int(r[1])): r[2] for r in csv.reader(open(os.path.join(E2E, 'doc_expected.tsv')), delimiter='\t') if len(r) >= 3 and r[1].isdigit()}
res = {}
for l in open(os.path.join(E2E, 'RESIDUE.md')):
    c = [x.strip() for x in l.split('|')]
    if len(c) > 7 and c[2].isdigit(): res[(c[1], int(c[2]))] = '(%s) %s; estimate %s' % (c[5], c[6], c[7])
tabs = {d: list(csv.reader(open(os.path.join(E2E, 'out', d + '_beyond.tsv')), delimiter='\t'))[1:] for d in ('ls', 'wx')}
out = ['doc\trow\tmodule\trequest\tcarrier\tanswer_at_head\tdocument\tverdict\tnext_cause_if_refused']
bad = 0
for r in list(csv.reader(open(os.path.join(H, 'for_rows_at_start.tsv')), delimiter='\t'))[1:]:
    d, i = r[0], int(r[1]); t = tabs[d][i - 1]; st = t[2]; want = exp.get((d, i), '')
    if st == 'Unsupported': v = 'still refused'
    elif st == want: v = 'equals document'
    else: v = 'DIVERGES'; bad += 1
    out.append('\t'.join([d, str(i), r[2], r[3], r[5], st, want, v, res.get((d, i), '-') if st == 'Unsupported' else '-']))
open(os.path.join(H, 'accounting.tsv'), 'w').write('\n'.join(out) + '\n')
n = collections = {}
for l in out[1:]: v = l.split('\t')[7]; n[v] = n.get(v, 0) + 1
print('accounting: %d rows: %s' % (len(out) - 1, ', '.join('%s %d' % kv for kv in sorted(n.items()))))
sys.exit(1 if bad else 0)

#!/usr/bin/env python3
"""WX-BVTABLE (t-2026-12-16-mettadinc-wx-bvtable) Do 5: accounting of the 14 ex1 ReceiptLedger rows 48-61 (beyond mode)
against doc03 (doc_expected.tsv) and the step-1 refusals at the start commit (step1_ex1_first_refusals.tsv).
usage: account_ex1.py [OUT_DIR]   (default: the committed examples_e2e/out); writes TSV to stdout.
verdict: 'equals document' (status word equal), 'DIFFERS FROM DOCUMENT', or 'not answered' with the cause named in CAUSE."""
import csv, os, sys
H = os.path.dirname(os.path.abspath(__file__)); E = os.path.join(H, '..', 'examples_e2e')
out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(E, 'out')
exp = {int(r[1]): r[2] for r in csv.reader(open(os.path.join(E, 'doc_expected.tsv')), delimiter='\t') if len(r) >= 3 and r[0] == 'ex1'}
start = {int(r['row']): r for r in csv.DictReader(open(os.path.join(H, 'step1_ex1_first_refusals.tsv')), delimiter='\t')}
rows = list(csv.reader(open(os.path.join(out, 'ex1_beyond.tsv')), delimiter='\t'))[1:]
# causes of the rows still refused, by the reason dcalc gives (first cause first)
CAUSE = [('behavioral claims on a machine with Merge ports', 'C-BEH-MERGE: behavioral claims on a machine with Merge ports are outside the M2 graded engine (ops_graded.c); the document reads merges as translations x -> x|c (ex1_oracle.py), a semantics the engine does not have yet'),
         ('fork-union', 'C-PRODUCT-BOUND: Carrier Triple = (Product Receipts Receipts Receipts) has 64^3 = 262144 elements, above the 4096-element Product bound (model.c admit_carrier), so Forks, CleanForks and fork-union are skipped')]
print('\t'.join(['row', 'request', 'doc_answer', 'start_status', 'final_status', 'verdict', 'final_reason_or_cause']))
n = {'equals document': 0, 'DIFFERS FROM DOCUMENT': 0, 'not answered': 0}
for i, r in enumerate(rows):
    row = i + 1  # doc_expected.tsv numbers the rows from 1, in file order
    if not 48 <= row <= 61: continue
    mod, req, st, why = (r + ['', '', '', ''])[:4]
    doc = exp[row].split()[0]
    if st in ('Checked', 'Refuted'): v = 'equals document' if st == doc else 'DIFFERS FROM DOCUMENT'; c = ''
    else: v = 'not answered'; c = next((k for p, k in CAUSE if p in why), why)
    n[v] += 1
    print('\t'.join([str(row), req, exp[row], start[row]['start_status'], st, v, c]))
print('# %s' % ', '.join('%d %s' % (k, w) for w, k in n.items()), file=sys.stderr)

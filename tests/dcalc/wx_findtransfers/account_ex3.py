#!/usr/bin/env python3
"""WX-FINDTRANSFERS (t-2026-12-16-mettadinc-wx-findtransfers) Do4: accounting of the 32 ex3 rows (beyond mode) against doc03 (doc_expected.tsv).
usage: account_ex3.py [OUT_DIR]   (default: the committed examples_e2e/out); writes TSV to stdout."""
import csv, os, sys, collections
H = os.path.dirname(os.path.abspath(__file__)); E = os.path.join(H, '..', 'examples_e2e')
out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(E, 'out')
exp = {int(r[1]): r[2] for r in csv.reader(open(os.path.join(E, 'doc_expected.tsv')), delimiter='\t') if len(r) >= 3 and r[0] == 'ex3'}
rows = list(csv.reader(open(os.path.join(out, 'ex3_beyond.tsv')), delimiter='\t'))[1:]
def cause(st, why, doc):
    if st in ('Checked', 'Refuted'):
        return 'answered, equals document' if st == doc.split()[0] else 'DIVERGENCE (answered, differs from document)'
    if 'FindTransfers' in why or 'TransportSkill' in why: return 'stopped: C-REQ-NOT-IMPL (FindTransfers/TransportSkill)'
    if 'GaugeFrom' in why: return 'stopped: C-GAUGEFROM (PROPOSED field, not evaluated)'
    if 'graded member tolerance' in why: return 'stopped: C-KERNEL-GRADED (KernelOf needs crisp 0/1 member degrees; ex3 rewards are graded)'
    return 'stopped: other (' + why[:80] + ')'
w = csv.writer(sys.stdout, delimiter='\t', lineterminator='\n'); w.writerow(['row', 'module', 'request', 'document', 'status', 'accounting', 'reason'])
cnt = collections.Counter()
for i, r in enumerate(rows, 1):
    c = cause(r[2], r[3], exp.get(i, '?')); cnt[c.split(' (')[0] if c.startswith('stopped') else c] += 1
    w.writerow([i, r[0], r[1], exp.get(i, '?'), r[2], c, r[3][:160]])
sys.stderr.write('\n'.join('%3d  %s' % (n, k) for k, n in sorted(cnt.items(), key=lambda kv: -kv[1])) + '\n')

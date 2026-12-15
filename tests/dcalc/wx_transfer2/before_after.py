#!/usr/bin/env python3
"""WX-TRANSFER-2 Do5: per-document before/after table and the list of every changed e2e row.
usage: before_after.py BEFORE_OUT_DIR AFTER_OUT_DIR   (run_e2e.py --out directories: main 045b740 and this branch)
Prints, per document and mode, the status counts before and after, then every row whose status or reason changed with the
document's expected answer (doc_expected.tsv) and whether the new status equals it."""
import collections, csv, os, sys
H = os.path.dirname(os.path.abspath(__file__)); E = os.path.join(H, '..', 'examples_e2e')
exp = {}
for r in csv.reader(open(os.path.join(E, 'doc_expected.tsv')), delimiter='\t'):
    if len(r) >= 3 and r[1].isdigit(): exp[(r[0], int(r[1]))] = r[2]
def load(d, tag): return list(csv.reader(open(os.path.join(d, tag + '.tsv')), delimiter='\t'))[1:]
B, A = sys.argv[1], sys.argv[2]
print('| document | mode | before (main 045b740) | after (this branch) |'); print('|---|---|---|---|')
changed = []
for doc in ('ex1', 'ex2', 'ex3', 'ex4', 'mg', 'ls', 'wx'):
    for mode in ('release', 'beyond'):
        b, a = load(B, doc + '_' + mode), load(A, doc + '_' + mode)
        assert len(a) == len(b), (doc, mode)
        cb = collections.Counter(r[2] for r in b); ca = collections.Counter(r[2] for r in a)
        f = lambda c: ', '.join('%s %d' % kv for kv in sorted(c.items()))
        print('| %s | %s | %s | %s |' % (doc, mode, f(cb), f(ca)))
        for i, (x, y) in enumerate(zip(b, a), 1):
            if x != y: changed.append((doc, mode, i, y[0], y[1], x[2], y[2], exp.get((doc, i), '?'), y[3][:140]))
print('\nchanged rows (doc, mode, row, module, request, before, after, document, new reason):')
for c in changed:
    d = c[7].split()[0] if c[7] != '?' else '?'
    print('\t'.join(map(str, c)) + '\t' + ('equals document' if c[6] == d else 'not answered' if c[6] in ('Unsupported',) else 'DIFFERS FROM DOCUMENT'))

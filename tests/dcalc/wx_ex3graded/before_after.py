#!/usr/bin/env python3
"""T-EX3-GRADED (t-2026-12-20-mettadinc-wx-ex3-graded) step 5 (copied from wx_fornonsym/before_after.py, itself from wx_residue/before_after.py, unchanged logic): per-document before/after table and the list
usage: before_after.py BEFORE_OUT_DIR AFTER_OUT_DIR [AFTER_RAW_DIR]
  (run_e2e.py --out directories: start commit 851e7a3 and this branch; AFTER_RAW_DIR = this branch's run_e2e.py --raw directory)
Prints, per document and mode, the status counts before and after, then every row whose status or reason changed with the
document's expected answer (doc_expected.tsv) and how the new answer compares to it:
  equals document        the status word equals the document's, or the document gives a value 'value: N classes' and the
                         Partition in dcalc's full answer (AFTER_RAW_DIR) has exactly N blocks
  VALUE (not compared)   the document gives another kind of value (or no raw output was given); dcalc answers Checked/Refuted
  not answered           dcalc answers Unsupported
  DIFFERS FROM DOCUMENT  anything else (a different status word, or a different number of classes)"""
import collections, csv, os, re, sys
H = os.path.dirname(os.path.abspath(__file__)); E = os.path.join(H, '..', 'examples_e2e')
exp = {}
for r in csv.reader(open(os.path.join(E, 'doc_expected.tsv')), delimiter='\t'):
    if len(r) >= 3 and r[1].isdigit(): exp[(r[0], int(r[1]))] = r[2]
def load(d, tag): return list(csv.reader(open(os.path.join(d, tag + '.tsv')), delimiter='\t'))[1:]
B, A = sys.argv[1], sys.argv[2]
RAW = sys.argv[3] if len(sys.argv) > 3 else ''
def raw_answer(doc, mode, mod, req):
    if not RAW: return None
    pre = '%s %s => ' % (mod, req)
    for l in open(os.path.join(RAW, doc + '_' + mode + '.out')):
        if l.startswith(pre): return l
    return None
def blocks(line):
    """Number of top-level (Block ...) forms inside the answer's (Partition ...)."""
    i = line.find('(Partition ')
    if i < 0: return None
    depth, n, j = 0, 0, i
    while j < len(line):
        if line[j] == '(':
            depth += 1
            if depth == 2 and line.startswith('(Block', j): n += 1
        elif line[j] == ')':
            depth -= 1
            if depth == 0: return n
        j += 1
    return None
def compare(doc, mode, mod, req, st, expd):
    d = expd.split()[0] if expd != '?' else '?'
    if st == d: return 'equals document'
    if st == 'Unsupported': return 'not answered'
    if expd.startswith('value:') and st in ('Checked', 'Refuted'):
        m = re.match(r'value: (\d+) classes', expd); line = raw_answer(doc, mode, mod, req)
        if m and line is not None:
            k = blocks(line)
            if k == int(m.group(1)): return 'equals document (value: %d classes; dcalc %s, Partition of %d blocks)' % (k, st, k)
            return 'DIFFERS FROM DOCUMENT (document %s classes; dcalc %s, Partition of %s blocks)' % (m.group(1), st, k)
        return 'VALUE (not compared): the document gives a value, not a status word; dcalc answers %s' % st
    return 'DIFFERS FROM DOCUMENT'
print('| document | mode | before (start 851e7a3) | after (this branch) |'); print('|---|---|---|---|')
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
print('\nchanged rows (doc, mode, row, module, request, before, after, document, new reason, comparison):')
tally = collections.Counter()
for c in changed:
    v = compare(c[0], c[1], c[3], c[4], c[6], c[7]); tally[v.split(' (')[0].split(':')[0]] += 1
    print('\t'.join(map(str, c)) + '\t' + v)
print('\nchanged rows: %d; %s' % (len(changed), ', '.join('%s %d' % kv for kv in sorted(tally.items()))))

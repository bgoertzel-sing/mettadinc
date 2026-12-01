#!/usr/bin/env python3
# WX-SURVEY (review-2 finding 2): regenerate the Rows and Docs cells of the SURVEY.md cause catalogue
# from cause_table.tsv, so the catalogue cannot go stale. Prints causes the catalogue does not list.
import os, re, collections
D = os.path.dirname(os.path.abspath(__file__))
rows = [l.rstrip('\n').split('\t') for l in open(f'{D}/cause_table.tsv')][1:]
cnt = collections.Counter(); docs = collections.defaultdict(set)
for r in rows:
    for c in set(r[4].split(';')):
        cnt[c] += 1; docs[c].add(r[0])
ORD = ['ex1', 'ex2', 'ex3', 'ex4', 'ls', 'mg', 'wx']
def ids(cell):
    out, pre = [], None
    for t in re.findall(r'C-[A-Z0-9-]+|(?<=[/ ])-[A-Z0-9-]+', cell.split(':')[0]):
        if t.startswith('-'): t = pre + t
        else: pre = '-'.join(t.split('-')[:2])
        out.append(t.rstrip('-'))
    return out
p = f'{D}/SURVEY.md'; s = open(p).read().split('\n')
a = s.index('## Cause catalogue'); seen = set()
for i in range(a + 1, len(s)):
    if s[i].startswith('## '): break
    if not s[i].startswith('| C-'): continue
    cells = s[i].split(' | '); ii = ids(cells[0]); seen.update(ii)
    cells[1] = '/'.join(str(cnt[c]) for c in ii)
    cells[2] = ' '.join(d for d in ORD if any(d in docs[c] for c in ii)) or '-'
    s[i] = ' | '.join(cells)
open(p, 'w').write('\n'.join(s))
for c in sorted(set(cnt) - seen): print('NOT IN CATALOGUE', cnt[c], c, ' '.join(sorted(docs[c])))

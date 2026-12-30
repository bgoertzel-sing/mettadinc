#!/usr/bin/env python3
"""Gates for tools/check_cetta_sources.py (t-2026-12-30-mettadinc-ex1-codes-repair, acceptance 6); dcalc-run-all
section cetta_sources, run before cetta_smoke.
  1. this tree: PASS.
  2. the case that broke main 93d068e: its upstream/cetta (git show, 21 patches, no ops_codes.c) against this
     core Makefile: FAIL naming ops_codes.c and nothing else.
  3. a planted extra name (bogus.c added to the last patch): FAIL naming bogus.c.
  4. a broken chain (the last patch removes a line the series never had): FAIL naming that patch.
Scratch copies go to build/cetta_sources (gitignored)."""
import os, shutil, subprocess, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
CHK = [sys.executable, os.path.join(ROOT, 'tools', 'check_cetta_sources.py')]
TMP = os.path.join(ROOT, 'build', 'cetta_sources')
G = ['git', '-c', 'submodule.recurse=false']
fails = 0
def report(name, ok, detail=''):
    global fails
    if not ok: fails += 1
    print('%s  %s%s' % ('PASS' if ok else 'FAIL', name, '' if ok else '  ' + str(detail)[:300]))
def check(pdir=None):
    p = subprocess.run(CHK + (['--patches', pdir] if pdir else []), cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
    return p.returncode, [l for l in p.stdout.splitlines() if l.startswith('FAIL ')], p.stdout
def fresh(name):
    d = os.path.join(TMP, name); shutil.rmtree(d, ignore_errors=True); os.makedirs(d); return d
rc, F, out = check()
report('this tree: exit 0, no FAIL line', rc == 0 and not F, out)
src = os.path.join(ROOT, 'upstream', 'cetta')
mine = sorted(f for f in os.listdir(src) if f.endswith('.patch'))
# 2: the upstream/cetta of main 93d068e, read from git (the commit before this fix)
d = fresh('main_93d068e')
names = subprocess.run(G + ['ls-tree', '--name-only', '93d068e', 'upstream/cetta/'], cwd=ROOT, stdout=subprocess.PIPE, universal_newlines=True).stdout.split()
for n in names:
    with open(os.path.join(d, os.path.basename(n)), 'w') as fh:
        fh.write(subprocess.run(G + ['show', '93d068e:' + n], cwd=ROOT, stdout=subprocess.PIPE, universal_newlines=True).stdout)
rc, F, out = check(d)
report('main 93d068e upstream/cetta (%d patches): exit 1, the one FAIL names ops_codes.c' % len(names),
       len(names) == 21 and rc == 1 and len(F) == 1 and 'missing from the CeTTa build: ops_codes.c ' in F[0], (len(names), rc, F))
def planted(name, edit):
    d = fresh(name)
    for f in mine: shutil.copy(os.path.join(src, f), d)
    last = os.path.join(d, mine[-1])
    with open(last) as fh: t = fh.read()
    with open(last, 'w') as fh: fh.write(edit(t))
    return check(d)
def append_to(marker):
    def edit(t):
        i = t.index('\n' + marker); j = t.index('\n', i + 1)
        return t[:j] + (' bogus.c' if marker[0] == '+' else ' never.c') + t[j:]
    return edit
rc, F, out = planted('extra', append_to('+DCALC_CORE_SRC'))
report('planted bogus.c in the last patch: exit 1, FAIL names bogus.c', rc == 1 and any('bogus.c' in f for f in F), (rc, F))
rc, F, out = planted('chain', append_to('-DCALC_CORE_SRC'))
report('planted broken chain (the last patch removes a line the series never had): exit 1, FAIL names the patch', rc == 1 and any(mine[-1] in f for f in F), (rc, F))
print('cetta sources gates: %s (%d failed)' % ('PASS' if not fails else 'FAIL', fails))
sys.exit(1 if fails else 0)

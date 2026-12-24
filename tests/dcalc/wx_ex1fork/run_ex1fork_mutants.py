#!/usr/bin/env python3
"""t-2026-12-24-mettadinc-wx-ex1-forkunion-wide Do 4: each mutant must fail run_ex1fork.py on the named lines.
A mutant patches src/dcalc/* in a scratch copy under build/ex1fork_mutants/<name>, builds it and runs run_ex1fork.py on it.
usage: run_ex1fork_mutants.py [NAME...]"""
import os, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
CC = os.environ.get('CC', 'gcc'); SRC = os.path.join(ROOT, 'src', 'dcalc'); OUT = os.path.join(ROOT, 'build', 'ex1fork_mutants')
WALK = 'sx_push(tu, sx_copy(m->car[b->idx[i]].elems[digit[i]]));'
MUTANTS = [
    ('control', [], []),
    ('branches_swapped', [('model.c', WALK, WALK.replace('digit[i]', 'digit[b->k == 3 && i ? 3 - i : i]'))], ['FAIL canary LeftRight']),
    ('branch_dropped', [('model.c', WALK, WALK.replace('digit[i]', 'digit[b->k == 3 && i == 2 ? 1 : i]'))], ['FAIL canary']),
    ('product_bound_up', [('model.h', '#define DC_BIGPROD_MAX 262144', '#define DC_BIGPROD_MAX 300000')], ['FAIL canary OverP']),
    ('product_bound_down', [('model.h', '#define DC_BIGPROD_MAX 262144', '#define DC_BIGPROD_MAX 262143')], ['FAIL canary Swap', 'FAIL doc03']),
    ('wide_bound_up', [('model.h', '#define DC_WIDE_MAX 16384', '#define DC_WIDE_MAX 16385')], ['FAIL canary Past']),
    ('wide_bound_down', [('model.h', '#define DC_WIDE_MAX 16384', '#define DC_WIDE_MAX 16383')], ['FAIL canary AtBad']),
    ('memo_key_wrong', [('ops_contracts.c', '&memo[(size_t)ia * ni + (size_t)ib]', '&memo[(size_t)ia * ni]')], ['FAIL']),
    ('image_audit_skips_diagonal', [('ops_contracts.c', '&o, &ovf) && !ovf && dc_rat_cmp(o, b0) <= 0;', '&o, &ovf) && !ovf;')], ['FAIL canary DropRight', 'FAIL doc03 ex1 54']),
    ('image_audit_skips_off_diagonal', [('ops_contracts.c', '&o, &ovf) && !ovf && dc_rat_cmp(o, b1) <= 0;', '&o, &ovf) && !ovf;')], ['FAIL small SameHalf', 'FAIL small SameTrivial']),
    ('release_admits', [('admit.c', '!(beyond && m4_allowed("libraries", m->libraries.v[i]))', '!m4_allowed("libraries", m->libraries.v[i])')], ['FAIL release']),
]
fails = 0
def report(ok, what):
    global fails
    print('%s  %s' % ('PASS' if ok else 'FAIL', what), flush=True); fails += not ok
for name, patches, need in MUTANTS:
    if sys.argv[1:] and name not in sys.argv[1:]: continue
    d = os.path.join(OUT, name); shutil.rmtree(d, ignore_errors=True)
    shutil.copytree(SRC, os.path.join(d, 'src', 'dcalc'), ignore=shutil.ignore_patterns('*.o', '*.a'))
    shutil.copytree(os.path.join(ROOT, 'registry'), os.path.join(d, 'registry'))
    sites = True
    for fn, a, b in patches:
        f = os.path.join(d, 'src', 'dcalc', fn); s = open(f).read()
        if s.count(a) != 1: report(False, 'mutant %s: patch site in %s found %d times' % (name, fn, s.count(a))); sites = False; break
        open(f, 'w').write(s.replace(a, b))
    if not sites: continue
    bd = subprocess.run(['make', '-s', 'CC=' + CC, 'BUILD=' + os.path.join(d, 'build')], cwd=os.path.join(d, 'src', 'dcalc'), capture_output=True, text=True, timeout=1800)
    if bd.returncode: report(False, 'mutant %s: build :: %s' % (name, bd.stderr[-300:])); continue
    r = subprocess.run([sys.executable, os.path.join(HERE, 'run_ex1fork.py'), os.path.join(d, 'build', 'dcalc')], capture_output=True, text=True, timeout=3600)
    fl = [l for l in r.stdout.splitlines() if l.startswith('FAIL')]
    if name == 'control': report(r.returncode == 0, 'control (unpatched copy): run_ex1fork exit %d' % r.returncode)
    else: report(r.returncode != 0 and all(any(l.startswith(n) for l in fl) for n in need), 'mutant %s: exit %d, %d FAIL lines, needs %s' % (name, r.returncode, len(fl), need))
    shutil.rmtree(d, ignore_errors=True)
print('ex1fork_mutants: %d failures' % fails); sys.exit(1 if fails else 0)

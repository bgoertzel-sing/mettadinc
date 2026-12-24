#!/usr/bin/env python3
"""t-2026-12-22-mettadinc-wx-mg-pairs Do 4: each mutant must fail run_mg_pairs.py on the named lines.
A mutant patches src/dcalc/*.c in a scratch copy under build/mg_pairs_mutants/<name>, builds it, and runs
run_mg_pairs.py against that binary.  A control (no patch) must PASS, so a caught mutant is caught by its patch.
Mutants (order Do 4): Pairs predicate ignored (all pairs checked); predicate negated; grade bound off by one step
(strict > becomes >=; eta raised by one 1/16 grid step); the forms admitted in release mode."""
import os, shutil, subprocess, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
CC = os.environ.get('CC', 'gcc')
SRC = os.path.join(ROOT, 'src', 'dcalc')
OUT = os.path.join(ROOT, 'build', 'mg_pairs_mutants')
SKIP = 'if (!acc) continue;'
BOUND = 'DcRat bound = dc_rat_add(dc_rat_mul(L, din, &ovf), eta, &ovf);'
REL = '!(beyond && m4_allowed("libraries", m->libraries.v[i]))'
MUTANTS = [
    ('control', [], []),
    ('predicate_ignored', [('ops_contracts.c', SKIP, '(void)acc;')], ['FAIL Diag', 'FAIL NoneTrue']),
    ('predicate_negated', [('ops_contracts.c', SKIP, 'if (acc) continue;')], ['FAIL Diag', 'FAIL AllTrue', 'FAIL NoneTrue']),
    ('bound_ge', [('ops_contracts.c', 'if (dc_rat_cmp(dout, bound) > 0) {', 'if (dc_rat_cmp(dout, bound) >= 0) {')], ['FAIL Diag']),
    ('eta_plus_one_step', [('ops_contracts.c', BOUND, 'DcRat bound = dc_rat_add(dc_rat_add(dc_rat_mul(L, din, &ovf), eta, &ovf), dc_rat(1, 16, &ovf), &ovf);')], ['FAIL']),
    ('release_admits_forms', [('admit.c', REL, '!m4_allowed("libraries", m->libraries.v[i])')], ['FAIL release']),
]
fails = 0
def report(name, ok, det=''):
    global fails
    print('%s  %s%s' % ('PASS' if ok else 'FAIL', name, '' if ok else '  :: %s' % (det,)), flush=True)
    if not ok: fails += 1
only = sys.argv[1:]
for name, patches, need in MUTANTS:
    if only and name not in only: continue
    d = os.path.join(OUT, name); shutil.rmtree(d, ignore_errors=True)
    shutil.copytree(SRC, os.path.join(d, 'src', 'dcalc'), ignore=shutil.ignore_patterns('*.o', '*.a'))
    shutil.copytree(os.path.join(ROOT, 'registry'), os.path.join(d, 'registry'))
    bad = False
    for fn, a, b in patches:
        f = os.path.join(d, 'src', 'dcalc', fn); s = open(f).read()
        if s.count(a) != 1: report('mutant %s: patch site in %s found exactly once' % (name, fn), False, s.count(a)); bad = True; break
        open(f, 'w').write(s.replace(a, b))
    if bad: continue
    bd = subprocess.run(['make', '-s', 'CC=' + CC, 'BUILD=' + os.path.join(d, 'build')], cwd=os.path.join(d, 'src', 'dcalc'),
                        capture_output=True, text=True, timeout=1800)
    if bd.returncode != 0: report('mutant %s: builds' % name, False, bd.stderr[-400:]); continue
    rf = subprocess.run([sys.executable, os.path.join(ROOT, 'tests', 'dcalc', 'mg_pairs', 'run_mg_pairs.py'), os.path.join(d, 'build', 'dcalc')],
                        cwd=ROOT, capture_output=True, text=True, timeout=3600)
    with open(os.path.join(d, 'run_mg_pairs.out'), 'w') as fh: fh.write(rf.stdout + rf.stderr)
    lines = rf.stdout.splitlines()
    if not patches:
        report('control (unpatched copy): run_mg_pairs PASS (exit %d)' % rf.returncode, rf.returncode == 0, lines[-1:]); continue
    miss = [g for g in need if not any(l.startswith(g) for l in lines)]
    report('mutant %s: caught by run_mg_pairs (exit %d, %d FAIL lines; named %s)' % (name, rf.returncode, sum(l.startswith('FAIL') for l in lines), need),
           rf.returncode != 0 and not miss, 'missing %s' % miss)
print('%s  mg_pairs mutants: %d failing' % ('PASS' if not fails else 'FAIL', fails))
sys.exit(1 if fails else 0)

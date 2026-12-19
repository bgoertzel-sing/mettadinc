#!/usr/bin/env python3
"""t-2026-12-19-mettadinc-wx-residue step 2: each mutant must fail run_until.py on the named gate lines.
A mutant patches the named sites of src/dcalc/{ops_refine.c,ops_induce.c,admit.c} in a scratch copy under
build/until_mutants/<name>, builds it, and runs run_until.py against that binary (DCALC_UNTIL_DC).  A control
(no patch) must PASS, so a failing mutant is caught by its patch, not by the harness.
Required by the order: off-by-one on k; the form admitted in release mode; a non-literal or negative k answered
instead of refused.  Plus: the staged partition reported as stable, and a non-canonical witness order.
Mutant runs skip the full ex1 document runs (DCALC_UNTIL_NODOCS=1, about 8 minutes each); every mutant is caught on
the canary and the ex1 oracle fixture, and the unpatched run_until.py checks the document rows."""
import os, shutil, subprocess, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
CC = os.environ.get('CC', 'gcc')
SRC = os.path.join(ROOT, 'src', 'dcalc')
OUT = os.path.join(ROOT, 'build', 'until_mutants')
CB, CR, OR, DB = 'FAIL  Canary (--beyond-release): ', 'FAIL  Canary (release): ', 'FAIL  Oracle: ', 'FAIL  Docs ex1 '
PARSE = 'if (f->items[1]->n == 2 && !dc_sx_rat(f->items[1]->items[1], &k) && k.d == 1 && k.n >= 0 && k.n <= 4096) { steps = (int)k.n; until = 1; continue; }'
MUTANTS = [
    ('control', [], []),
    ('off_by_one', [('ops_refine.c', 'while (rounds < k && refine_round(v, NULL, cls, nx)) {', 'while (rounds <= k && refine_round(v, NULL, cls, nx)) {')],
     [CB + 'UC S1 Checked', OR + 'ex1 P_2 Checked']),
    ('release_admitted', [('ops_refine.c', 'if (dc_eval_beyond_release() && sx_head_is(f, "Until") && f->n == 2 && sx_head_is(f->items[1], "Steps") && !until) {',
                           'if (sx_head_is(f, "Until") && f->n == 2 && sx_head_is(f->items[1], "Steps") && !until) {')],
     [CR + 'UC S1 InvalidInput', CR + 'UC BadNeg']),
    ('negative_k_answered', [('ops_refine.c', PARSE, 'if (f->items[1]->n == 2 && !dc_sx_rat(f->items[1]->items[1], &k) && k.d == 1) { steps = k.n < 0 ? 0 : (int)k.n; until = 1; continue; }')],
     [CB + 'UC BadNeg', CB + 'UC BadBig']),
    ('nonliteral_k_answered', [('ops_refine.c', PARSE, 'if (1) { DcRat z; steps = (f->items[1]->n == 2 && !dc_sx_rat(f->items[1]->items[1], &z) && z.d == 1 && z.n >= 0) ? (int)z.n : 0; until = 1; continue; }'),
                               ('admit.c', '(sx_head_is(val, "Steps") && val->n == 2 && is_num(val->items[1]))', 'sx_head_is(val, "Steps")')],
     [CB + 'UC BadSym', CB + 'UC BadFrac', CB + 'UC BadEmpty']),
    ('staged_as_stable', [('ops_refine.c', 'while (rounds < k && refine_round(v, NULL, cls, nx)) {', 'while (refine_round(v, NULL, cls, nx)) {')],
     [CB + 'UC S1 Checked', CB + 'UC S1Machine', OR + 'ex1 P_2 Checked']),
    ('witness_order', [('ops_induce.c', 'for (size_t s = 0; s < n && cong; s++) for (size_t t = s + 1; t < n && cong; t++) {',
                        'for (size_t s = n; s-- > 0 && cong; ) for (size_t t = 0; t < s && cong; t++) {')],
     [CB + 'UC S1Machine', OR + 'ex1 P_1 machine']),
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
    env = dict(os.environ, DCALC_UNTIL_DC=os.path.join(d, 'build'), DCALC_UNTIL_NODOCS='1')
    rf = subprocess.run([sys.executable, os.path.join(ROOT, 'tests', 'dcalc', 'wx_residue', 'run_until.py')],
                        cwd=ROOT, env=env, capture_output=True, text=True, timeout=3600)
    with open(os.path.join(d, 'run_until.out'), 'w') as fh: fh.write(rf.stdout + rf.stderr)
    lines = rf.stdout.splitlines()
    if not patches:
        report('control (unpatched copy): run_until PASS (exit %d)' % rf.returncode, rf.returncode == 0, lines[-1:]); continue
    miss = [g for g in need if not any(l.startswith(g) for l in lines)]
    report('mutant %s: caught by run_until (exit %d, %d FAIL lines; required %s)'
           % (name, rf.returncode, sum(l.startswith('FAIL') for l in lines), '; '.join(x[6:] for x in need)),
           rf.returncode != 0 and not miss, 'missing: %s' % miss)
print('run_until_mutants: %s' % ('PASS' if not fails else 'FAIL (%d)' % fails))
sys.exit(1 if fails else 0)

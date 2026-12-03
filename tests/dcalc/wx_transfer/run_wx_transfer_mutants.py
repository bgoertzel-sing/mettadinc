#!/usr/bin/env python3
"""t-2026-12-02-mettadinc-wx-transfer Do3: one source mutant per WX-TRANSFER site must fail run_m6_gates.py.
Each mutant patches exactly one site of src/dcalc/<file> in a scratch copy under build/wx_transfer_mutants/<name>,
builds it, and runs the m6 gates (within_er, inline_ms, inline_deep) against that binary; the FAIL lines must name the fixture."""
import os, sys, shutil, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
SRC = os.path.join(ROOT, 'src', 'dcalc'); OUT = os.path.join(ROOT, 'build', 'wx_transfer_mutants'); CC = os.environ.get('CC', 'gcc')
MUTANTS = [
    ('control', None, None, None, []),
    ('le_to_lt', 'ops_transfers.c', 'if (hw ? dc_rat_cmp(worst, win) <= 0 : !worst.n)', 'if (hw ? dc_rat_cmp(worst, win) < 0 : !worst.n)', ['inline_ms']),
    ('tol_ignored', 'ops_transfers.c', 'if (hw ? dc_rat_cmp(worst, win) <= 0 : !worst.n)', 'if (!worst.n)', ['within_er', 'inline_ms']),
    ('wrong_decl_bound', 'api.c', 'conf[k] = 1; if (sx_equal(rd, e)) skip[k] = 1;', 'conf[k] = 1; skip[k] = 1;', ['inline_ms']),
    # review 1 F1: shallow reuse (text equality only, no fixpoint over renamed dependencies) -> wrong Checked on inline_deep
    ('shallow_reuse', 'api.c', 'for (int ch = 1; ch; ) { ch = 0;', 'for (int ch = 0; ch; ) { ch = 0;', ['inline_deep']),
    # review 1 F2: the inliner drops the last field of each closure-copied declaration
    ('inliner_field_dropped', 'api.c', 'if (k < M6_ND && need[k] && !skip[k]) { sx_push(out, m6_ren(e, from, to, nr)); any = 1; }',
     'if (k < M6_ND && need[k] && !skip[k]) { Sx *c = m6_ren(e, from, to, nr); if (c->n > 2) { sx_free(c->items[c->n - 1]); c->n--; } sx_push(out, c); any = 1; }', ['inline_ms']),
    ('within_field_dropped', 'ops_transfers.c', '    if (hw) sx_push(val, dc_form("Within", rsx(win), NULL));', '    ;', ['within_er']),
]
fails = 0
def report(name, ok, det=''):
    global fails; fails += 0 if ok else 1
    print('%s  %s%s' % ('PASS' if ok else 'FAIL', name, '' if ok else '  :: %s' % (det,)), flush=True)
only = set(sys.argv[1:])
for name, fn, a, b, need in MUTANTS:
    if only and name not in only: continue
    d = os.path.join(OUT, name); shutil.rmtree(d, ignore_errors=True)
    shutil.copytree(SRC, os.path.join(d, 'src', 'dcalc'), ignore=shutil.ignore_patterns('*.o', '*.a'))
    if a is not None:
        f = os.path.join(d, 'src', 'dcalc', fn); s = open(f).read()
        if s.count(a) != 1: report('mutant %s: patch site in %s found exactly once' % (name, fn), False, s.count(a)); continue
        open(f, 'w').write(s.replace(a, b))
    bdir = os.path.join(d, 'build')
    bd = subprocess.run(['make', '-s', 'CC=' + CC, 'BUILD=' + bdir, os.path.join(bdir, 'dcalc')], cwd=os.path.join(d, 'src', 'dcalc'),
                        capture_output=True, text=True, timeout=900)
    if bd.returncode != 0: report('mutant %s: builds' % name, False, bd.stderr[-400:]); continue
    env = dict(os.environ, DCALC=os.path.join(bdir, 'dcalc'), DCALC_OUT=os.path.join(d, 'out-m6'))
    rf = subprocess.run([sys.executable, os.path.join(ROOT, 'tests', 'dcalc', 'm6', 'run_m6_gates.py')],
                        cwd=ROOT, env=env, capture_output=True, text=True, timeout=1800)
    with open(os.path.join(d, 'run_m6_gates.out'), 'w') as fh: fh.write(rf.stdout + rf.stderr)
    lines = rf.stdout.splitlines(); nf = sum(l.startswith('FAIL') for l in lines)
    if a is None:
        report('control (unpatched copy): run_m6_gates passes (exit %d, %d FAIL lines)' % (rf.returncode, nf), rf.returncode == 0 and nf == 0, lines[-1:])
        continue
    miss = [g for g in need if not any(l.startswith('FAIL') and g in l for l in lines)]
    report('mutant %s: caught by run_m6_gates (exit %d, %d FAIL lines; required %s)' % (name, rf.returncode, nf, ', '.join(need)),
           rf.returncode != 0 and not miss, miss or lines[-1:])
print('run_wx_transfer_mutants: %s' % ('PASS' if fails == 0 else 'FAIL (%d)' % fails))
sys.exit(1 if fails else 0)

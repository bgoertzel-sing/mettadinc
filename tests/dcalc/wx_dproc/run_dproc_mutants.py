#!/usr/bin/env python3
"""t-2026-12-17-mettadinc-wx-dproc-lawmap: each source mutant must make run_dproc_gates.py fail (a control build of the
unmutated source must pass).  A mutant patches exactly one site of src/dcalc in a scratch copy under
build/dproc_mutants/<name>, builds it (make -j1) and runs the gates against that binary (DCALC).
The order's required mutants: CheckOptimal reports Checked for an inexactly optimal (estimated) policy; Pullback drops
an action; a law leaf's map call evaluated with the wrong argument binding; Families Switch mis-dispatched inside
Coin/Image/Indep (both dispatch sites: families.c elaboration and the law leaf)."""
import os, shutil, subprocess, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, 'build', 'dproc_mutants')
MUTANTS = [
    # (name, file, original text, mutated text)
    ('control', None, None, None),
    ('checkoptimal_estimated', 'stoch_dproc.c', 'if (dc_q_cmp(t, qp) > 0) { wx = x; wa = a; qa = t; }',
     'if (dc_q_cmp(t, dc_q_add(qp, dc_q(1, 1000000000, &ovf), &ovf)) > 0) { wx = x; wa = a; qa = t; }'),   # Checked within 10^-9
    ('checkoptimal_skipped', 'stoch_dproc.c', 'if (dc_q_cmp(t, qp) > 0) { wx = x; wa = a; qa = t; }', 'if (0 && dc_q_cmp(t, qp) > 0) { wx = x; wa = a; qa = t; }'),
    ('pullback_drops_last_action', 'stoch_dproc.c', '    for (int x = 0; x < S->ns; x++) for (int a = 0; a < S->na; a++) {\n        if (dc_q_cmp(S->r[x][a], T->r[h[x]][a]))',
     '    for (int x = 0; x < S->ns; x++) for (int a = 0; a < S->na - 1; a++) {\n        if (dc_q_cmp(S->r[x][a], T->r[h[x]][a]))'),
    ('pullback_policy_first_action', 'stoch_dproc.c', 'for (int x = 0; x < D->ns; x++) pb[x] = pi[h[x]];', 'for (int x = 0; x < D->ns; x++) pb[x] = 0;'),
    ('lawmap_wrong_case_binding', 'stoch.c', 'Sx *b2 = st_subst1(b, H.var[k], H.val[k]);', 'Sx *b2 = st_subst1(b, H.var[k], arg);'),
    ('lawmap_wrong_body_binding', 'stoch.c', 'Sx *b = st_subst1(bo->items[2], bo->items[1]->items[0]->text, arg); r = st_close(b, depth + 1); sx_free(b);',
     'Sx *b = st_subst1(bo->items[2], bo->items[1]->items[0]->text, sx_head_is(arg, "Tuple") && arg->n > 1 ? arg->items[1] : arg); r = st_close(b, depth + 1); sx_free(b);'),
    ('switch_misdispatch_lawleaf', 'stoch.c', 'if (!arm && st_veq(a->items[0], k)) arm = a;', 'if (!arm && !st_veq(a->items[0], k) && !sx_is_sym(a->items[0], "Any")) arm = a;'),
    ('switch_misdispatch_families', 'families.c', 'if (!arm && !strcmp(a->items[0]->text, kb)) arm = a;', 'if (!arm && strcmp(a->items[0]->text, kb) && strcmp(a->items[0]->text, "Any")) arm = a;'),
]
fails = 0
for name, fn, orig, mut in MUTANTS:
    d = os.path.join(OUT, name); shutil.rmtree(d, ignore_errors=True)
    shutil.copytree(os.path.join(ROOT, 'src', 'dcalc'), os.path.join(d, 'src', 'dcalc'))
    if fn:
        p = os.path.join(d, 'src', 'dcalc', fn); s = open(p).read()
        if s.count(orig) != 1: print('FAIL  %s: the site occurs %d times in %s' % (name, s.count(orig), fn)); fails += 1; continue
        open(p, 'w').write(s.replace(orig, mut))
    bdir = os.path.join(d, 'build')
    b = subprocess.run(['make', '-s', '-j1', 'BUILD=' + bdir, os.path.join(bdir, 'dcalc')], cwd=os.path.join(d, 'src', 'dcalc'), capture_output=True, text=True)
    if b.returncode: print('FAIL  %s: build failed: %s' % (name, b.stderr[-300:])); fails += 1; continue
    g = subprocess.run([sys.executable, os.path.join(HERE, 'run_dproc_gates.py')], env=dict(os.environ, DCALC=os.path.join(bdir, 'dcalc')), capture_output=True, text=True, timeout=3600)
    nf = sum(1 for l in g.stdout.splitlines() if l.startswith('FAIL'))
    first = next((l for l in g.stdout.splitlines() if l.startswith('FAIL')), '')
    if name == 'control': ok = g.returncode == 0 and nf == 0; print('%s  control: gates %s' % ('PASS' if ok else 'FAIL', 'pass' if ok else first[:200]))
    else: ok = g.returncode != 0 and nf > 0; print('%s  %s: %d gate FAILs (%s)' % ('PASS' if ok else 'FAIL', name, nf, first[:160]))
    fails += not ok
    shutil.rmtree(os.path.join(d, 'src'), ignore_errors=True)
print('run_dproc_mutants: %d mutants + control: %s' % (len(MUTANTS) - 1, 'PASS' if not fails else 'FAIL (%d)' % fails))
sys.exit(1 if fails else 0)

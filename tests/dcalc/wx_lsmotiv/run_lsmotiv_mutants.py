#!/usr/bin/env python3
"""T-LS-MOTIVATION: each mutant must fail run_lsmotiv.py on the named gate lines.  A mutant patches one site of
src/dcalc in a scratch copy under build/lsmotiv_mutants/<name> (objects copied, so only the patched file is rebuilt).
A control (no patch) must PASS.  Required by the order: inductive step skipped, initial states skipped, search bound
off by one, largest distance from a finite sample, < for <= in the grade, forms admitted in release mode."""
import os, shutil, subprocess, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
CC = os.environ.get('CC', 'gcc'); SRC = os.path.join(ROOT, 'src', 'dcalc'); OUT = os.path.join(ROOT, 'build', 'lsmotiv_mutants')
C, D = 'FAIL  Canary (beyond): ', 'FAIL  Docs ls '
B, I, S = 'ops_symbp.c', 'ops_symimpl.c', 'ops_stats.c'
F_ = '    LraT *F = lra_and(c, dom, lra_lt(c, bound, E));'
GRID = """    if (!lra_is_tuple(x)) { LraT *q[2] = { xh, x };   /* mutant: scalar states only on the grid 0, 1/4, .., 1 */
      for (int j = 0; j < 2; j++) { LraT *g = lra_bool(c, 0);
        for (int k = 0; k <= 4; k++) { DcQ w = { k, 4, NULL }, o = { 1, 1, NULL }; int ov = 0; g = lra_or(c, g, lra_eq(c, q[j], lra_num(c, dc_q_mul(w, o, &ov)))); }
        dom = lra_and(c, dom, g); } }
"""
MUTANTS = [
    ('control', None, None, None, []),
    ('step_skipped', B, 'for (int a = 0; a < p->na; a++) {   /* the step', 'for (int a = p->na; a < p->na; a++) {   /* the step', [C + 'CheckBlockPartition HopWeak']),
    ('init_skipped', B, '        if (!m) initbad = 1; }', '        (void)m; }', [C + 'CheckBlockPartition JumpLow (Of WJump) ->']),
    ('bound_one_more', B, 'if (S->nd[k].depth >= budget)', 'if (S->nd[k].depth >= budget + 1)', [C + 'CheckBlockPartition HopLow (Of WHop) (Budget (Unrollings 3))']),
    ('bound_one_less', B, 'if (S->nd[k].depth >= budget)', 'if (S->nd[k].depth >= budget - 1)', [C + 'CheckBlockPartition HopLow (Of WHop) (Budget (Unrollings 4))']),
    ('finite_sample_sup', I, F_, GRID + F_, [C + 'CheckImplementation Tent (Grade 1 (Rat 499999']),
    ('grade_strict', I, 'lra_lt(c, bound, E)', 'lra_le(c, bound, E)', [C + 'CheckImplementation Tent (Grade 1 (Rat 1 2))', D + '28', D + '30']),
    ('release_admitted', 'api.c', 'if (g_beyond && res && for_nonsym_refusal(res)) {', 'if (res && for_nonsym_refusal(res)) {', ['FAIL  Release fixture (release)']),
    ('cti_as_refuted', B, 'initbad || o.cti >= 0 || unk || unreached >= 0 ? "Unknown" : "Conditional"', 'o.cti >= 0 ? "Refuted" : initbad || unk || unreached >= 0 ? "Unknown" : "Conditional"', [C + 'CheckBlockPartition TrapLow']),
    ('partition_as_checked', B, '|| unk || unreached >= 0 ? "Unknown" : "Conditional"', '|| unk || unreached >= 0 ? "Unknown" : "Checked"', [C + 'CheckBlockPartition MixLow', D + '27']),
    ('grade_as_checked', I, 'rc == 0 ? "Conditional"', 'rc == 0 ? "Checked"', [C + 'CheckImplementation Twice (Grade 2 0)', D + '28', D + '30']),
    ('constancy_skipped', B, 'for (int i = 0; i < p->nb; i++) for (int q = 0; q < p->nq; q++) {\n        x = NEWX()', 'for (int i = 0; i < p->nb; i++) for (int q = p->nq; q < p->nq; q++) {\n        x = NEWX()', [C + 'CheckBlockPartition Fine']),
    ('disjointness_skipped', B, 'for (int j = i + 1; j < p->nb; j++) {', 'for (int j = p->nb; j < p->nb; j++) {', [C + 'CheckBlockPartition Twin']),
    ('stability_skipped', B, 'for (int i = 0; i < p->nb; i++) for (int a = 0; a < p->na; a++) {\n        x = NEWX()', 'for (int i = 0; i < p->nb; i++) for (int a = p->na; a < p->na; a++) {\n        x = NEWX()', [C + 'CheckBlockPartition Split']),
    ('coverage_skipped', B, 'lra_and(c, in_scope(p, x), lra_not(c, u))', 'lra_and(c, lra_bool(c, 0), lra_not(c, u))', [C + 'CheckBlockPartition Hole']),
    ('pairs_ignored', I, '    if (pairs) {', '    if (0) {', [C + 'CheckImplementation Tent (Grade 1 (Rat 1 2))']),
    ('fm2_keeps_loosest', S, '    int c = dc_q_cmp(y->k, x->k); if (c) return c;', '    int c = dc_q_cmp(x->k, y->k); if (c) return c;', ['FAIL  fm2: ']),
    ('name_special_case', B, '    else res = partition(p, budget);', '    else if (!strcmp(p->pn, "SafeFloor")) res = result("Conditional", mn, "special-cased");\n    else res = partition(p, budget);', ['FAIL  Names: ', D + '27']),
]
fails = 0
def report(name, ok, det=''):
    global fails
    print('%s  %s%s' % ('PASS' if ok else 'FAIL', name, '' if ok else '  :: %s' % (det,)), flush=True)
    if not ok: fails += 1
only = sys.argv[1:]
for name, fn, a, b, need in MUTANTS:
    if only and name not in only: continue
    d = os.path.join(OUT, name); shutil.rmtree(d, ignore_errors=True)
    shutil.copytree(SRC, os.path.join(d, 'src', 'dcalc')); shutil.copytree(os.path.join(ROOT, 'registry'), os.path.join(d, 'registry'))
    os.makedirs(os.path.join(d, 'build'))
    for f in os.listdir(os.path.join(ROOT, 'build', 'dcalc')):
        if f.endswith('.o'): shutil.copy2(os.path.join(ROOT, 'build', 'dcalc', f), os.path.join(d, 'build', f))
    if fn:
        f = os.path.join(d, 'src', 'dcalc', fn); s = open(f).read()
        if s.count(a) != 1: report('mutant %s: patch site in %s found exactly once' % (name, fn), False, s.count(a)); continue
        open(f, 'w').write(s.replace(a, b))
    bd = subprocess.run(['make', '-s', 'CC=' + CC, 'BUILD=' + os.path.join(d, 'build')], cwd=os.path.join(d, 'src', 'dcalc'), capture_output=True, text=True, timeout=1800)
    if bd.returncode != 0: report('mutant %s: builds' % name, False, bd.stderr[-400:]); continue
    env = dict(os.environ, DCALC_LM_DC=os.path.join(d, 'build', 'dcalc'), DCALC_LM_ROOT=d)
    rf = subprocess.run([sys.executable, os.path.join(ROOT, 'tests', 'dcalc', 'wx_lsmotiv', 'run_lsmotiv.py')], cwd=ROOT, env=env, capture_output=True, text=True, timeout=3600)
    with open(os.path.join(d, 'run_lsmotiv.out'), 'w') as fh: fh.write(rf.stdout + rf.stderr)
    lines = rf.stdout.splitlines()
    if fn is None: report('control (unpatched copy): run_lsmotiv PASS (exit %d)' % rf.returncode, rf.returncode == 0, lines[-1:]); continue
    miss = [g for g in need if not any(l.startswith(g) for l in lines)]
    report('mutant %s (%s): caught by run_lsmotiv (exit %d, %d FAIL lines; required %s)' % (name, fn, rf.returncode, sum(l.startswith('FAIL') for l in lines), '; '.join(x[6:] for x in need)),
           rf.returncode != 0 and not miss, miss or lines[-1:])
print('run_lsmotiv_mutants: %s' % ('PASS' if fails == 0 else 'FAIL (%d)' % fails))
sys.exit(1 if fails else 0)

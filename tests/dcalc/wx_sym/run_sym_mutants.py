#!/usr/bin/env python3
"""t-2026-12-16-mettadinc-wx-sym Do 4: source mutants of T-SYM must fail run_sym_gates.py.
Each mutant patches src/dcalc/ops_sym.c (each site found exactly once) in a scratch copy under build/sym_mutants/<name>,
builds it there, and runs the gates against it; the control (no patch) must pass them.  Mutants:
  proj_limit_widened       SYM_NOW_PROJ_MAXW silently 30 -> 31 (a 31-bit projection is answered)
  cone_limit_widened       SYM_CONE_ENUM_MAXW silently 18 -> 20 (a 20-bit cone is enumerated)
  img_limit_widened        SYM_IMG_MAXMOVE silently 12 -> 20 (a 20-bit image is taken)
  reach_cone_check_skipped the obligation that the reach machine preserves the cone is skipped
  reach_scope_dropped      the cone quotient on a reach carrier is computed on all configurations
  reach_fixpoint_skipped   the discrete count on a reach carrier is taken over all words
  proof_skipped_proj       InduceExact/Defects on a projection: Checked with a Proof that was never produced
  proof_skipped_cone       the cone quotient: Checked with a Proof that was never produced
  proof_skipped_readoff    a read-off test: Checked with a Proof that was never produced
  beh_checked_unproved     a behavioral claim past the partition with no refuting word is answered Checked
Usage: run_sym_mutants.py [name ...]  (default: all).  Prints PASS/FAIL per case; exit 1 on any FAIL."""
import os, sys, shutil, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
SRC = os.path.join(ROOT, 'src', 'dcalc'); OUT = os.path.join(ROOT, 'build', 'sym_mutants'); CC = os.environ.get('CC', 'gcc')
S = 'ops_sym.c'
MUTANTS = [
    ('control', []),
    ('proj_limit_widened', [(S, '#define SYM_NOW_PROJ_MAXW 30', '#define SYM_NOW_PROJ_MAXW 31')]),
    ('cone_limit_widened', [(S, '#define SYM_CONE_ENUM_MAXW 18', '#define SYM_CONE_ENUM_MAXW 20')]),
    ('img_limit_widened', [(S, '#define SYM_IMG_MAXMOVE 12', '#define SYM_IMG_MAXMOVE 20')]),
    ('reach_cone_check_skipped', [(S, 'if (R && cone_of(bm, W, ob, 0, rav, R->nact, cone) != cone)', 'if (0 && R && cone_of(bm, W, ob, 0, rav, R->nact, cone) != cone)')]),
    ('reach_scope_dropped', [(S, '    } else memset(mask, 1, n);', '    }\n    memset(mask, 1, n);')]),
    ('reach_fixpoint_skipped', [(S, 'DcBdd Rch = word_bdd(E, st), fr = Rch;', 'DcBdd Rch = 1, fr = 0;')]),
    ('proof_skipped_proj', [(S, 'if (sym_cnf_induce(&cn, S, M, pv, ew, ind || !du, ind || !dn, &goal) == 0) pr = sym_prove(&cn, goal, pdg, why, sizeof why);',
                                'if (sym_cnf_induce(&cn, S, M, pv, ew, ind || !du, ind || !dn, &goal) == 0) pr = 1;')]),
    ('proof_skipped_cone', [(S, 'if (sym_cnf_induce(&cn, S, pass ? R : M, pv, K, 1, !pass, &goal) == 0) pr = sym_prove(&cn, goal, pdg, why2, sizeof why2);',
                                'if (sym_cnf_induce(&cn, S, pass ? R : M, pv, K, 1, !pass, &goal) == 0) pr = 1;')]),
    ('proof_skipped_readoff', [(S, 'if (sym_cnf_readoff(&cn, S, M, &tests[j], pv[j], neg[j], &goal) == 0) pr = sym_prove(&cn, goal, pdg, wy, sizeof wy);',
                                   'if (sym_cnf_readoff(&cn, S, M, &tests[j], pv[j], neg[j], &goal) == 0) pr = 1;')]),
    # review 1 F1: observations proved even when Current is attained (the false 'solver disagrees' refusal)
    ('defects_obs_always', [(S, 'ind || !du, ind || !dn, &goal)', 'ind || !du, 1, &goal)')]),
    # review 1 F2: the discrete quotient on a cone narrower than the carrier without (or with a faked) cone proof
    ('discrete_cone_proof_dropped', [(S, 'if (pr == 1 && K < S->car[M->states].width) {', 'if (0) {')]),
    ('discrete_cone_proof_skipped', [(S, 'if (sym_cnf_induce(&cn, S, pass ? R : M, pv, K, 1, !pass, &goal) == 0) pr = sym_prove(&cn, goal, pdg, wy, sizeof wy);',
                                         'if (sym_cnf_induce(&cn, S, pass ? R : M, pv, K, 1, !pass, &goal) == 0) pr = 1;')]),
    ('beh_checked_unproved', [(S, 'if (!wb) { sx_free(claim); sx_free(subj);',
                                  'if (!wb) return dc_envelope_scoped(m, VERDICT_HOLDS, 1, claim, subj, dc_form("Value", NULL), dc_form("Evidence", NULL), NULL, &sc);\n        if (0) { sx_free(claim); sx_free(subj);')]),
]
fails = 0
def report(name, ok, det=''):
    global fails; fails += 0 if ok else 1
    print('%s  %s%s' % ('PASS' if ok else 'FAIL', name, '' if ok else '  :: %s' % (det,)), flush=True)
def one(name, sites):
    d = os.path.join(OUT, name); shutil.rmtree(d, ignore_errors=True)
    shutil.copytree(SRC, os.path.join(d, 'src', 'dcalc'), ignore=shutil.ignore_patterns('*.o', '*.a'))
    for site in sites:
        fn, a, b = site
        f = os.path.join(d, 'src', 'dcalc', fn); s = open(f).read()
        if s.count(a) != 1: return False, 'patch site found %d times: %r' % (s.count(a), a[:70])
        s = s.replace(a, b)
        open(f, 'w').write(s)
    bdir = os.path.join(d, 'build')
    bd = subprocess.run(['make', '-s', 'CC=' + CC, 'BUILD=' + bdir, os.path.join(bdir, 'dcalc')], cwd=os.path.join(d, 'src', 'dcalc'),
                        capture_output=True, text=True, timeout=900)
    if bd.returncode != 0: return False, 'build failed: ' + bd.stderr[-300:]
    g = subprocess.run([sys.executable, os.path.join(HERE, 'run_sym_gates.py')], env=dict(os.environ, DCALC=os.path.join(bdir, 'dcalc')),
                       capture_output=True, text=True, timeout=3600)
    failed = [l for l in g.stdout.splitlines() if l.startswith('FAIL')]
    if name == 'control': return g.returncode == 0 and not failed, 'control gates: rc %d, %s' % (g.returncode, failed[:3])
    return g.returncode == 1 and bool(failed), 'gates rc %d; first FAIL: %s' % (g.returncode, failed[:1])
only = set(sys.argv[1:])
for name, sites in MUTANTS:
    if only and name not in only: continue
    ok, det = one(name, sites)
    report('%s %s' % (name, 'gates pass' if name == 'control' else 'caught by the gates'), ok, det)
    if ok and name != 'control': print('      ' + det, flush=True)
n = len([m for m in MUTANTS if not only or m[0] in only])
print('run_sym_mutants: %d cases (1 control + %d mutants): %s' % (n, n - 1, 'PASS' if not fails else 'FAIL'))
sys.exit(1 if fails else 0)

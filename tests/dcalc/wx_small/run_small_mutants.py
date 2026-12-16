#!/usr/bin/env python3
"""t-2026-12-16-mettadinc-wx-small Do 5: source mutants of T-SMALL must fail run_small_gates.py.
Each mutant patches src/dcalc (each site found exactly once) in a scratch copy under build/small_mutants/<name>, builds
it there, and runs the gates against it; the control (no patch) must pass them.  Mutants:
  bare_nonrep_accepted     admission and engine both take a non-Representation name as the first Representation
  wrong_carrier            a bare Representation is induced on another machine's states (and the Encode guard is off)
  output_induced_accepted  an (Output D Representation) from an induced machine (an ExactAbstraction) is admitted
  bare_answered_in_release the bare form is evaluated in release too (Do 2 follow-up undone)
  output_needs_hyperseed   InduceExact (Output D Representation) again needs (Use Hyperseed) beyond release (Do 3 undone)
  cases_row_reason_dropped a Cases-row refusal prints only the logic reason (the BitVectors reason is dropped; Do 4b undone)
  body_eq_reason_dropped   a Body map's Eq width mismatch is no longer named (Do 4b undone)
Usage: run_small_mutants.py [name ...]  (default: all).  Prints PASS/FAIL per case; exit 1 on any FAIL."""
import os, sys, shutil, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
SRC = os.path.join(ROOT, 'src', 'dcalc'); OUT = os.path.join(ROOT, 'build', 'small_mutants'); CC = os.environ.get('CC', 'gcc')
A, P, I, M = 'admit.c', 'ops_approx.c', 'ops_induce.c', 'model.c'
MUTANTS = [
    ('control', []),
    ('bare_nonrep_accepted', [(A, 'if (!kind_ok(kinds, NULL, rt)) cerr(', 'if (0) cerr('),
                              (A, 'if (!kind_ok(kinds, d->kind, NULL)) cerr(', 'if (0) cerr('),
                              (P, '        if (bare < 0) {\n            if (dc_declared_unsupported(m, nm))',
                                  '        if (bare < 0) bare = 0;\n        if (bare < 0) {\n            if (dc_declared_unsupported(m, nm))')]),
    ('wrong_carrier', [(P, 'dn = nm; mi = R->machine;', 'dn = nm; mi = R->machine == 0 ? 1 : R->machine;'),
                       (P, 'if (R->encode < 0 || m->map[R->encode].from != m->mach[mi].states)', 'if (R->encode < 0)')]),
    ('output_induced_accepted', [(A, '        if (!ft) {\n            const Sx *fs = rt ?', '        if (!ft && 0) {\n            const Sx *fs = rt ?')]),
    ('bare_answered_in_release', [(P, 'if (o->kind == SX_SYM && !dc_eval_beyond_release()) {', 'if (0) {')]),
    ('output_needs_hyperseed', [(I, 'if ((m->hyperseed || dc_eval_beyond_release()) && q->n >= 2', 'if ((m->hyperseed) && q->n >= 2')]),
    ('cases_row_reason_dropped', [(M, 'nm, j - 1, xs, logic_why[0] ? logic_why : bv_why);', 'nm, j - 1, xs, logic_why);')]),
    ('body_eq_reason_dropped', [(M, 'else if (ok == 4 && (logic_why[0] || bv_why[0])) fail(err, es, "Map %s: Body on %s: %s", nm, xs, logic_why[0] ? logic_why : bv_why);',
                                   'else if (ok == 4 && bv_why[0]) fail(err, es, "Map %s: Body on %s: %s", nm, xs, bv_why);')]),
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
    g = subprocess.run([sys.executable, os.path.join(HERE, 'run_small_gates.py')], env=dict(os.environ, DCALC=os.path.join(bdir, 'dcalc')),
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
print('run_small_mutants: %d cases (1 control + %d mutants): %s' % (n, n - 1, 'PASS' if not fails else 'FAIL'))
sys.exit(1 if fails else 0)

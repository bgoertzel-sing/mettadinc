#!/usr/bin/env python3
"""t-2026-12-20-mettadinc-wx-mg-lowering step 4: each mutant must fail run_mg_lowering.py on the named gate lines.
A mutant patches src/dcalc/{model.c,families.c} in a scratch copy under build/mg_mutants/<name>, builds it, and runs
run_mg_lowering.py against that binary (DCALC_MG_DC).  A control (no patch) must PASS, so a caught mutant is caught by
its patch, not by the harness.  Mutants (order Do 4): And->Or, Not dropped, wrong parameter binding, Bool polarity flip,
release admits the forms (L1, L2, L3 each)."""
import os, shutil, subprocess, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
CC = os.environ.get('CC', 'gcc')
SRC = os.path.join(ROOT, 'src', 'dcalc')
OUT = os.path.join(ROOT, 'build', 'mg_mutants')
C, R, D = 'FAIL  Canary (--beyond-release): ', 'FAIL  Release guard (release): ', 'FAIL  Docs mg '
LOGIC = 'if (!strcmp(h, "Not")) acc = !t; else if (!strcmp(h, "And")) acc = acc && t; else acc = acc || t;'
MG = 'static int mg_beyond(const DcModule *m) { return !strcmp(m->profile, "Crisp") && dc_eval_beyond_release(); }'
MUTANTS = [
    ('control', [], []),
    ('and_to_or', [('model.c', LOGIC, 'if (!strcmp(h, "Not")) acc = !t; else acc = acc || t;')],
     [C + '(CheckNow BothAsNag)', C + 'BothMemory', D + '63 ']),
    ('not_dropped', [('model.c', LOGIC, 'if (!strcmp(h, "Not")) acc = t; else if (!strcmp(h, "And")) acc = acc && t; else acc = acc || t;')],
     [C + '(CheckNow OldOpenForBoth)', C + 'OldOpenMemory']),
    ('wrong_param_binding', [('families.c', '\n                e2.var[e2.n] = v->text; e2.val[e2.n] = av[i]; e2.n++;',
                              '\n                e2.var[e2.n] = v->text; e2.val[e2.n] = en->n > 1 ? (Sx *)en->items[1] : av[i]; e2.n++;'),
                             ('families.c', '\n            e2.var[e2.n] = v->text; e2.val[e2.n] = av[i]; e2.n++;',
                              '\n            e2.var[e2.n] = v->text; e2.val[e2.n] = (b && en && en->n > 1) ? (Sx *)en->items[1] : av[i]; e2.n++;')],
     [C + '(CheckNow OpenForClo)', D + '15 ']),
    ('bool_polarity_flip', [('model.c', 'static int bool_of(const Sx *v) { return sx_is_sym(v, "True") ? 1 : sx_is_sym(v, "False") ? 0 : -1; }',
                             'static int bool_of(const Sx *v) { return sx_is_sym(v, "True") ? 0 : sx_is_sym(v, "False") ? 1 : -1; }')],
     [C + '(CheckNow OldOpenForBoth)', C + 'BothMemory', C + 'AntiMemory']),
    ('release_admits_L1_L3', [('model.c', MG, 'static int mg_beyond(const DcModule *m) { return !strcmp(m->profile, "Crisp"); }')],
     [R + 'BothMemory', R + 'AntiMemory', R + '(CheckNow StAsOpen)']),
    ('release_admits_L2', [('model.c', 'builtin_bool && !dc_eval_beyond_release()) {', 'builtin_bool && 0) {')],
     [R + '(CheckNow OpenAsOpen)']),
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
    env = dict(os.environ, DCALC_MG_DC=os.path.join(d, 'build'))
    rf = subprocess.run([sys.executable, os.path.join(ROOT, 'tests', 'dcalc', 'mg_lowering', 'run_mg_lowering.py')],
                        cwd=ROOT, env=env, capture_output=True, text=True, timeout=3600)
    with open(os.path.join(d, 'run_mg_lowering.out'), 'w') as fh: fh.write(rf.stdout + rf.stderr)
    lines = rf.stdout.splitlines()
    if not patches:
        report('control (unpatched copy): run_mg_lowering PASS (exit %d)' % rf.returncode, rf.returncode == 0, lines[-1:]); continue
    miss = [g for g in need if not any(l.startswith(g) for l in lines)]
    report('mutant %s: caught by run_mg_lowering (exit %d, %d FAIL lines; named gates %s)' % (name, rf.returncode, sum(l.startswith('FAIL') for l in lines) - 1, need),
           rf.returncode != 0 and not miss, 'missing %s' % miss)
print('%s  mg_lowering mutants: %d failing' % ('PASS' if not fails else 'FAIL', fails))
sys.exit(1 if fails else 0)

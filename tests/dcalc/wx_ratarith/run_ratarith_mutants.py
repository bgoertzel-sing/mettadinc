#!/usr/bin/env python3
"""t-2026-12-17-mettadinc-wx-ratarith step 3: each mutant must fail run_ratarith.py on the named gate lines.
Source mutants patch exactly one site of src/dcalc/model.c or admit.c in a scratch copy under
build/ratarith_mutants/<name>, build it, and run run_ratarith.py against that binary (DCALC_RATARITH_DC) and tree
(DCALC_RATARITH_ROOT).  Registry mutants edit a copy of a registry JSON only (static agreement).  A control (no
patch) must PASS, so a failing mutant is caught by its patch, not by the harness."""
import os, shutil, subprocess, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
CC = os.environ.get('CC', 'gcc')
SRC = os.path.join(ROOT, 'src', 'dcalc')
OUT = os.path.join(ROOT, 'build', 'ratarith_mutants')
VB = 'FAIL  Values (--beyond-release): '
AG = 'FAIL  Agree: '
FLT = '(double)u.n / u.d %s (double)v.n / v.d'
MUTANTS = [
    # (name, file, original text, mutated text, gate prefixes that must FAIL); file None = control
    ('control', None, None, None, []),
    ('float_le', 'model.c', 'else if (!strcmp(h, "Le")) out = sx_sym(dc_rat_cmp(u, v) <= 0 ?',
     'else if (!strcmp(h, "Le")) out = sx_sym(' + FLT % '<=' + ' ?', [VB + 'RLE']),
    ('float_lt', 'model.c', 'else if (!strcmp(h, "Lt")) out = sx_sym(dc_rat_cmp(u, v) < 0 ?',
     'else if (!strcmp(h, "Lt")) out = sx_sym(' + FLT % '<' + ' ?', [VB + 'RLT']),
    ('float_min', 'model.c', 'out = ratar_val(dc_rat_min(u, v));', 'out = ratar_val(' + FLT % '<=' + ' ? u : v);', [VB + 'RMN']),
    ('float_max', 'model.c', 'out = ratar_val(dc_rat_max(u, v));', 'out = ratar_val(' + FLT % '>=' + ' ? u : v);', [VB + 'RMX']),
    # non-normalised rationals: a Rat literal kept as written, and a carrier element kept as written
    ('rat_literal_not_normalised', 'model.c', 'else { DcRat r = dc_rat(p, q, &ovf);', 'else { DcRat r = { p, q };', [VB + 'RMN', VB + 'RLE', VB + 'RMX']),
    ('enum_element_not_canonical', 'model.c', 'Sx *el = m->ratarith && ratel ? ratar_val(rq) :', 'Sx *el = m->ratarith && ratel ? sx_copy(body->items[i + 1]) :', [VB + 'RMN']),
    ('div_by_zero_answered', 'model.c',
     '{ logic_bad(ok, 4, "RationalArith: (Div %s %s) divides by zero, which has no value", xs, ys); out = sx_sym("?"); }',
     '{ out = sx_sym("0"); }', [VB + 'RDZ']),
    ('rat_zero_denominator_answered', 'model.c',
     '{ logic_bad(ok, 4, "RationalArith: (Rat %s 0) has denominator zero, so it is no rational", xs); out = sx_sym("?"); }',
     '{ out = sx_sym("0"); }', [VB + 'RZD']),
    # registry and M4_LIBS disagree, both ways; and the library moved into release 1
    ('m4libs_without_ratarith', 'admit.c', '"Monitors", "RationalArith", "Statistics", NULL }', '"Monitors", "Statistics", NULL }',  # wx-stats: site moved (Statistics appended)
     [AG + 'RationalArith in admit.c M4_LIBS', VB + 'RLT']),
    ('registry_without_ratarith', 'registry/beyond/mettadinc_registry_beyond.json', '  "RationalArith": {', '  "RationalArithX": {',
     [AG + 'every M4_LIBS library is a library of registry/beyond']),
    ('first_release_with_ratarith', 'registry/mettadinc_registry.json', '  "libraries": [\n   "Core",\n   "GradedKernels",',
     '  "libraries": [\n   "RationalArith",\n   "Core",\n   "GradedKernels",', [AG + 'RationalArith not in registry/mettadinc_registry.json first_release']),
]
fails = 0
def report(name, ok, det=''):
    global fails
    print('%s  %s%s' % ('PASS' if ok else 'FAIL', name, '' if ok else '  :: %s' % (det,)))
    if not ok: fails += 1
only = sys.argv[1:]
for name, fn, a, b, need in MUTANTS:
    if only and name not in only: continue
    d = os.path.join(OUT, name); shutil.rmtree(d, ignore_errors=True)
    shutil.copytree(SRC, os.path.join(d, 'src', 'dcalc'), ignore=shutil.ignore_patterns('*.o', '*.a'))
    shutil.copytree(os.path.join(ROOT, 'registry'), os.path.join(d, 'registry'))
    if fn:
        f = os.path.join(d, fn) if fn.startswith('registry/') else os.path.join(d, 'src', 'dcalc', fn)
        s = open(f).read()
        if s.count(a) != 1: report('mutant %s: patch site in %s found exactly once' % (name, fn), False, s.count(a)); continue
        open(f, 'w').write(s.replace(a, b))
    bdir = os.path.join(ROOT, 'build', 'dcalc')
    if fn is None or not fn.startswith('registry/'):
        bd = subprocess.run(['make', '-s', 'CC=' + CC, 'BUILD=' + os.path.join(d, 'build')], cwd=os.path.join(d, 'src', 'dcalc'),
                            capture_output=True, text=True, timeout=900)
        if bd.returncode != 0: report('mutant %s: builds' % name, False, bd.stderr[-400:]); continue
        bdir = os.path.join(d, 'build')
    env = dict(os.environ, DCALC_RATARITH_DC=bdir, DCALC_RATARITH_ROOT=d)
    rf = subprocess.run([sys.executable, os.path.join(ROOT, 'tests', 'dcalc', 'wx_ratarith', 'run_ratarith.py')],
                        cwd=ROOT, env=env, capture_output=True, text=True, timeout=900)
    with open(os.path.join(d, 'run_ratarith.out'), 'w') as fh: fh.write(rf.stdout + rf.stderr)
    lines = rf.stdout.splitlines()
    if fn is None:
        report('control (unpatched copy): run_ratarith PASS (exit %d)' % rf.returncode, rf.returncode == 0, lines[-1:]); continue
    miss = [g for g in need if not any(l.startswith(g) for l in lines)]
    report('mutant %s (%s): caught by run_ratarith (exit %d, %d FAIL lines; required %s)'
           % (name, fn, rf.returncode, sum(l.startswith('FAIL') for l in lines), '; '.join(x[6:] for x in need)),
           rf.returncode != 0 and not miss, miss or (lines[-1:] if lines else ''))
print('run_ratarith_mutants: %s' % ('PASS' if fails == 0 else 'FAIL (%d)' % fails))
sys.exit(1 if fails else 0)

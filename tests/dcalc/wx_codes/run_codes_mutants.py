#!/usr/bin/env python3
"""t-2026-12-29-mettadinc-ex1-fewest-codes: each mutant must fail run_codes.py on the named gate lines (same harness as
wx_weakest/run_weakest_mutants.py: scratch copy under build/codes_mutants/<name>, DCALC_WX_DC, canary only).
The control (no patch) must PASS.  Required by the order: objective ignored, family ignored, a count off by one, the
forms admitted in release mode; added: bound taken strictly, search stopped one code early, refutation not run, the
solver-only refutation answered Checked, a configured but wrongly pinned checker treated as absent."""
import os, shutil, subprocess, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
CC = os.environ.get('CC', 'gcc')
SRC = os.path.join(ROOT, 'src', 'dcalc')
OUT = os.path.join(ROOT, 'build', 'codes_mutants')
CB, CR = 'FAIL  Canary (--beyond-release): ', 'FAIL  Canary (release): '
MUTANTS = [
    ('control', [], []),
    ('objective_ignored', [('ops_weakest.c', 'hobj = 1; codes = sx_is_sym(f->items[1], "Codes"); continue; }', 'hobj = 1; continue; }')],
     [CB + 'StarCodes Checked, 4 codes', CB + 'GridTied Checked']),
    ('family_ignored', [('ops_weakest.c', 'mi, bound, g, gtxt, law, fam);', 'mi, bound, g, gtxt, law, NULL);')],
     [CB + 'GridTied Checked', CB + 'GridRound Checked', CB + 'FamilyOther InvalidInput']),
    ('count_off_by_one', [('ops_codes.c', 'dc_form("Codes", dc_int(k), NULL), NULL);\n    Sx *par', 'dc_form("Codes", dc_int(k + 1), NULL), NULL);\n    Sx *par')],
     [CB + 'StarCodes Checked, 4 codes', CB + 'StarCodes replay', CB + 'GridTied Checked']),
    ('stop_one_early', [('ops_codes.c', 'while (k > nc) {', 'while (k > nc + 1) {')], [CB + 'RingCodes replay']),
    ('no_refutation', [('ops_codes.c', 'r = dc_sym_color_refute((int)n, cf, clq, nc, k - 1, dg, &nv, &ncl, why, sizeof why);', 'r = 1;')],
     [CB + 'RingCodes replay']),
    ('bound_strict', [('ops_codes.c', 'cf[i] = dc_rat_cmp(bf[i], bound) > 0; }', 'cf[i] = dc_rat_cmp(bf[i], bound) >= 0; }')],
     [CB + 'StarCodes Checked, 4 codes', CB + 'GridTied Checked']),
    ('conditional_as_checked', [('ops_codes.c', 'if (refuted && cond && dc_sym_solver_conditional(res, dg))', 'if (0)')],
     [CB.replace('Canary (--beyond-release): ', '') + 'Solver only (pinned CaDiCaL, no checker): RingCodes Conditional']),
    ('checker_pin_ignored', [('ops_sym.c', 'if (!cad || !ps || penv("DCALC_CAKE_LPR")) return 0;', 'if (!cad || !ps) return 0;')],
     ['FAIL  Checker configured with a wrong pin: RingCodes Unsupported']),
    ('release_admitted', [('ops_weakest.c', 'if (bey && sx_head_is(f, "Objective")', 'if (sx_head_is(f, "Objective")'),
                          ('ops_weakest.c', 'if (bey && sx_head_is(f, "Family")', 'if (sx_head_is(f, "Family")')],
     [CR + 'every Codes, Weakness and Family form refused']),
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
    env = dict(os.environ, DCALC_WX_DC=os.path.join(d, 'build'), DCALC_WX_NODOCS='1')
    rf = subprocess.run([sys.executable, os.path.join(ROOT, 'tests', 'dcalc', 'wx_codes', 'run_codes.py')],
                        cwd=ROOT, env=env, capture_output=True, text=True, timeout=3600)
    with open(os.path.join(d, 'run_codes.out'), 'w') as fh: fh.write(rf.stdout + rf.stderr)
    lines = rf.stdout.splitlines()
    if not patches:
        report('control (unpatched copy): run_codes PASS (exit %d)' % rf.returncode, rf.returncode == 0, lines[-1:]); continue
    miss = [g for g in need if not any(l.startswith(g) for l in lines)]
    report('mutant %s: caught by run_codes (exit %d, %d FAIL lines; required %s)'
           % (name, rf.returncode, sum(l.startswith('FAIL') for l in lines), '; '.join(x[6:] for x in need)),
           rf.returncode != 0 and not miss, 'missing: %s' % miss)
print('run_codes_mutants: %s' % ('PASS' if not fails else 'FAIL (%d)' % fails))
sys.exit(1 if fails else 0)

#!/usr/bin/env python3
"""t-2026-12-22-mettadinc-wx-ex1-weakest step 4: each mutant must fail run_weakest.py on the named gate lines.
A mutant patches src/dcalc/{ops_weakest.c,ops_approx.c} in a scratch copy under build/weakest_mutants/<name>,
builds it, and runs run_weakest.py against that binary (DCALC_WX_DC) with DCALC_WX_NODOCS=1 (canary only).
A control (no patch) must PASS, so a failing mutant is caught by its patch, not by the harness.
Required by the order: Greedy answered by the exhaustive search (the canary is a hand-built case where they
disagree); a wrong tie-break; Radius with the wrong defect kind; Radius off by one at the bound; the forms
admitted in release mode."""
import os, shutil, subprocess, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
CC = os.environ.get('CC', 'gcc')
SRC = os.path.join(ROOT, 'src', 'dcalc')
OUT = os.path.join(ROOT, 'build', 'weakest_mutants')
CB, CR = 'FAIL  Canary (--beyond-release): ', 'FAIL  Canary (release): '
MUTANTS = [
    ('control', [], []),
    ('greedy_as_exhaustive', [('ops_weakest.c', '{ greedy = 1; hs = 1; continue; }', '{ hs = 1; continue; }')],
     [CB + 'GreedyL Checked', CB + 'GreedyL = oracle greedy()']),
    ('wrong_tiebreak', [('ops_weakest.c', 'if (dc_rat_cmp(d, bound) <= 0 && gain > bg)', 'if (dc_rat_cmp(d, bound) <= 0 && gain >= bg)')],
     [CB + 'GreedyL Checked', CB + 'GreedyL = oracle greedy()']),
    ('radius_as_behavioral', [('ops_weakest.c', '{ radius = 1; hk = 1; continue; }', '{ hk = 1; continue; }')],
     [CB + 'CentersP Checked', CB + 'ColdCenters Checked']),
    ('radius_defect_diameter', [('ops_weakest.c', 'lab[x] = cen[b]; defect = dc_rat_max(defect, bf[x * n + cen[b]]);',
                                 'lab[x] = cen[b]; for (size_t y = 0; y < x; y++) if (lab[y] == cen[b]) defect = dc_rat_max(defect, bf[x * n + y]);')],
     [CB + 'CentersP Checked', CB + 'ColdCenters Checked']),
    ('radius_off_by_one', [('ops_weakest.c', 'wi[i] = dc_rat_cmp(bf[i], bound) <= 0;', 'wi[i] = dc_rat_cmp(bf[i], bound) < 0;')],
     [CB + 'CentersP Checked']),
    ('release_admitted', [('ops_weakest.c', 'if (bey && !strcmp(f->items[1]->text, "Radius"))', 'if (!strcmp(f->items[1]->text, "Radius"))'),
                          ('ops_weakest.c', 'if (bey && !strcmp(f->items[1]->text, "Greedy"))', 'if (!strcmp(f->items[1]->text, "Greedy"))'),
                          ('ops_weakest.c', 'for (size_t i = 2; bey && i < q->n; i++)', 'for (size_t i = 2; i < q->n; i++)'),
                          ('ops_approx.c', 'if (dc_eval_beyond_release() && sx_head_is(s, "Choose") && s->n == 2 && sx_head_is(s->items[1], "Output")',
                           'if (sx_head_is(s, "Choose") && s->n == 2 && sx_head_is(s->items[1], "Output")')],
     [CR + 'GreedyL Unsupported', CR + 'CentersP Unsupported']),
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
    rf = subprocess.run([sys.executable, os.path.join(ROOT, 'tests', 'dcalc', 'wx_weakest', 'run_weakest.py')],
                        cwd=ROOT, env=env, capture_output=True, text=True, timeout=3600)
    with open(os.path.join(d, 'run_weakest.out'), 'w') as fh: fh.write(rf.stdout + rf.stderr)
    lines = rf.stdout.splitlines()
    if not patches:
        report('control (unpatched copy): run_weakest PASS (exit %d)' % rf.returncode, rf.returncode == 0, lines[-1:]); continue
    miss = [g for g in need if not any(l.startswith(g) for l in lines)]
    report('mutant %s: caught by run_weakest (exit %d, %d FAIL lines; required %s)'
           % (name, rf.returncode, sum(l.startswith('FAIL') for l in lines), '; '.join(x[6:] for x in need)),
           rf.returncode != 0 and not miss, 'missing: %s' % miss)
print('run_weakest_mutants: %s' % ('PASS' if not fails else 'FAIL (%d)' % fails))
sys.exit(1 if fails else 0)

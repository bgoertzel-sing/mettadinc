#!/usr/bin/env python3
"""t-2026-12-20-mettadinc-wx-ex3-graded step 4: each mutant must fail run_ex3graded.py on the named gate lines.
A mutant patches one or more sites of src/dcalc/{ops_transfers.c,admit.c} in a scratch copy under
build/ex3graded_mutants/<name>, builds it, and runs run_ex3graded.py against that binary (DCALC_EG_DC) and tree
(DCALC_EG_ROOT).  A control (no patch) must PASS.
Required by the order: tolerance treated as crisp (a graded degree rounded to 0/1); tolerance applied to the wrong member;
gauge taken from the wrong member; a float in place of an exact rational; the forms admitted in release mode.
Also: the old ExpectedReward distance; a gauge copied along the edges instead of transported; a document name
special-cased."""
import os, shutil, subprocess, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
CC = os.environ.get('CC', 'gcc')
SRC = os.path.join(ROOT, 'src', 'dcalc')
OUT = os.path.join(ROOT, 'build', 'ex3graded_mutants')
CB, CR, EX, ER, NM = 'FAIL  Canary (beyond): ', 'FAIL  Canary (release)', 'FAIL  Ex3 row ', 'FAIL  Ex3 (release)', 'FAIL  Names'
KD = 'if (tr_dist(0, tr_resp(m, A, m->car[A->xs].elems[x], MA->elems[a]), tr_resp(m, B, m->car[B->xs].elems[y], MB->elems[f ? f[a] : (int)a]), &dd, &ovf)) return -2;'
KD1 = KD.replace('tr_dist(0,', 'tr_dist(1,')
TAIL = '    if (!worst.n) { *out = 1; return 0; }\n    return -3;\n}'
FLOAT = KD + ('\n        { DcRat p, q; if (!dc_sx_rat(tr_resp(m, A, m->car[A->xs].elems[x], MA->elems[a]), &p) && !dc_sx_rat(tr_resp(m, B, m->car[B->xs].elems[y], MB->elems[f ? f[a] : (int)a]), &q)) {'
              ' double e = (double)p.n / (double)p.d - (double)q.n / (double)q.d; if (e < 1e-6 && e > -1e-6) dd = rq(0, 1); } }')
MEM = 'rc = kd(m, &M->sys, x, &M->sys, y, M->g[g].a, &v);'
GF = 'if (sx_head_is(x, "GaugeFrom")) gfrom = mi;'
CONJ = 'for (int g = 0; g < F->ng; g++) th_conj(&E[e], A, B, phinv[e], ionv[e], fwd, &F->g[g], &T->g[g]);'
LIB = '!(beyond && m4_allowed("libraries", m->libraries.v[i]))'
MUTANTS = [
    ('control', None, []),
    # tolerance treated as crisp: the |r - r'| degree rounded half-up to 0/1 instead of answering Unsupported
    ('crisp_rounding', [('ops_transfers.c', KD, KD1), ('ops_transfers.c', TAIL, TAIL.replace('return -3;', '*out = dc_rat_cmp(worst, rq(1, 2)) <= 0; return 0;'))],
     [CB + 'Straight unsaturated coherent', CB + 'Straight consensus cost 0', EX + '16 ConsensusCost']),
    # the member tolerance computed from the next member's responses
    ('wrong_member_tolerance', [('ops_transfers.c', MEM, 'rc = kd(m, &th_m[(i + 1) % nm].sys, x, &th_m[(i + 1) % nm].sys, y, M->g[g].a, &v);')],
     [CB + 'Straight unsaturated coherent']),
    # GaugeFrom read at the first member instead of the declared one
    ('wrong_gauge_member', [('ops_transfers.c', GF, 'if (sx_head_is(x, "GaugeFrom")) gfrom = 0;')],
     [CB + 'TwistedFrom (GaugeFrom B G-B) Checked']),
    # rewards compared as doubles within 1e-6 instead of as exact rationals
    ('float_reward', [('ops_transfers.c', KD, FLOAT)], [CB + 'KgNear']),
    # the Transfers and Hives libraries admitted in release mode
    ('release_admitted', [('admit.c', LIB, '!m4_allowed("libraries", m->libraries.v[i])')], [CR, ER]),
    # the old ExpectedReward distance |r - r'| (graded degrees answer Unsupported)
    ('expectedreward_distance', [('ops_transfers.c', KD, KD1)], [CB + 'Twisted consensus cost 8/25', EX + '16 ConsensusCost']),
    # the declared gauge copied to every member instead of conjugated along the edges
    ('gauge_copied', [('ops_transfers.c', CONJ, 'for (int g = 0; g < F->ng; g++) T->g[g] = F->g[g];')], [EX + '13 FromBase']),
    # a document name special-cased in the engine
    ('name_special_case', [('ops_transfers.c', '    const char *hn = d->items[1]->text;\n    int gfrom = -1; const Sx *gfd', '    const char *hn = d->items[1]->text;\n    if (!strcmp(hn, "FromBase")) hn = d->items[1]->text;\n    int gfrom = -1; const Sx *gfd')], [NM]),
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
    for fn, a, b in patches or []:
        f = os.path.join(d, 'src', 'dcalc', fn); s = open(f).read()
        if s.count(a) != 1: report('mutant %s: patch site in %s found exactly once' % (name, fn), False, s.count(a)); bad = True; break
        open(f, 'w').write(s.replace(a, b))
    if bad: continue
    bd = subprocess.run(['make', '-s', 'CC=' + CC, 'BUILD=' + os.path.join(d, 'build')], cwd=os.path.join(d, 'src', 'dcalc'),
                        capture_output=True, text=True, timeout=1800)
    if bd.returncode != 0: report('mutant %s: builds' % name, False, bd.stderr[-400:]); continue
    env = dict(os.environ, DCALC_EG_DC=os.path.join(d, 'build', 'dcalc'), DCALC_EG_ROOT=d)
    rf = subprocess.run([sys.executable, os.path.join(ROOT, 'tests', 'dcalc', 'wx_ex3graded', 'run_ex3graded.py')],
                        cwd=ROOT, env=env, capture_output=True, text=True, timeout=3600)
    with open(os.path.join(d, 'run_ex3graded.out'), 'w') as fh: fh.write(rf.stdout + rf.stderr)
    lines = rf.stdout.splitlines()
    if not patches:
        report('control (unpatched copy): run_ex3graded PASS (exit %d)' % rf.returncode, rf.returncode == 0, lines[-1:]); continue
    miss = [g for g in need if not any(l.startswith(g) for l in lines)]
    report('mutant %s: caught by run_ex3graded (exit %d, %d FAIL lines; required %s)'
           % (name, rf.returncode, sum(l.startswith('FAIL') for l in lines), '; '.join(x[6:] for x in need)),
           rf.returncode != 0 and not miss, miss or (lines[-1:] if lines else ''))
print('run_ex3graded_mutants: %s' % ('PASS' if fails == 0 else 'FAIL (%d)' % fails))
sys.exit(1 if fails else 0)

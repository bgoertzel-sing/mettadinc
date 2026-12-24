#!/usr/bin/env python3
"""t-2026-12-23-mettadinc-wx-m2-large step 4: each mutant must fail run_m2large.py on the named gate lines.
A mutant patches src/dcalc in a scratch copy under build/m2large_mutants/<name>, builds it, and runs
run_m2large.py against that binary (DCALC_WX_DC).  A control (no patch) must PASS, so a failing mutant is caught
by its patch, not by the harness.  Required by the order: an 8-bit truncation of a (successor) state index, a wrong pair
above 255, the cap off by one (both ways), and the M2L cap admitted in release mode."""
import os, shutil, subprocess, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
CC = os.environ.get('CC', 'gcc')
SRC = os.path.join(ROOT, 'src', 'dcalc')
OUT = os.path.join(ROOT, 'build', 'm2large_mutants')
B3, B4, B5 = 'FAIL  Ctr300 (--beyond-release): ', 'FAIL  Ctr1024 (--beyond-release): ', 'FAIL  Ctr1025 (--beyond-release): '
R3 = 'FAIL  Ctr300 (release): '
MUTANTS = [
    ('control', [], []),
    # 8-bit truncation: the successor state is read through an unsigned char in both the fixed point and its BFS
    # cross-check, so the two still agree (s299 -> s43): top is never reached and TopRep would come out Checked.
    ('trunc8_successor', [('graded.c', 'DcRat s = dc_rat_mul(g, out[(size_t)v->act[a][x] * n + v->act[a][y]], &ovf);', 'DcRat s = dc_rat_mul(g, out[(size_t)(unsigned char)v->act[a][x] * n + (unsigned char)v->act[a][y]], &ovf);'),
                          ('graded.c', 'size_t q = (size_t)v->act[a][x] * n + v->act[a][y];', 'size_t q = (size_t)(unsigned char)v->act[a][x] * n + (unsigned char)v->act[a][y];')],
     [B3 + 'CheckBehavioral TopRep Refuted with a WordWitness']),
    # wrong pair above 255: the word-witness search decodes the second state of a pair index mod 256.
    ('pair_mod256', [('ops_graded.c', 'size_t a0 = (size_t)p / n, b0 = (size_t)p % n;', 'size_t a0 = (size_t)p / n, b0 = (size_t)p % n % 256;')],
     [B3 + 'CheckBehavioral TopRep Refuted, WordWitness']),
    ('cap_off_by_one_low', [('ops_refine.c', 'if (n > dc_m2_state_cap())', 'if (n >= dc_m2_state_cap())'),
                            ('ops_graded.c', '.n > dc_m2_state_cap())', '.n >= dc_m2_state_cap())')],
     [B4 + 'CtrMemory Checked', B4 + 'CheckBehavioral StillRep Checked']),
    ('cap_off_by_one_high', [('ops_internal.h', '#define DC_M2_BEYOND_MAX_STATES 1024', '#define DC_M2_BEYOND_MAX_STATES 1025')],
     [B5 + 'CtrMemory Unsupported', B5 + '(CheckBehavioral StillRep) Unsupported']),
    ('release_admitted', [('api.c', 'return g_beyond ? DC_M2_BEYOND_MAX_STATES : DC_M2_RELEASE_MAX_STATES;', 'return DC_M2_BEYOND_MAX_STATES;')],
     [R3 + 'CtrMemory Unsupported', R3 + '(CheckBehavioral TopRep) Unsupported']),
]
# t-2026-12-24-mettadinc-wx-ex1-forkunion-wide: beh_bfs_wide (graded.c) repeats the successor line of dc_g_beh_bfs, so this
# one patch has two sites and truncates both; every other patch must still be found exactly once.
SITES = {('trunc8_successor', 'size_t q = (size_t)v->act[a][x] * n + v->act[a][y];'): 2}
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
        k = SITES.get((name, a), 1)
        if s.count(a) != k: report('mutant %s: patch site in %s found exactly %s' % (name, fn, 'once' if k == 1 else '%d times' % k), False, s.count(a)); bad = True; break
        open(f, 'w').write(s.replace(a, b))
    if bad: continue
    bd = subprocess.run(['make', '-s', 'CC=' + CC, 'BUILD=' + os.path.join(d, 'build')], cwd=os.path.join(d, 'src', 'dcalc'),
                        capture_output=True, text=True, timeout=1800)
    if bd.returncode != 0: report('mutant %s: builds' % name, False, bd.stderr[-400:]); continue
    env = dict(os.environ, DCALC_WX_DC=os.path.join(d, 'build'))
    rf = subprocess.run([sys.executable, os.path.join(ROOT, 'tests', 'dcalc', 'wx_m2large', 'run_m2large.py')],
                        cwd=ROOT, env=env, capture_output=True, text=True, timeout=3600)
    with open(os.path.join(d, 'run_m2large.out'), 'w') as fh: fh.write(rf.stdout + rf.stderr)
    lines = rf.stdout.splitlines()
    if not patches:
        report('control (unpatched copy): run_m2large PASS (exit %d)' % rf.returncode, rf.returncode == 0, lines[-1:]); continue
    miss = [g for g in need if not any(l.startswith(g) for l in lines)]
    report('mutant %s: caught by run_m2large (exit %d, %d FAIL lines; required %s)'
           % (name, rf.returncode, sum(l.startswith('FAIL') for l in lines), '; '.join(x[6:] for x in need)),
           rf.returncode != 0 and not miss, 'missing: %s' % miss)
print('run_m2large_mutants: %s' % ('PASS' if not fails else 'FAIL (%d)' % fails))
sys.exit(1 if fails else 0)

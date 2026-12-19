#!/usr/bin/env python3
"""t-2026-12-19-mettadinc-wx-stats step 4: each mutant must fail run_stats.py on the named gate lines.
A mutant patches exactly one site of src/dcalc/{ops_stats.c,api.c,admit.c} in a scratch copy under
build/stats_mutants/<name>, builds it, and runs run_stats.py against that binary (DCALC_STATS_DC) and tree
(DCALC_STATS_ROOT).  A control (no patch) must PASS, so a failing mutant is caught by its patch, not by the harness.
Required mutants (order): float, estimate-as-exact, release firing, Parallel/BoundedSets admitted; plus strictness,
the For-nonsym stop-line, a missing Step answered, and Statistics dropped from M4_LIBS."""
import os, shutil, subprocess, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
CC = os.environ.get('CC', 'gcc')
SRC = os.path.join(ROOT, 'src', 'dcalc')
OUT = os.path.join(ROOT, 'build', 'stats_mutants')
CB, CR = 'FAIL  Canary (--beyond-release): ', 'FAIL  Canary (release): '
DB = 'FAIL  Docs '
AG = 'FAIL  Agree: '
LIBS = '"RationalArith", "Statistics", NULL }'
MUTANTS = [
    # (name, file, original text, mutated text, gate prefixes that must FAIL); file None = control
    ('control', None, None, None, []),
    ('float_model', 'ops_stats.c', '            model[v] = x;',
     '            { double dx = (double)x.n / (double)x.d; model[v] = dc_q((int64_t)(dx * 1e6), 1000000, &s->ovf); }',
     [CB + 'SC Third', 'FAIL  Exact: ']),
    ('estimate_as_exact', 'ops_stats.c', 'unk ? "Unknown" : "Conditional";', 'unk ? "Unknown" : "Checked";',
     [CB + 'SC Good', CB + 'no request answers Checked', DB + 'ls 1 (beyond)']),
    ('release_firing', 'admit.c', 'm->libraries.v[i]) && !(beyond && m4_allowed("libraries", m->libraries.v[i]))) {',
     'm->libraries.v[i]) && !(m4_allowed("libraries", m->libraries.v[i]))) {', [CR + 'SC Good', DB + 'ls (release)']),
    ('parallel_admitted', 'admit.c', LIBS, '"RationalArith", "Statistics", "Parallel", NULL }', [CB + 'SCP', AG + 'Parallel and BoundedSets']),
    ('boundedsets_admitted', 'admit.c', LIBS, '"RationalArith", "Statistics", "BoundedSets", NULL }', [CB + 'SCB', AG + 'Parallel and BoundedSets', DB + 'ls 10 (beyond)']),
    ('strict_as_nonstrict', 'ops_stats.c', 'else c->strict = br == 0 ? at->k == K_LT : at->k != K_LT;', 'else c->strict = 0;',
     [CB + 'SC Good', DB + 'ls 1 (beyond)']),   # a lost strictness yields models that fail replay: Unknown, never Refuted
    ('for_nonsym_leak', 'api.c', 'else if (g_beyond && sx_head_is(req, "CheckStatistic")) {',
     'else if (g_beyond && (sx_head_is(req, "CheckStatistic") || sx_head_is(req, "CheckNow") || sx_head_is(req, "CheckUpdates"))) {',
     [DB + 'ls 4 (beyond)', DB + 'wx 4 (beyond)']),
    ('missing_step_answered', 'ops_stats.c', '    if (*missing) { char r[400];', '    if (0) { char r[400];', [CB + 'SC NoClose', DB + 'wx 9 (beyond)']),
    ('like_ignored', 'ops_stats.c', '    const char *lk = fsym(md, "Like");', '    const char *lk = NULL;',
     [CB + 'SC LikeEdge', CB + 'SC LikeBare']),
    ('m4libs_without_statistics', 'admit.c', LIBS, '"RationalArith", NULL }', [AG + 'Statistics in admit.c M4_LIBS', CB + 'SC Good', DB + 'ls 1 (beyond)']),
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
    shutil.copytree(SRC, os.path.join(d, 'src', 'dcalc'), ignore=shutil.ignore_patterns('*.o', '*.a'))
    shutil.copytree(os.path.join(ROOT, 'registry'), os.path.join(d, 'registry'))
    if fn:
        f = os.path.join(d, 'src', 'dcalc', fn)
        s = open(f).read()
        if s.count(a) != 1: report('mutant %s: patch site in %s found exactly once' % (name, fn), False, s.count(a)); continue
        open(f, 'w').write(s.replace(a, b))
    bd = subprocess.run(['make', '-s', 'CC=' + CC, 'BUILD=' + os.path.join(d, 'build')], cwd=os.path.join(d, 'src', 'dcalc'),
                        capture_output=True, text=True, timeout=1800)
    if bd.returncode != 0: report('mutant %s: builds' % name, False, bd.stderr[-400:]); continue
    env = dict(os.environ, DCALC_STATS_DC=os.path.join(d, 'build'), DCALC_STATS_ROOT=d)
    rf = subprocess.run([sys.executable, os.path.join(ROOT, 'tests', 'dcalc', 'wx_stats', 'run_stats.py')],
                        cwd=ROOT, env=env, capture_output=True, text=True, timeout=3600)
    with open(os.path.join(d, 'run_stats.out'), 'w') as fh: fh.write(rf.stdout + rf.stderr)
    lines = rf.stdout.splitlines()
    if fn is None:
        report('control (unpatched copy): run_stats PASS (exit %d)' % rf.returncode, rf.returncode == 0, lines[-1:]); continue
    miss = [g for g in need if not any(l.startswith(g) for l in lines)]
    report('mutant %s (%s): caught by run_stats (exit %d, %d FAIL lines; required %s)'
           % (name, fn, rf.returncode, sum(l.startswith('FAIL') for l in lines), '; '.join(x[6:] for x in need)),
           rf.returncode != 0 and not miss, miss or (lines[-1:] if lines else ''))
print('run_stats_mutants: %s' % ('PASS' if fails == 0 else 'FAIL (%d)' % fails))
sys.exit(1 if fails else 0)

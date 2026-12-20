#!/usr/bin/env python3
"""t-2026-12-19-mettadinc-wx-for-nonsym step 4: each mutant must fail run_fornonsym.py on the named gate lines.
A mutant patches exactly one site of src/dcalc/{ops_stats.c,api.c,admit.c} in a scratch copy under
build/fornonsym_mutants/<name>, builds it, and runs run_fornonsym.py against that binary (DCALC_FN_DC) and tree
(DCALC_FN_ROOT).  A control (no patch) must PASS.
Required (order): For decided by a finite prefix; the form admitted in release mode; an undecided body answered
instead of Unsupported; Parallel or BoundedSets admitted by accident.  Also: Conditional reported as Checked,
the closure obligation skipped, unbuilt requests routed past the precise refusal, and a document name special-cased."""
import os, shutil, subprocess, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
CC = os.environ.get('CC', 'gcc')
SRC = os.path.join(ROOT, 'src', 'dcalc')
OUT = os.path.join(ROOT, 'build', 'fornonsym_mutants')
CB, CR, D, SL = 'FAIL  Canary (beyond): ', 'FAIL  Canary (release): ', 'FAIL  Docs ', 'FAIL  Stop-lines (beyond)'
LIBS = '"RationalArith", "Statistics", NULL }'
PDOM = '                T *pv = fresh_m(s, om, c, v); pdom = t_and2(s, pdom, member_m(s, om, c, pv)); bind(s, &e, v, pv); }\n            if (s->bad) return;\n            T *F, *tx'
STATUS = 'const char *status = closed ? "InvalidInput" : o.wi >= 0 ? "Refuted" : !unk ? "Conditional" : "Unknown";'
MUTANTS = [
    ('control', None, None, None, []),
    # a finite prefix 0..100 of every rational parameter carrier instead of the universally quantified variable
    ('prefix_enumeration', 'ops_stats.c', PDOM,
     PDOM.replace('bind(s, &e, v, pv); }', 'bind(s, &e, v, pv);\n                  if (pv->sort == S_RAT) pdom = t_and2(s, pdom, t_cmp(s, K_LE, pv, num(s, qint(s, 100)))); }'),
     [CB + 'CheckUpdates Le5']),
    ('release_admitted', 'api.c', 'if (g_beyond && res && for_nonsym_refusal(res)) {', 'if (res && for_nonsym_refusal(res)) {',
     ['FAIL  Release fixture (release)']),
    ('undecided_answered', 'ops_stats.c', 'return result(s->bad == 2 ? "InvalidInput" : s->bad == 3 ? "Unknown" : "Unsupported", mn, s->err);',
     'return result(s->bad == 2 ? "InvalidInput" : s->bad == 3 ? "Unknown" : "Conditional", mn, s->err);', [CB + 'CheckUpdates SwGrow']),
    ('parallel_admitted', 'admit.c', LIBS, '"RationalArith", "Statistics", "Parallel", NULL }', [SL]),
    ('boundedsets_admitted', 'admit.c', LIBS, '"RationalArith", "Statistics", "BoundedSets", NULL }', [SL]),
    ('conditional_as_checked', 'ops_stats.c', STATUS, STATUS.replace('!unk ? "Conditional"', '!unk ? "Checked"'),
     [CB + 'CheckNow LowGate', D + 'ls 11']),
    ('closure_skipped', 'ops_stats.c', '    for (int pass = 0; pass < 2 && !s->bad; pass++)\n        for (int i = 0; i < ne',
     '    for (int pass = 1; pass < 2 && !s->bad; pass++)\n        for (int i = 0; i < ne', [CB + 'CheckUpdates SwOnly']),
    ('unbuilt_request_routed', 'ops_stats.c', 'if (strcmp(h, "CheckNow") && strcmp(h, "CheckUpdates")) {', 'if (0) {',
     [CB + 'MinimizeForQueries Pusher', D + 'ls 21']),
    ('name_special_case', 'ops_stats.c', '    const Sx *rd = decl(&s, "Representation", req->items[1]->text);',
     '    const Sx *rd = decl(&s, "Representation", req->items[1]->text);\n    if (rd && !strcmp(req->items[1]->text, "WindowView")) return result("Refuted", mn, "special-cased");',
     ['FAIL  Names: ', D + 'ls 4']),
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
    env = dict(os.environ, DCALC_FN_DC=os.path.join(d, 'build', 'dcalc'), DCALC_FN_ROOT=d)
    rf = subprocess.run([sys.executable, os.path.join(ROOT, 'tests', 'dcalc', 'wx_fornonsym', 'run_fornonsym.py')],
                        cwd=ROOT, env=env, capture_output=True, text=True, timeout=3600)
    with open(os.path.join(d, 'run_fornonsym.out'), 'w') as fh: fh.write(rf.stdout + rf.stderr)
    lines = rf.stdout.splitlines()
    if fn is None:
        report('control (unpatched copy): run_fornonsym PASS (exit %d)' % rf.returncode, rf.returncode == 0, lines[-1:]); continue
    miss = [g for g in need if not any(l.startswith(g) for l in lines)]
    report('mutant %s (%s): caught by run_fornonsym (exit %d, %d FAIL lines; required %s)'
           % (name, fn, rf.returncode, sum(l.startswith('FAIL') for l in lines), '; '.join(x[6:] for x in need)),
           rf.returncode != 0 and not miss, miss or (lines[-1:] if lines else ''))
print('run_fornonsym_mutants: %s' % ('PASS' if fails == 0 else 'FAIL (%d)' % fails))
sys.exit(1 if fails else 0)

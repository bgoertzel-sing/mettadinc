#!/usr/bin/env python3
"""t-2026-12-24-mettadinc-wx-ex1-forkunion-wide Do 4: each mutant must fail run_ex1wide.py on the named lines.
usage: run_ex1wide_mutants.py [NAME...]"""
import os, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
CC = os.environ.get('CC', 'gcc'); SRC = os.path.join(ROOT, 'src', 'dcalc'); OUT = os.path.join(ROOT, 'build', 'ex1wide_mutants')
CHECK = 'out[s] = dc_q_to_rat(best, &ovf);'
REFCHECK = 'free(nx); return ovf ? -1 : 0;'
STOP = 'if (dc_q_cmp(dc_q_mul(gk, qtop, &ovf), best) <= 0) break;'
CALL = 'if (ovf && dc_eval_beyond_release()) return beh_bfs_wide('
MUTANTS = [
    ('control', [], []),
    # every caller also runs dc_g_beh_ref, which refuses the same requests: the check has to go in both to be visible
    ('overflow_check_removed', [('graded.c', CHECK, '{ int lost = 0; out[s] = dc_q_to_rat(best, &lost); }'), ('graded.c', REFCHECK, 'free(nx); return 0;')], ['FAIL canary Past64', 'FAIL canary Past65']),
    ('rat_wraps_silently', [('rat.c', 'if (n > INT64_MAX || n < -INT64_MAX || d > INT64_MAX) { *ovf = 1; return r; }', '')], ['FAIL canary Past']),
    ('wide_search_off', [('graded.c', CALL, 'if (0) return beh_bfs_wide(')], ['FAIL canary LongWords', 'FAIL doc03 ex1 13', 'FAIL doc03 ex1 27']),
    ('stops_too_early', [('graded.c', STOP, 'if (level > 1) break;')], ['FAIL canary LongWords', 'FAIL doc03 ex1 13']),
    ('discount_lags', [('graded.c', 'gk = dc_q_mul(gk, qg, &ovf); level = dist[p];', 'if (level) gk = dc_q_mul(gk, qg, &ovf); level = dist[p];')], ['FAIL canary LongWords']),
    ('lost_difference_ignored', [('ops_graded.c', 'return r.ovf;', 'return 0 && r.ovf;')], ['FAIL lost NowLost', 'FAIL lost UpdLost']),
    ('transitive_overflow_ignored', [('ops_kernels.c', 'if (dc_eval_beyond_release()) bad = below_luk_wide(', 'if (0) bad = below_luk_wide(')], ['FAIL transitive TrLost']),
    ('release_transitive_lost', [('ops_kernels.c', 'else *lost = 1; }', '}')], ['FAIL release transitive TrLost']),
    ('merge_overflow_ignored', [('ops_graded.c', 'int lost = r.ovf | mr.ovf;', 'int lost = r.ovf;')], ['FAIL lost MgLost', 'FAIL release lost MgLost']),
    ('release_admits_wide', [('graded.c', CALL, 'if (ovf) return beh_bfs_wide(')], ['FAIL release LongWords']),
]
fails = 0
def report(ok, what):
    global fails
    print('%s  %s' % ('PASS' if ok else 'FAIL', what), flush=True); fails += not ok
for name, patches, need in MUTANTS:
    if sys.argv[1:] and name not in sys.argv[1:]: continue
    d = os.path.join(OUT, name); shutil.rmtree(d, ignore_errors=True)
    shutil.copytree(SRC, os.path.join(d, 'src', 'dcalc'), ignore=shutil.ignore_patterns('*.o', '*.a'))
    shutil.copytree(os.path.join(ROOT, 'registry'), os.path.join(d, 'registry'))
    sites = True
    for fn, a, b in patches:
        f = os.path.join(d, 'src', 'dcalc', fn); s = open(f).read()
        if s.count(a) != 1: report(False, 'mutant %s: patch site in %s found %d times' % (name, fn, s.count(a))); sites = False; break
        open(f, 'w').write(s.replace(a, b))
    if not sites: continue
    bd = subprocess.run(['make', '-s', 'CC=' + CC, 'BUILD=' + os.path.join(d, 'build')], cwd=os.path.join(d, 'src', 'dcalc'), capture_output=True, text=True, timeout=1800)
    if bd.returncode: report(False, 'mutant %s: build :: %s' % (name, bd.stderr[-300:])); continue
    r = subprocess.run([sys.executable, os.path.join(HERE, 'run_ex1wide.py'), os.path.join(d, 'build', 'dcalc')], capture_output=True, text=True, timeout=3600)
    fl = [l for l in r.stdout.splitlines() if l.startswith('FAIL')]
    if name == 'control': report(r.returncode == 0, 'control (unpatched copy): run_ex1wide exit %d' % r.returncode)
    else: report(r.returncode != 0 and all(any(l.startswith(n) for l in fl) for n in need), 'mutant %s: exit %d, %d FAIL lines, needs %s' % (name, r.returncode, len(fl), need))
    shutil.rmtree(d, ignore_errors=True)
print('ex1wide_mutants: %d failures' % fails); sys.exit(1 if fails else 0)

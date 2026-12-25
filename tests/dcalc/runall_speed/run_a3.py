#!/usr/bin/env python3
"""runall-speed A3: a broken engine and a surviving mutant must fail the NEW run-all, in a queued (parallel) section
and in a section answered from the cache.  Works on scratch copies of HEAD under build/a3/<case>; the copy's tools/dcalc-run-all.sh is the
real file with only the `step` lines of the chosen sections kept (plus one repeat of the until gates as an unqueued section, which
must be served from the cache).  Needs the environment dcalc-run-all needs.  Usage: run_a3.py [case ...]
  good      unmodified                         -> PASS, the repeat section hits the cache
  engine    off-by-one in ops_refine.c         -> FAIL in wx_until_gates (queued) and in the repeat (from the cache or queued second)
  survivor  a no-change mutant in the laws set -> FAIL in laws_mutants (queued, objects from the compiler cache)"""
import os, re, shutil, subprocess, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..')); A = os.path.join(ROOT, 'build', 'a3')
KEEP = ['build', 'laws', 'laws_mutants', 'wx_until_gates', 'resources']
fails = 0
def report(n, ok, det=''):
    global fails; fails += not ok; print('%s  %s%s' % ('PASS' if ok else 'FAIL', n, '' if ok else '  :: %s' % (det,)), flush=True)
def edit(p, a, b):
    s = open(p).read(); assert s.count(a) == 1, (p, a, s.count(a)); open(p, 'w').write(s.replace(a, b))
def scratch(case):
    d = os.path.join(A, case); shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    p = subprocess.Popen(['git', 'archive', 'HEAD'], cwd=ROOT, stdout=subprocess.PIPE); subprocess.check_call(['tar', 'x', '-C', d], stdin=p.stdout); assert p.wait() == 0
    f = os.path.join(d, 'tools', 'dcalc-run-all.sh'); out = []
    for l in open(f):
        m = re.match(r'step (\w+);', l)
        if m and m.group(1) not in KEEP: continue
        out.append(l)
        if m and m.group(1) == 'wx_until_gates': out.append(l.replace('wx_until_gates', 'until_repeat'))
    assert sum('until_repeat' in l for l in out) == 1; open(f, 'w').write(''.join(out)); return d
def go(case, d):
    # DCALC_SKIP_CETTA: no CeTTa section is kept, and git archive leaves the cetta submodule empty (main's start check stops there)
    env = dict(os.environ, DCALC_UNTIL_NODOCS='1', DCALC_SKIP_CETTA='1'); env.setdefault('DCALC_PROOF_DIR', os.environ.get('TMPDIR', '/tmp')); env.pop('DCALC_RUNALL_OLD', None)
    r = subprocess.run(['sh', 'tools/dcalc-run-all.sh'], cwd=d, env=env, capture_output=True, text=True)
    open(os.path.join(A, case + '.log'), 'w').write(r.stdout + r.stderr)
    ex = {m.group(1): int(m.group(2)) for m in re.finditer(r'^resource (\w+): exit (-?\d+)', r.stdout, re.M)}
    try: hits = [l for l in open(os.path.join(d, 'build', 'dcalc-cache', 'log.tsv')) if l.startswith('hit')]
    except OSError: hits = []
    return r, ex, hits
cases = sys.argv[1:] or ['good', 'engine', 'survivor']
if 'good' in cases:
    r, ex, hits = go('good', scratch('good'))
    report('good: exit 0 and final PASS', r.returncode == 0 and 'dcalc-run-all: PASS' in r.stdout, (r.returncode, ex))
    report('good: every kept section ran', set(ex) == {'build', 'laws', 'laws_mutants', 'wx_until_gates', 'until_repeat'}, ex)
    report('good: the second until run came from the cache (%d hits)' % len(hits), len(hits) > 0)
if 'engine' in cases:
    d = scratch('engine'); edit(os.path.join(d, 'src/dcalc/ops_refine.c'), 'while (rounds < k && refine_round(v, NULL, cls, nx)) {', 'while (rounds <= k && refine_round(v, NULL, cls, nx)) {')
    r, ex, hits = go('engine', d)
    report('engine: run fails (exit %d)' % r.returncode, r.returncode != 0 and 'dcalc-run-all: FAIL' in r.stdout, ex)
    report('engine: queued wx_until_gates fails', ex.get('wx_until_gates', 0) != 0, ex)
    report('engine: until_repeat fails too, with cache hits in the run (%d)' % len(hits), ex.get('until_repeat', 0) != 0 and len(hits) > 0, (ex, len(hits)))
if 'survivor' in cases:
    d = scratch('survivor')
    edit(os.path.join(d, 'tests/dcalc/laws/run_laws_mutants.py'), "'return q_sx(dc_q_mul(a, b, ovf));'),", "'return q_sx(dc_q_div(a, b, ovf));  '),")
    r, ex, hits = go('survivor', d); o = open(os.path.join(d, 'build', 'laws_mutants.out')).read()
    report('survivor: run fails (exit %d)' % r.returncode, r.returncode != 0 and 'dcalc-run-all: FAIL' in r.stdout, ex)
    report('survivor: queued laws_mutants fails on div_as_mul only', ex.get('laws_mutants', 0) != 0 and len(re.findall(r'^FAIL', o, re.M)) == 1 and re.search(r'^FAIL.*div_as_mul', o, re.M), o[-600:])
    report('survivor: the unbroken sections still pass', ex.get('laws') == 0 and ex.get('wx_until_gates') == 0, ex)
print('run_a3: %s' % ('PASS' if not fails else 'FAIL (%d)' % fails)); sys.exit(1 if fails else 0)

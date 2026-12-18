#!/usr/bin/env python3
"""t-2026-12-18-mettadinc-wx-table-symreq step 3: each mutant must fail run_table_symreq.py on the named gate lines.
A mutant patches exactly one site of src/dcalc (ops_bpart.c or ops_dispatch.c) in a scratch copy under
build/table_symreq_mutants/<name>, builds it, and runs run_table_symreq.py against that binary (DCALC_TSR_DC) and
tree (DCALC_TSR_ROOT), with the cross-check skipped (DCALC_TSR_SKIP_XCHECK=1; it is a gate on the real build, and the
mutants below are each caught by the hand-answered fixtures).  A control (no patch) must PASS, so a failing mutant is
caught by its patch, not by the harness."""
import os, shutil, subprocess, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
CC = os.environ.get('CC', 'gcc')
SRC = os.path.join(ROOT, 'src', 'dcalc')
OUT = os.path.join(ROOT, 'build', 'table_symreq_mutants')
TB = 'FAIL  Tab (beyond): '
RB = 'FAIL  Reach (beyond): '
MB = 'FAIL  Mg (beyond): '
MUTANTS = [
    # (name, file, original text, mutated text, gate prefixes that must FAIL); file None = control
    ('control', None, None, None, []),
    # the last block is never read: its states fall in no block
    ('ignores_last_block', 'ops_bpart.c', 'for (size_t k = 0; k < n; k++) for (int b = 0; b < t->nb; b++) {\n        int v = inb(',
     'for (size_t k = 0; k < n; k++) for (int b = 0; b < t->nb - 1; b++) {\n        int v = inb(', [TB + 'Good Checked', TB + 'AnyUp Checked']),
    # a gap answered Checked: the Coverage failure is dropped (the state is put in block 0)
    ('gap_answered_checked', 'ops_bpart.c', 'if (c < 0) TFAIL("Coverage"', 'if (c < 0) c = cls[k] = 0; if (0) TFAIL("Coverage"', [TB + 'Gap Refuted', MB + 'row 10 Refuted']),
    # an overlap answered Checked: Disjointness not checked
    ('overlap_answered_checked', 'ops_bpart.c', 'if (in[k * t->nb + b]) TFAIL("Disjointness"', 'if (0 && in[k * t->nb + b]) TFAIL("Disjointness"', [TB + 'Overlap Refuted']),
    ('no_constancy', 'ops_bpart.c', 'if (!sx_equal(o, orp)) TFAIL("Constancy"', 'if (0 && !sx_equal(o, orp)) TFAIL("Constancy"', [TB + 'Mixed Refuted', RB + 'Whole/Step2Live Refuted']),
    ('no_stability', 'ops_bpart.c', 'if (!v) TFAIL("Stability"', 'if (0 && !v) TFAIL("Stability"', [TB + 'Unstable Refuted', RB + 'Halves/Step2Live Refuted']),
    ('no_membership', 'ops_bpart.c', 'if (k == n || !in[k * t->nb + b]) TFAIL("Membership"', 'if (0) TFAIL("Membership"', [TB + 'BadRep Refuted']),
    # Successor Any overriding an explicit Successor given before it
    ('any_overrides_named', 'ops_bpart.c', 'for (int x = 0; x < t->nact; x++) if (t->succ[i][x] < 0) t->succ[i][x] = j;',
     'for (int x = 0; x < t->nact; x++) t->succ[i][x] = j;', [TB + 'AnyUp Checked']),
    # the reachable set truncated at the bound instead of refused
    ('reach_truncated', 'ops_bpart.c', 'else if (n == TBP_MAXS) { free(ps); snprintf(t->why, sizeof t->why, "carrier %s: the reachable set exceeds %d states; the table engine enumerates no more and never truncates", cn, TBP_MAXS); rc2 = -2; goto done; }',
     'else if (n == TBP_MAXS) { free(ps); goto done; }', [RB + 'OdoAll/OdoW Unsupported']),
    # the path fires in release too
    ('fires_in_release', 'ops_dispatch.c', 'if (!strcmp(h, "CheckBlockPartition") && dc_eval_beyond_release() && ',
     'if (!strcmp(h, "CheckBlockPartition") && ', ['FAIL  Tab (release): Good', 'FAIL  Mg (release): row 78']),
    # the table path handing the request to the symbolic engine
    ('calls_symbolic', 'ops_bpart.c', 'Sx *dc_req_table_partition(DcRun *r, const Sx *q) {\n',
     'Sx *dc_req_table_partition(DcRun *r, const Sx *q) {\n    if (getenv("TSR_NEVER")) return dc_req_sym(r, q, "CheckBlockPartition", -1);\n',
     ['FAIL  Nosym: ops_bpart.c (code, comments stripped)', 'FAIL  Nosym: ops_bpart.o has no undefined symbol']),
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
    if fn:
        f = os.path.join(d, 'src', 'dcalc', fn); s = open(f).read()
        if s.count(a) != 1: report('mutant %s: patch site in %s found exactly once' % (name, fn), False, s.count(a)); continue
        open(f, 'w').write(s.replace(a, b))
    bd = subprocess.run(['make', '-s', '-j1', 'CC=' + CC, 'BUILD=' + os.path.join(d, 'build')], cwd=os.path.join(d, 'src', 'dcalc'),
                        capture_output=True, text=True, timeout=900)
    if bd.returncode != 0: report('mutant %s: builds' % name, False, bd.stderr[-400:]); continue
    env = dict(os.environ, DCALC_TSR_DC=os.path.join(d, 'build'), DCALC_TSR_ROOT=d, DCALC_TSR_SKIP_XCHECK='1')
    rf = subprocess.run([sys.executable, os.path.join(ROOT, 'tests', 'dcalc', 'wx_table_symreq', 'run_table_symreq.py')],
                        cwd=ROOT, env=env, capture_output=True, text=True, timeout=1800)
    with open(os.path.join(d, 'run_table_symreq.out'), 'w') as fh: fh.write(rf.stdout + rf.stderr)
    lines = rf.stdout.splitlines()
    if fn is None:
        report('control (unpatched copy): run_table_symreq PASS (exit %d)' % rf.returncode, rf.returncode == 0, lines[-1:]); continue
    miss = [g for g in need if not any(l.startswith(g) for l in lines)]
    report('mutant %s (%s): caught by run_table_symreq (exit %d, %d FAIL lines; required %s)'
           % (name, fn, rf.returncode, sum(l.startswith('FAIL') for l in lines), '; '.join(x[6:] for x in need)),
           rf.returncode != 0 and not miss, miss or (lines[-1:] if lines else ''))
print('run_table_symreq_mutants: %s' % ('PASS' if fails == 0 else 'FAIL (%d)' % fails))
sys.exit(1 if fails else 0)

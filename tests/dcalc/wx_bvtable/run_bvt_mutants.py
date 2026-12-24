#!/usr/bin/env python3
"""t-2026-12-16-mettadinc-wx-bvtable Do 4: source mutants of the BitVectors table fragment must fail run_bvt_gates.py.
Each mutant patches src/dcalc/model.c (each site found exactly once) in a scratch copy under build/bvt_mutants/<name>,
builds it, runs run_bvt_gates.py against that binary and requires it to FAIL; the unpatched control must PASS.
The five mutants the order requires come first; three more cover cases the survey named (SetBit on the wrong index,
Meet as join, Slice end exclusive) and IsZero inverted.  pairs_ignored (review 1, F1) patches src/dcalc/ops_contracts.c
so that a (Pairs P) field is dropped again; a site may name its file (default model.c)."""
import os, sys, shutil, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
SRC = os.path.join(ROOT, 'src', 'dcalc'); OUT = os.path.join(ROOT, 'build', 'bvt_mutants'); CC = os.environ.get('CC', 'gcc')
F = 'model.c'
MUTANTS = [
    ('control', []),
    ('bit_order_reversed', [("b[2 + i] = (k >> (w - 1 - i)) & 1 ? '1' : '0';", "b[2 + i] = (k >> i) & 1 ? '1' : '0';")]),
    ('width_off_by_one', [('c->n = (size_t)1 << w; c->elems = calloc(c->n, sizeof(Sx *)); c->bvw = (int)w;',
                           'c->n = (size_t)1 << (w - 1); c->elems = calloc(c->n, sizeof(Sx *)); c->bvw = (int)w;')]),
    ('popcount_off_by_one', [('snprintf(buf, sizeof buf, "%d", __builtin_popcountll(k));', 'snprintf(buf, sizeof buf, "%d", __builtin_popcountll(k) + 1);')]),
    ('bitor_as_bitand', [('!strcmp(h, "BitOr") ? (k | k2)', '!strcmp(h, "BitOr") ? (k & k2)')]),
    ('bound_exceeded_answered', [('        if (w > DC_BV_TABLE_MAX_BITS) {   /* refused, never truncated */', '        if (0) {   /* refused, never truncated */')]),
    ('setbit_wrong_index', [('r = bv_sym(w, (k & ~((uint64_t)1 << i)) | ((uint64_t)j << i));', 'r = bv_sym(w, (k & ~((uint64_t)1 << (w - 1 - i))) | ((uint64_t)j << (w - 1 - i)));')]),
    ('meet_as_join', [('for (size_t a = 0; a < n * n; a++) tab[a] = (DcRat){0, 1};', 'for (size_t a = 0; a < n * n; a++) tab[a] = (DcRat){1, 1};'),
                      ('if (dc_rat_cmp(v, tab[a * n + b]) > 0) tab[a * n + b] = v;', 'if (dc_rat_cmp(v, tab[a * n + b]) < 0) tab[a * n + b] = v;')]),
    ('slice_end_exclusive', [('else r = bv_sym((int)(j - i + 1), (k >> i) & bv_mask((int)(j - i + 1)));', 'else r = bv_sym((int)(j - i), (k >> i) & bv_mask((int)(j - i)));')]),
    ('iszero_inverted', [('if (!strcmp(h, "IsZero")) return sx_sym(k == 0 ? "True" : "False");', 'if (!strcmp(h, "IsZero")) return sx_sym(k == 0 ? "False" : "True");')]),
    ('pairs_ignored', [('ops_contracts.c', '    if (kid(d, "Pairs")) {\n', '    if (0) {\n')]),   # review-1 F1; site updated by MG-PAIRS (block now spans lines)
]
fails = 0
def report(name, ok, det=''):
    global fails; fails += 0 if ok else 1
    print('%s  %s%s' % ('PASS' if ok else 'FAIL', name, '' if ok else '  :: %s' % (det,)), flush=True)
def one(name, sites):
    d = os.path.join(OUT, name); shutil.rmtree(d, ignore_errors=True)
    shutil.copytree(SRC, os.path.join(d, 'src', 'dcalc'), ignore=shutil.ignore_patterns('*.o', '*.a'))
    for site in sites:
        fn, a, b = site if len(site) == 3 else (F,) + tuple(site)   # optional source file (default model.c)
        f = os.path.join(d, 'src', 'dcalc', fn); s = open(f).read()
        if s.count(a) != 1: return False, 'patch site found %d times: %r' % (s.count(a), a[:70])
        s = s.replace(a, b)
        open(f, 'w').write(s)
    bdir = os.path.join(d, 'build')
    bd = subprocess.run(['make', '-s', 'CC=' + CC, 'BUILD=' + bdir, os.path.join(bdir, 'dcalc')], cwd=os.path.join(d, 'src', 'dcalc'),
                        capture_output=True, text=True, timeout=900)
    if bd.returncode != 0: return False, 'build failed: ' + bd.stderr[-300:]
    g = subprocess.run([sys.executable, os.path.join(HERE, 'run_bvt_gates.py')], env=dict(os.environ, DCALC=os.path.join(bdir, 'dcalc')),
                       capture_output=True, text=True, timeout=3600)
    failed = [l for l in g.stdout.splitlines() if l.startswith('FAIL')]
    if name == 'control': return g.returncode == 0 and not failed, 'control gates: rc %d, %s' % (g.returncode, failed[:3])
    return g.returncode == 1 and bool(failed), 'gates rc %d; first FAIL: %s' % (g.returncode, failed[:1])
only = set(sys.argv[1:])
for name, sites in MUTANTS:
    if only and name not in only: continue
    ok, det = one(name, sites)
    report('%s %s' % (name, 'gates pass' if name == 'control' else 'caught by the gates'), ok, det)
    if ok and name != 'control': print('      ' + det, flush=True)
n = len([m for m in MUTANTS if not only or m[0] in only])
print('run_bvt_mutants: %d cases (1 control + %d mutants): %s' % (n, n - 1, 'PASS' if not fails else 'FAIL'))
sys.exit(1 if fails else 0)

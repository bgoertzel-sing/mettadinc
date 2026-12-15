#!/usr/bin/env python3
"""t-2026-12-02-mettadinc-wx-transfer Do3: one source mutant per WX-TRANSFER site must fail run_m6_gates.py.
Each mutant patches exactly one site of src/dcalc/<file> in a scratch copy under build/wx_transfer_mutants/<name>,
builds it, and runs the m6 gates (within_er, inline_ms, inline_deep; WX-TRANSFER-2: wx2_body, wx2_only_dup, skill_share) against that binary; the FAIL lines must name the fixture."""
import os, sys, shutil, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
SRC = os.path.join(ROOT, 'src', 'dcalc'); OUT = os.path.join(ROOT, 'build', 'wx_transfer_mutants'); CC = os.environ.get('CC', 'gcc')
MUTANTS = [
    ('control', None, None, None, []),
    ('le_to_lt', 'ops_transfers.c', 'if (hw ? dc_rat_cmp(worst, win) <= 0 : !worst.n)', 'if (hw ? dc_rat_cmp(worst, win) < 0 : !worst.n)', ['inline_ms']),
    ('tol_ignored', 'ops_transfers.c', 'if (hw ? dc_rat_cmp(worst, win) <= 0 : !worst.n)', 'if (!worst.n)', ['within_er', 'inline_ms']),
    ('wrong_decl_bound', 'api.c', 'conf[k] = 1; if (sx_equal(rd, e)) skip[k] = 1;', 'conf[k] = 1; skip[k] = 1;', ['inline_ms']),
    # review 1 F1: shallow reuse (text equality only, no fixpoint over renamed dependencies) -> wrong Checked on inline_deep
    ('shallow_reuse', 'api.c', 'for (int ch = 1; ch; ) { ch = 0;', 'for (int ch = 0; ch; ) { ch = 0;', ['inline_deep']),
    # review 1 F2: the inliner drops the last field of each closure-copied declaration
    ('inliner_field_dropped', 'api.c', 'if (k < M6_ND && need[k] && !skip[k]) { sx_push(out, m6_ren(e, from, to, nr)); any = 1; }',
     'if (k < M6_ND && need[k] && !skip[k]) { Sx *c = m6_ren(e, from, to, nr); if (c->n > 2) { sx_free(c->items[c->n - 1]); c->n--; } sx_push(out, c); any = 1; }', ['inline_ms']),
    ('within_field_dropped', 'ops_transfers.c', '    if (hw) sx_push(val, dc_form("Within", rsx(win), NULL));', '    ;', ['within_er']),
    # WX-TRANSFER-2 (t-2026-12-04-mettadinc-wx-transfer-2-v2) Do4: Subset predicate negated, Product response domain missing a
    # factor accepted, Body response tabulated one state off, duplicate Only-name accepted
    ('subset_pred_negated', 'model.c', 'if (b) { in[i] = 1; t++; }', 'if (!b) { in[i] = 1; t++; }', ['wx2_body', 'skill_share']),
    ('product_factor_missing', 'ops_transfers.c', 'if (dom->n != 3 || !sx_is_sym(dom->items[1], xn) || !sx_is_sym(dom->items[2], mn)) {',
     'if (dom->n < 2 || !sx_is_sym(dom->items[1], xn)) {', ['wx2_body']),
    ('body_resp_off_by_one', 'ops_transfers.c', 'sx_free(arg); tab[i * nm + j] = v;', 'sx_free(arg); tab[((i + 1) % nx) * nm + j] = v;', ['wx2_body', 'skill_share']),
    ('dup_only_accepted', 'api.c', 'else if (m6_only_redeclared(raw, why, sizeof why))', 'else if (0 && m6_only_redeclared(raw, why, sizeof why))', ['wx2_only_dup']),
    # review 5: the duplicate check limited to beyond mode, or to modules with (Use Contracts|Transfers), must be caught
    ('dup_only_beyond_only', 'api.c', 'else if (m6_only_redeclared(raw, why, sizeof why))', 'else if (g_beyond && m6_only_redeclared(raw, why, sizeof why))', ['wx2_only_dup_crisp']),
    ('dup_only_uses_gated', 'api.c', 'static int m6_only_redeclared(const Sx *raw, char *why, size_t wn) {\n    for', 'static int m6_only_redeclared(const Sx *raw, char *why, size_t wn) {\n    { int uses = 0; for (size_t i = 2; i < raw->n; i++) if (sx_head_is(raw->items[i], "Use")) for (size_t k = 1; k < raw->items[i]->n; k++) if (sx_is_sym(raw->items[i]->items[k], "Contracts") || sx_is_sym(raw->items[i]->items[k], "Transfers")) uses = 1; if (!uses) return 0; }\n    for', ['wx2_only_dup_crisp']),
    # review 1 (high): the check must see every declaration head, not only the six the inliner copies
    ('dup_only_m6kind', 'api.c', 'if (m6_any_decl(raw->items[q]) && sx_is_sym(raw->items[q]->items[1], nm->text))', 'if (m6_kind(raw->items[q]) && sx_is_sym(raw->items[q]->items[1], nm->text))', ['wx2_only_dup']),
    ('dup_hid_m6kind', 'api.c', 'for (size_t q = 2; q < raw->n && !rd; q++) if (m6_any_decl(raw->items[q])', 'for (size_t q = 2; q < raw->n && !rd; q++) if (m6_kind(raw->items[q])', ['wx2_only_dup']),
    # review 4 (high): a Body response value outside its To carrier is no value (never a Checked)
    ('body_codomain_unchecked', 'model.c', '    if (k != 1) {\n        char *xs = sx_print(v), *ts', '    if (0) {\n        char *xs = sx_print(v), *ts', ['wx2_body']),
]
fails = 0
def report(name, ok, det=''):
    global fails; fails += 0 if ok else 1
    print('%s  %s%s' % ('PASS' if ok else 'FAIL', name, '' if ok else '  :: %s' % (det,)), flush=True)
only = set(sys.argv[1:])
def one(name, fn, a, b, need):
    """build one mutant copy and run the m6 gates on it; returns the (name, ok, detail) reports (WX-TRANSFER-2: run 3 at a time)"""
    d = os.path.join(OUT, name); shutil.rmtree(d, ignore_errors=True)
    shutil.copytree(SRC, os.path.join(d, 'src', 'dcalc'), ignore=shutil.ignore_patterns('*.o', '*.a'))
    if a is not None:
        f = os.path.join(d, 'src', 'dcalc', fn); s = open(f).read()
        if s.count(a) != 1: return [('mutant %s: patch site in %s found exactly once' % (name, fn), False, s.count(a))]
        open(f, 'w').write(s.replace(a, b))
    bdir = os.path.join(d, 'build')
    bd = subprocess.run(['make', '-s', 'CC=' + CC, 'BUILD=' + bdir, os.path.join(bdir, 'dcalc')], cwd=os.path.join(d, 'src', 'dcalc'),
                        capture_output=True, text=True, timeout=900)
    if bd.returncode != 0: return [('mutant %s: builds' % name, False, bd.stderr[-400:])]
    env = dict(os.environ, DCALC=os.path.join(bdir, 'dcalc'), DCALC_OUT=os.path.join(d, 'out-m6'))
    rf = subprocess.run([sys.executable, os.path.join(ROOT, 'tests', 'dcalc', 'm6', 'run_m6_gates.py')],
                        cwd=ROOT, env=env, capture_output=True, text=True, timeout=1800)
    with open(os.path.join(d, 'run_m6_gates.out'), 'w') as fh: fh.write(rf.stdout + rf.stderr)
    lines = rf.stdout.splitlines(); nf = sum(l.startswith('FAIL') for l in lines)
    if a is None:
        return [('control (unpatched copy): run_m6_gates passes (exit %d, %d FAIL lines)' % (rf.returncode, nf), rf.returncode == 0 and nf == 0, lines[-1:])]
    miss = [g for g in need if not any(l.startswith('FAIL') and g in l for l in lines)]
    return [('mutant %s: caught by run_m6_gates (exit %d, %d FAIL lines; required %s)' % (name, rf.returncode, nf, ', '.join(need)),
             rf.returncode != 0 and not miss, miss or lines[-1:])]
from concurrent.futures import ThreadPoolExecutor
with ThreadPoolExecutor(max_workers=int(os.environ.get('WX_MUTANT_JOBS', '3'))) as ex:
    futs = [ex.submit(one, *m) for m in MUTANTS if not only or m[0] in only]
    for fu in futs:
        for name, ok, det in fu.result(): report(name, ok, det)
print('run_wx_transfer_mutants: %s' % ('PASS' if fails == 0 else 'FAIL (%d)' % fails))
sys.exit(1 if fails else 0)

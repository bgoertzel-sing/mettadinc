#!/usr/bin/env python3
"""t-2026-12-16-mettadinc-wx-findtransfers Do3: source mutants of FindTransfers / TransportSkill must fail run_m6_gates.py.
Each mutant patches src/dcalc/ops_transfers.c (one or more sites, each found exactly once) in a scratch copy under
build/wxf_mutants/<name>, builds it, runs the m6 gates (fixtures wxf_find and skill_share reach the new code) against
that binary, and requires FAIL lines naming the listed fixtures.  The unpatched control must pass."""
import os, sys, shutil, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
SRC = os.path.join(ROOT, 'src', 'dcalc'); OUT = os.path.join(ROOT, 'build', 'wxf_mutants'); CC = os.environ.get('CC', 'gcc')
F = 'ops_transfers.c'
MUTANTS = [
    ('control', []),
    # a transfer missing a state: the totality check skipped, and a state with no response skipped instead of refused
    ('missing_state_accepted', [('        if (!in_car(m, t->a.xs, pb)) { if (tr_frag[0]) TR_FAIL(-1, "x");', '        if (0) { if (tr_frag[0]) TR_FAIL(-1, "x");'),
                                ('if (!ra || !rb) TR_FAIL(-1, "a response has no value at some (state, method)");', 'if (!ra || !rb) continue;')]),
    # a non-commuting square accepted: a candidate with a nonzero defect listed as found
    ('non_commuting_accepted', [('if (!k && (hw ? dc_rat_cmp(d, win) <= 0 : !d.n)) {', 'if (!k) {')]),
    # the defect computed without the method pushforward (the square's second leg ignored)
    ('square_leg_ignored', [('*ra = tr_resp(m, &t->a, pb, a), *rb = tr_resp(m, &t->b, b, ia); DcRat d;', '*ra = tr_resp(m, &t->a, pb, a), *rb = tr_resp(m, &t->b, b, a); DcRat d;')]),
    # a skill transported along the wrong map (read at the target state, not the pulled-back one): the certified-equality
    # guard refuses it (status changes) ...
    ('wrong_map_transport', [('? tr_apply(m, pi, py) : NULL;', '? tr_apply(m, pi, y) : NULL;')]),
    # ... and with the guard also removed, the wrong table is Checked and the independent replay rejects it
    ('wrong_map_unguarded', [('? tr_apply(m, pi, py) : NULL;', '? tr_apply(m, pi, y) : NULL;'),
                             ('if (!rs || !rt || tr_dist(0, rs, rt, &d, &ovf) || d.n) {', 'if (!rs || !rt) {')]),
    # an empty search reported as Refuted
    ('empty_search_refuted', [('return dc_envelope(m, VERDICT_HOLDS, 1, dc_claim_of(q, "Literal"), subj, val, dc_form("Evidence", excl,',
                               'return dc_envelope(m, nf ? VERDICT_HOLDS : VERDICT_FAILS, 1, dc_claim_of(q, "Literal"), subj, val, dc_form("Evidence", excl,')]),
    # a premise with a nonzero defect transported (Within) instead of refused
    ('inexact_premise_transported', [('        if (dd.n) return dc_unsupported(m, "TransportSkill: premise %s has defect', '        if (0) return dc_unsupported(m, "TransportSkill: premise %s has defect')]),
    # the Changed list compares the transported skill with the source skill at the pulled-back state
    ('changed_vs_pulled', [('const Sx *o = tr_apply(m, pi, y); if (!sx_equal(o, ns))', 'const Sx *o = tr_apply(m, pi, py); if (!sx_equal(o, ns))')]),
    # the same-state reward comparison read at the pulled-back state
    ('same_reward_pulled', [('? tr_resp(m, &t.a, y, o) : NULL;', '? tr_resp(m, &t.a, py, o) : NULL;')]),
]
NEED = {'same_reward_pulled': ['wxf_find', 'skill_share'], 'missing_state_accepted': ['wxf_find'], 'non_commuting_accepted': ['wxf_find'], 'square_leg_ignored': ['wxf_find', 'skill_share'],
        'wrong_map_transport': ['wxf_find', 'skill_share'], 'wrong_map_unguarded': ['wxf_find', 'skill_share'], 'empty_search_refuted': ['wxf_find'],
        'inexact_premise_transported': ['wxf_find'], 'changed_vs_pulled': ['wxf_find', 'skill_share']}
fails = 0
def report(name, ok, det=''):
    global fails; fails += 0 if ok else 1
    print('%s  %s%s' % ('PASS' if ok else 'FAIL', name, '' if ok else '  :: %s' % (det,)), flush=True)
only = set(sys.argv[1:])
def one(name, sites):
    d = os.path.join(OUT, name); shutil.rmtree(d, ignore_errors=True)
    shutil.copytree(SRC, os.path.join(d, 'src', 'dcalc'), ignore=shutil.ignore_patterns('*.o', '*.a'))
    f = os.path.join(d, 'src', 'dcalc', F); s = open(f).read()
    for a, b in sites:
        if s.count(a) != 1: return [('mutant %s: patch site in %s found exactly once' % (name, F), False, '%d x %r' % (s.count(a), a[:60]))]
        s = s.replace(a, b)
    open(f, 'w').write(s)
    bdir = os.path.join(d, 'build')
    bd = subprocess.run(['make', '-s', 'CC=' + CC, 'BUILD=' + bdir, os.path.join(bdir, 'dcalc')], cwd=os.path.join(d, 'src', 'dcalc'),
                        capture_output=True, text=True, timeout=900)
    if bd.returncode != 0: return [('mutant %s: builds' % name, False, bd.stderr[-400:])]
    env = dict(os.environ, DCALC=os.path.join(bdir, 'dcalc'), DCALC_OUT=os.path.join(d, 'out-m6'))
    rf = subprocess.run([sys.executable, os.path.join(ROOT, 'tests', 'dcalc', 'm6', 'run_m6_gates.py')],
                        cwd=ROOT, env=env, capture_output=True, text=True, timeout=1800)
    with open(os.path.join(d, 'run_m6_gates.out'), 'w') as fh: fh.write(rf.stdout + rf.stderr)
    lines = rf.stdout.splitlines(); nf = sum(l.startswith('FAIL') for l in lines)
    if not sites:
        return [('control (unpatched copy): run_m6_gates passes (exit %d, %d FAIL lines)' % (rf.returncode, nf), rf.returncode == 0 and nf == 0, lines[-1:])]
    need = NEED[name]; miss = [g for g in need if not any(l.startswith('FAIL') and g in l for l in lines)]
    return [('mutant %s: caught by run_m6_gates (exit %d, %d FAIL lines; required %s)' % (name, rf.returncode, nf, ', '.join(need)),
             rf.returncode != 0 and not miss, miss or lines[-1:])]
from concurrent.futures import ThreadPoolExecutor
with ThreadPoolExecutor(max_workers=int(os.environ.get('WX_MUTANT_JOBS', '3'))) as ex:
    futs = [ex.submit(one, *m) for m in MUTANTS if not only or m[0] in only]
    for fu in futs:
        for name, ok, det in fu.result(): report(name, ok, det)
print('run_wxf_mutants: %d cases (1 control + %d mutants): %s' % (len([m for m in MUTANTS if not only or m[0] in only]), len([m for m in MUTANTS if m[1] and (not only or m[0] in only)]), 'PASS' if fails == 0 else 'FAIL (%d)' % fails))
sys.exit(1 if fails else 0)

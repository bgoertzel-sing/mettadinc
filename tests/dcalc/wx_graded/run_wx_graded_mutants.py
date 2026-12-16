#!/usr/bin/env python3
"""t-2026-12-01-mettadinc-wx-graded review 1 F3: one source mutant per Graded form must fail run_wx_graded.py.
Each mutant patches exactly one site of src/dcalc/model.c in a scratch copy under build/wx_graded_mutants/<name>,
builds it, runs tests/dcalc/wx_graded/run_wx_graded.py against that binary (DCALC=...), and requires a non-zero
exit plus a FAIL line naming each required fixture.  An unpatched copy (control) must pass the gate first."""
import os, shutil, subprocess, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
CC = os.environ.get('CC', 'gcc')
SRC = os.path.join(ROOT, 'src', 'dcalc')
OUT = os.path.join(ROOT, 'build', 'wx_graded_mutants')
MUTANTS = [   # (name, original text, mutated text, fixture fragments that must appear in a FAIL line)
    ('control_unpatched', None, None, []),
    ('eq_unnormalised_rat', 'if (!dc_eval_beyond_release()) return sx_copy(b);', 'return sx_copy(b);', ['wg_eqn.metta']),
    ('div_rounds_to_float', 'DcRat r = dc_rat_div(u, v, &ovf);',
     'DcRat r = dc_rat_div(u, v, &ovf); if (!ovf && r.d > 1) { double q = (double)r.n / (double)r.d; r.n = (int64_t)(q * 100.0); r.d = 100; }',
     ['wg_eqn.metta']),
    ('if_logic_swapped', 'return logic_arg(h, b->items[t ? 2 : 3], e, ok);', 'return logic_arg(h, b->items[t ? 3 : 2], e, ok);', ['wb_rel.metta']),
    ('if_lazy_swapped', 'return eval_body(b->items[t ? 2 : 3], e, ok);', 'return eval_body(b->items[t ? 3 : 2], e, ok);', ['wg_pos.metta']),
    ('eq_negated', 'return sx_sym(eq ? "True" : "False");', 'return sx_sym(eq ? "False" : "True");', ['wg_pos.metta']),
    ('not_identity', 'if (!strcmp(h, "Not")) acc = !t;', 'if (!strcmp(h, "Not")) acc = t;', ['wl_pos.metta']),
    ('and_as_or', 'else if (!strcmp(h, "And")) acc = acc && t;', 'else if (!strcmp(h, "And")) acc = acc || t;', ['wl_pos.metta']),
    ('or_as_and', 'else acc = acc || t;', 'else acc = acc && t;', ['wl_pos.metta']),
    ('le_as_lt', 'if (!strcmp(h, "Le")) return sx_sym(a <= c ? "True" : "False");', 'if (!strcmp(h, "Le")) return sx_sym(a < c ? "True" : "False");', ['wl_pos.metta']),
    ('lt_as_le', 'if (!strcmp(h, "Lt")) return sx_sym(a < c ? "True" : "False");', 'if (!strcmp(h, "Lt")) return sx_sym(a <= c ? "True" : "False");', ['wl_pos.metta']),
    ('min_as_max', 'if (!strcmp(h, "Min")) r = a < c ? a : c;', 'if (!strcmp(h, "Min")) r = a < c ? c : a;', ['wg_pos.metta']),
    ('max_as_min', 'else if (!strcmp(h, "Max")) r = a > c ? a : c;', 'else if (!strcmp(h, "Max")) r = a > c ? c : a;', ['wl_pos.metta']),
    ('quot_rounds_up', 'r = !strcmp(h, "Quot") ? q : a - q * c;', 'r = !strcmp(h, "Quot") ? (a % c ? q + 1 : q) : a - q * c;', ['wg_pos.metta']),
    ('rem_off_by_one', 'r = !strcmp(h, "Quot") ? q : a - q * c;', 'r = !strcmp(h, "Quot") ? q : a - q * c + 1;', ['wl_pos.metta']),
    ('sub_operands_swapped', '__builtin_sub_overflow(a, c, &r)', '__builtin_sub_overflow(c, a, &r)', ['wl_pos.metta']),
    # review 1 F1: Div/Rat must be admitted in Graded Body maps (wg_body = wg_pos with strength as Body)
    ('body_div_not_admitted', '(!strcmp(h, "Div") || !strcmp(h, "Rat")) && b->n == 3)', '0 && b->n == 3)', ['wg_body.metta']),
    # review 1 F2, updated by WX-TRANSFER-2: Sub in Graded and Crisp (NatArith, beyond); ws_crisp = mg ItemGoals, Crisp, DaysLeft Checked beyond
    ('sub_not_admitted_in_crisp', 'return m && (!strcmp(m->profile, "Graded") || !strcmp(m->profile, "Crisp")) && b->kind == SX_LIST', 'return m && !strcmp(m->profile, "Graded") && b->kind == SX_LIST', ['ws_crisp.metta']),
    # v2 review 1 F2: the NatArith failure value (Failed NonPositiveDivisor) under Graded (wg_fail GZQ/GZR/GNQ)
    ('failed_value_as_zero', 'if (c <= 0) { Sx *f = sx_list(); sx_push(f, sx_sym("Failed")); sx_push(f, sx_sym("NonPositiveDivisor")); return f; }',
     'if (c <= 0) { return sx_sym("0"); }', ['wg_fail.metta']),
    ('failed_value_not_unsupported', 'if (ok == 1 && b < 0 && nat_failed(v)) {   /* t-2026-11-27-mettadinc-engine-limits-unsupported: spec',
     'if (0 && ok == 1 && b < 0 && nat_failed(v)) {   /* t-2026-11-27-mettadinc-engine-limits-unsupported: spec', ['wg_fail.metta']),
]
fails = 0
def report(name, ok, det=''):
    global fails; fails += 0 if ok else 1
    print('%s  %s%s' % ('PASS' if ok else 'FAIL', name, '' if ok else '  :: %s' % (det,)))
only = set(sys.argv[1:])
for name, a, b, need in MUTANTS:
    if only and name not in only: continue
    d = os.path.join(OUT, name); shutil.rmtree(d, ignore_errors=True)
    shutil.copytree(SRC, os.path.join(d, 'src', 'dcalc'), ignore=shutil.ignore_patterns('*.o', '*.a'))
    f = os.path.join(d, 'src', 'dcalc', 'model.c'); s = open(f).read()
    if a is not None:
        if s.count(a) != 1: report('mutant %s: patch site in model.c found exactly once' % name, False, s.count(a)); continue
        open(f, 'w').write(s.replace(a, b))
    bdir = os.path.join(d, 'build')
    bd = subprocess.run(['make', '-s', 'CC=' + CC, 'BUILD=' + bdir, os.path.join(bdir, 'dcalc')], cwd=os.path.join(d, 'src', 'dcalc'),
                        capture_output=True, text=True, timeout=900)
    if bd.returncode != 0: report('mutant %s: builds' % name, False, bd.stderr[-400:]); continue
    env = dict(os.environ, DCALC=os.path.join(bdir, 'dcalc'))
    rf = subprocess.run([sys.executable, os.path.join(ROOT, 'tests', 'dcalc', 'wx_graded', 'run_wx_graded.py')],
                        cwd=ROOT, env=env, capture_output=True, text=True, timeout=900)
    with open(os.path.join(d, 'run_wx_graded.out'), 'w') as fh: fh.write(rf.stdout + rf.stderr)
    lines = rf.stdout.splitlines(); nf = sum(l.startswith('FAIL') for l in lines)
    if a is None:
        report('control (unpatched copy): run_wx_graded passes (exit %d, %d FAIL lines)' % (rf.returncode, nf), rf.returncode == 0 and nf == 0, lines[-1:])
        continue
    miss = [g for g in need if not any(l.startswith('FAIL') and g in l for l in lines)]
    report('mutant %s: caught by run_wx_graded (exit %d, %d FAIL lines; required %s)' % (name, rf.returncode, nf, ', '.join(need)),
           rf.returncode != 0 and not miss, miss or lines[-1:])
print('run_wx_graded_mutants: %s' % ('PASS' if fails == 0 else 'FAIL (%d)' % fails))
sys.exit(1 if fails else 0)

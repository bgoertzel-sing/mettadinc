#!/usr/bin/env python3
"""t-2026-12-18-mettadinc-wx-checkinterp step 4: each mutant must fail run_checkinterp.py on the named gate lines.
A mutant patches exactly one site of src/dcalc (ops_interp.c or ops_dispatch.c) in a scratch copy under
build/checkinterp_mutants/<name>, builds it, and runs run_checkinterp.py against that binary (DCALC_CI_DC) and tree
(DCALC_CI_ROOT).  A control (no patch) must PASS, so a failing mutant is caught by its patch, not by the harness."""
import os, shutil, subprocess, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
CC = os.environ.get('CC', 'gcc')
SRC = os.path.join(ROOT, 'src', 'dcalc')
OUT = os.path.join(ROOT, 'build', 'checkinterp_mutants')
GB = 'FAIL  Gates (beyond): '
GR = 'FAIL  Gates (release): '
MB = 'FAIL  Mg (beyond): '
MR = 'FAIL  Mg (release): '
MUTANTS = [
    # (name, file, original text, mutated text, gate prefixes that must FAIL); file None = control
    ('control', None, None, None, []),
    # the survey's named mutant: the Accepts check ignores custody (a frame consumer's Conditional/Estimated clause passes)
    ('accepts_ignores_custody', 'ops_interp.c', 'if (c->beyond_checked && !strcmp(c->custody, "Frame")) {',
     'if (c->beyond_checked && 0) {', [GB + 'Shows/FrameCond frame + Conditional Unsupported', GB + 'FrameEst/Shows frame + Estimated Unsupported']),
    # a change of content (the consumers ask for different decisions) answered Checked
    ('rejecting_answered_checked', 'ops_interp.c', 'return sx_equal(r->dold, r->dnew) ? 1 : 0;', 'return 1;',
     [GB + 'Shows/UnlitShows Refuted', GB + 'Shows/GlareShows Refuted', MB + 'row 72 Refuted']),
    # the handler fires in release mode (mg is refused whole in release for NatArith, so only the fixture reaches the dispatcher there)
    ('fires_in_release', 'ops_dispatch.c', 'if (!strcmp(h, "CheckInterpretation") && dc_eval_beyond_release() && ',
     'if (!strcmp(h, "CheckInterpretation") && ', [GR + 'Shows/UnlitHides renaming not answered', GR + 'Shows/UnlitShows not answered']),
    # the goals' answers compared instead of their decisions (the decoders ignored)
    ('answers_not_decisions', 'ops_interp.c', 'return sx_equal(r->dold, r->dnew) ? 1 : 0;', 'return sx_equal(r->ao, r->an) ? 1 : 0;',
     [GB + 'Shows/UnlitHides renaming Checked']),
    # Via read but the map never applied
    ('via_not_applied', 'ops_interp.c', 'if (hmap >= 0 && !(r->y = ci_map_at(c, hmap, NULL, x, "the Via map"))) return -1;',
     'if (0 && hmap >= 0 && !(r->y = ci_map_at(c, hmap, NULL, x, "the Via map"))) return -1;', [GB + 'Shows/Shows2 Via ToLit Checked', MB + 'row 73 Checked']),
    # different record schemas without Via not refused
    ('schema_check_dropped', 'ops_interp.c', '} else if (!o.states || !n.states || strcmp(o.states, n.states))',
     '} else if (0)', [GB + 'Shows/Shows2 no Via InvalidInput', MB + 'row 76 InvalidInput']),
    # the map's Source not compared with the old consumer's machine
    ('via_source_unchecked', 'ops_interp.c', 'if (!src || strcmp(src, o.mach))', 'if (!src)',
     [GB + 'UnlitHides/Shows2 Via ToLit (Source) InvalidInput', MB + 'row 77 InvalidInput']),
    # the table path handing the request to the symbolic engine
    ('calls_symbolic', 'ops_interp.c', 'Sx *dc_req_table_interp(DcRun *r, const Sx *q) {\n',
     'Sx *dc_req_table_interp(DcRun *r, const Sx *q) {\n    if (getenv("CI_NEVER")) return dc_req_sym(r, q, "CheckInterpretation", -1);\n',
     ['FAIL  Nosym: ops_interp.c (code, comments stripped)', 'FAIL  Nosym: ops_interp.o has no undefined symbol']),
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
    env = dict(os.environ, DCALC_CI_DC=os.path.join(d, 'build'), DCALC_CI_ROOT=d)
    rf = subprocess.run([sys.executable, os.path.join(ROOT, 'tests', 'dcalc', 'wx_checkinterp', 'run_checkinterp.py')],
                        cwd=ROOT, env=env, capture_output=True, text=True, timeout=1800)
    with open(os.path.join(d, 'run_checkinterp.out'), 'w') as fh: fh.write(rf.stdout + rf.stderr)
    lines = rf.stdout.splitlines()
    if fn is None:
        report('control (unpatched copy): run_checkinterp PASS (exit %d)' % rf.returncode, rf.returncode == 0, lines[-1:]); continue
    miss = [g for g in need if not any(l.startswith(g) for l in lines)]
    report('mutant %s (%s): caught by run_checkinterp (exit %d, %d FAIL lines; required %s)'
           % (name, fn, rf.returncode, sum(l.startswith('FAIL') for l in lines), '; '.join(x[6:] for x in need)),
           rf.returncode != 0 and not miss, miss or (lines[-1:] if lines else ''))
print('run_checkinterp_mutants: %s' % ('PASS' if fails == 0 else 'FAIL (%d)' % fails))
sys.exit(1 if fails else 0)

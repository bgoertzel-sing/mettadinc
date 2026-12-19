#!/usr/bin/env python3
"""t-2026-12-18-mettadinc-wx-import-nameclash step 3: each mutant must fail run_importscope.py on the named gate lines.
A mutant patches src/dcalc/families.c (one or more sites, each found exactly once) in a scratch copy under
build/importscope_mutants/<name>, builds it (the objects of build/dcalc are copied first, so only families.c is
recompiled), and runs run_importscope.py against that binary (DCALC_IS_DC) and tree (DCALC_IS_ROOT).  A control
(no patch) must PASS, so a failing mutant is caught by its patch, not by the harness."""
import os, shutil, subprocess, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
CC = os.environ.get('CC', 'gcc')
SRC = os.path.join(ROOT, 'src', 'dcalc')
OUT = os.path.join(ROOT, 'build', 'importscope_mutants')
GB = 'FAIL  Gates (beyond): '
GR = 'FAIL  Gates (release): '
LSB = 'FAIL  Ls (beyond): '
CALL_RN = '    if (!f->bad && f->ncl) imp_rename(f, raw);'
MUTANTS = [
    # (name, [(original text, mutated text), ...], gate prefixes that must FAIL); no patch = control
    ('control', [], []),
    # the order's mutant: the import silently overrides the local declaration (the local step/bad dropped, IsHome's
    # helpers keep the plain names, so local code reads them)
    ('import_overrides_local', [(CALL_RN,
      '    if (!f->bad && f->ncl) for (int c = 0; c < f->ncl; c++) { const Sx *loc = named(raw, f->clash[c].nm, 1);\n'
      '        for (int j = 0; j < f->nd; j++) if (f->d[j] == loc) { for (int k = j; k + 1 < f->nd; k++) f->d[k] = f->d[k + 1]; f->nd--; break; } }')],
     [GB + 'G1 IsLocal Stay keeps local step Checked', GB + 'G2 IsSame Stay Checked']),
    # the reverse: the local declaration shadows the helper inside the imported declarations (Walk runs on the local step)
    ('local_overrides_import', [('                if (f->ncl >= 64) { fe_fail(f, "Families: too many imported name clashes"); return; }',
                                 '                continue;')],
     [GB + 'G1 IsLocal Walk keeps IsHome step Refuted', GB + 'G2 IsSame Walk (same-text carrier) Refuted']),
    # the order's mutant: the rule fires in release mode
    ('fires_in_release', [('        if (dc_eval_beyond_release()) imp_deps(f, raw, src, d);', '        imp_deps(f, raw, src, d);'),
                          ('    if (!f->bad && dc_eval_beyond_release()) imp_order(f, all, raw);', '    if (!f->bad) imp_order(f, all, raw);')],
     [GR + 'G1 IsLocal Walk keeps IsHome step as at the start commit (InvalidInput)', GR + 'G6 IsPlain no clash, order as at the start commit (Unsupported)']),
    # a bare atom that reads like the clashing name renamed instead of refused
    ('atom_renamed', [('        if (ctx == RN_TYPE) return sx_sym(r->qn);', '        if (1) return sx_sym(r->qn);')],
     [GB + 'G3 IsAtom name/atom clash refused naming both Unsupported']),
    # the qualified name not checked against the declarations of either module
    ('qualified_name_unchecked', [('        if (q1 || q2) {', '        if (0) {')],
     [GB + 'G5 IsQual qualified name taken Unsupported']),
    # imported declarations left after their users (no reordering)
    ('no_home_order', [('    if (!f->bad && dc_eval_beyond_release()) imp_order(f, all, raw);', '')],
     [GB + 'G6 IsPlain no clash, order Refuted']),
    # review 1 F1: a helper of a second import whose name an earlier import already brought in silently reuses the
    # earlier module's declaration (the shipped defect: IsTwo answers Checked)
    ('import_dup_reuses_first', [('                if (!same) { fe_fail(', '                if (0) { fe_fail(')],
     [GB + 'G7 IsTwo import-vs-import helper clash refused Unsupported', GB + 'G7 IsTwoRev same, imports reversed Unsupported']),
    # review 1 F1: two imported declarations with one name (Only-listed next to a helper) not checked
    ('twins_unchecked', [('    if (!f->bad && dc_eval_beyond_release()) imp_twins(f, raw);', '')],
     [GB + 'G7 IsTwoOnly Only-listed vs helper refused Unsupported']),
]
fails = 0
def report(name, ok, det=''):
    global fails
    print('%s  %s%s' % ('PASS' if ok else 'FAIL', name, '' if ok else '  :: %s' % (det,)))
    if not ok: fails += 1
only = sys.argv[1:]
for name, patches, need in MUTANTS:
    if only and name not in only: continue
    d = os.path.join(OUT, name); shutil.rmtree(d, ignore_errors=True)
    shutil.copytree(SRC, os.path.join(d, 'src', 'dcalc'), ignore=shutil.ignore_patterns('*.o', '*.a'))
    shutil.copytree(os.path.join(ROOT, 'build', 'dcalc'), os.path.join(d, 'build'))
    f = os.path.join(d, 'src', 'dcalc', 'families.c'); s = open(f).read(); bad = False
    for a, b in patches:
        if s.count(a) != 1: report('mutant %s: patch site found exactly once' % name, False, (a[:60], s.count(a))); bad = True; break
        s = s.replace(a, b)
    if bad: continue
    if patches: open(f, 'w').write(s)
    bd = subprocess.run(['make', '-s', '-j1', 'CC=' + CC, 'BUILD=' + os.path.join(d, 'build')], cwd=os.path.join(d, 'src', 'dcalc'),
                        capture_output=True, text=True, timeout=900)
    if bd.returncode != 0: report('mutant %s: builds' % name, False, bd.stderr[-400:]); continue
    env = dict(os.environ, DCALC_IS_DC=os.path.join(d, 'build'), DCALC_IS_ROOT=d)
    rf = subprocess.run([sys.executable, os.path.join(ROOT, 'tests', 'dcalc', 'wx_importscope', 'run_importscope.py')],
                        cwd=ROOT, env=env, capture_output=True, text=True, timeout=1800)
    with open(os.path.join(d, 'run_importscope.out'), 'w') as fh: fh.write(rf.stdout + rf.stderr)
    lines = rf.stdout.splitlines()
    if not patches:
        report('control (unpatched copy): run_importscope PASS (exit %d)' % rf.returncode, rf.returncode == 0, lines[-1:]); continue
    miss = [g for g in need if not any(l.startswith(g) for l in lines)]
    report('mutant %s: caught by run_importscope (exit %d, %d FAIL lines; required %s)'
           % (name, rf.returncode, sum(l.startswith('FAIL') for l in lines), '; '.join(x[6:] for x in need)),
           rf.returncode != 0 and not miss, miss or (lines[-1:] if lines else ''))
print('run_importscope_mutants: %s' % ('PASS' if fails == 0 else 'FAIL (%d)' % fails))
sys.exit(1 if fails else 0)

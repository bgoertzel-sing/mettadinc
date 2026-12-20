#!/usr/bin/env python3
"""t-2026-12-19-mettadinc-wx-stats gates for the Statistics library and CheckStatistic (docs/STATISTICS.md),
beyond release only.
  canary:  fixtures/stats_canary.metta -- known answers: Conditional for correct statistics (assumption
           TrustedBackend dcalc-lra, never Checked); Refuted with the exact replayed witness (age 7, 1/2, 1/3) or
           the named failing obligation; InvalidInput for a missing Step; the same answers for a (Like M) machine; Unsupported for nonlinear terms, for an
           unimplemented Method, and for modules that use Parallel or BoundedSets (stop-lines).  Release: every
           request Unsupported, outside the first release.
  docs:    doc05 (ls) and doc06 (wx) rows, beyond: the 23 CheckStatistic rows of the documents' Tables answer
           Conditional (ls 1-3 with 6/6/5 obligations as doc05 Table 5 says), wx 9 InvalidInput (no step for
           snooze), ls 9 InvalidInput, ls 10 Unsupported (BoundedSets); the CheckNow/CheckUpdates rows keep the
           For-nonsym refusal (stop-line).  Release: every row equals the committed release table.
  agree:   Statistics is in admit.c M4_LIBS and in both registries, in neither first_release list; Parallel and
           BoundedSets are not in M4_LIBS.
  exact:   src/dcalc/ops_stats.c uses no floating point.
DCALC_STATS_DC overrides the build dir, DCALC_STATS_ROOT the tree read by agree/exact (run_stats_mutants.py)."""
import csv, json, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
BD = os.environ.get('DCALC_STATS_DC') or os.path.join(ROOT, 'build', 'dcalc')
DC = os.path.join(BD, 'dcalc')
AROOT = os.environ.get('DCALC_STATS_ROOT') or ROOT
FX = os.path.join(HERE, 'fixtures')
E = os.path.join(ROOT, 'docs', 'e0', 'docs')
OUTDIR = os.path.join(ROOT, 'tests', 'dcalc', 'examples_e2e', 'out')
FOR = 'Families: (For $v C) on a machine entry needs a symbol carrier C'
fails = 0
def report(name, ok, det=''):
    global fails
    print('%s  %s%s' % ('PASS' if ok else 'FAIL', name, '' if ok else '  :: %s' % (det,)))
    if not ok: fails += 1
def status(l): m = re.search(r'\(Result \(Status (\w+)\)', l); return m.group(1) if m else 'MISSING'
def reason(l): m = re.search(r'\(Reason "(.*?)"\)', l); return m.group(1) if m else ''
def run(args, cwd):
    p = subprocess.run([DC] + args, cwd=cwd, capture_output=True, text=True, timeout=1800)
    return p.returncode, [l for l in p.stdout.splitlines() if ' => (Result ' in l]
def witness(l):
    m = re.search(r'\(Witness \(Obligation "([^"]*)"\) \(Values (.*?)\)\) \(Assurance', l)
    return (m.group(1), dict(re.findall(r'\("([^"]+)" (\S+?)\)', m.group(2)))) if m else (None, {})
def obls(l): return re.findall(r'\("((?:closed|step|read|merge) [^"]+)" (\w+)\)', l)
# ---- canary
WANT = [  # (module, subject, method, status, check)
    ('SC', 'Good', 'Symbolic', 'Conditional', ('obl', 5)), ('SC', 'Edge', 'Symbolic', 'Refuted', ('wit', 'read live', 'x.1', '7')),
    ('SC', 'Half', 'Symbolic', 'Refuted', ('wit', 'read live', 'x.1', '1/2')), ('SC', 'Third', 'Symbolic', 'Refuted', ('wit', 'read live', 'x.1', '1/3')),
    ('SC', 'Stale', 'Symbolic', 'Refuted', ('wit', 'step wait', None, None)), ('SC', 'NoClose', 'Symbolic', 'InvalidInput', ('why', 'lacks Step close')),
    ('SC', 'Square', 'Symbolic', 'Unsupported', ('why', 'nonlinear')), ('SC', 'Leaky', 'Symbolic', 'Refuted', ('wit', 'closed shrink', None, None)),
    ('SC', 'Sat7', 'Symbolic', 'Conditional', ('obl', 5)), ('SC', 'Sat8', 'Symbolic', 'Refuted', ('wit', 'step wait', None, None)),
    ('SC', 'KI', 'Lift', 'Conditional', ('why', '(BoundTo M) (Premise Sat7)')), ('SC', 'Good', 'Exhaustive', 'Unsupported', ('why', 'not implemented')),
    ('SC', 'LikeGood', 'Symbolic', 'Conditional', ('obl', 5)), ('SC', 'LikeEdge', 'Symbolic', 'Refuted', ('wit', 'read live', 'x.1', '7')),
    ('SC', 'LikeBare', 'Symbolic', 'InvalidInput', ('why', 'lacks Step wait, Step close')),
    ('SCP', 'Good', 'Symbolic', 'Unsupported', ('why', 'library Parallel is outside the first release')),
    ('SCB', 'Good', 'Symbolic', 'Unsupported', ('why', 'library BoundedSets is outside the first release'))]
for mode in ('--beyond-release', 'release'):
    rc, lines = run(([mode] if mode != 'release' else []) + ['stats_canary.metta'], FX)
    report('canary (%s): dcalc exit 0, %d requests' % (mode, len(WANT)), rc == 0 and len(lines) == len(WANT), (rc, len(lines)))
    for (mod, sub, meth, st, chk), l in zip(WANT, lines + [''] * len(WANT)):
        tag = 'Canary (%s): %s %s (Method %s)' % (mode, mod, sub, meth)
        if mode == 'release':
            report(tag + ' Unsupported, outside the first release', status(l) == 'Unsupported' and 'outside the first release' in reason(l), (status(l), reason(l)[:120])); continue
        ok = status(l) == st; det = (status(l), reason(l)[:160])
        if chk[0] == 'obl': ok = ok and len(obls(l)) == chk[1] and all(r == 'Unsat' for _, r in obls(l)) and '(TrustedBackend dcalc-lra' in l
        if chk[0] == 'wit':
            o, vals = witness(l); ok = ok and o == chk[1] and (chk[2] is None or vals.get(chk[2]) == chk[3]) and '(Replayed True)' in l; det = (status(l), o, vals)
        if chk[0] == 'why': ok = ok and chk[1] in reason(l) + l
        if st == 'Conditional': ok = ok and '(TrustedBackend dcalc-lra stats-1 FourierMotzkin)' in l and '(Replayed False)' in l
        if chk[0] == 'obl': w = st + ' (%s obligations unsat)' % chk[1]
        elif chk[0] == 'wit': w = st + ' on "%s"%s' % (chk[1], ' with %s = %s' % (chk[2], chk[3]) if chk[2] else '')
        else: w = st + (' naming "%s"' % chk[1] if chk[1] else '')
        report(tag + ' ' + w, ok, det)
    report('Canary (%s): no request answers Checked or Estimated' % mode, not any(status(l) in ('Checked', 'Estimated') for l in lines))
# ---- docs rows (1-based request order, as in tests/dcalc/examples_e2e)
DOCS = {'ls': ('05_live_memory_part2/validation_bundle', ['live_memory.metta', 'memory_goals.metta']),
        'wx': ('06_wmtm_worked_example/validation_bundle', ['wmtm_example.metta', 'live_memory.metta', 'memory_goals.metta'])}
COND = {'ls': [1, 2, 3, 6, 7, 8, 17, 19, 20], 'wx': [1, 2, 3, 6, 7, 8, 11, 12, 13, 15, 16, 17, 18, 19]}
NOBL = {('ls', 1): 6, ('ls', 2): 6, ('ls', 3): 5}   # doc05 Table 5: six, six, five obligations
FORROWS = {'ls': [4, 5, 11, 12, 13, 14, 15, 16, 18], 'wx': [4, 5, 10, 14]}
for doc, (d, files) in DOCS.items():
    for mode in ('--beyond-release', 'release'):
        rc, lines = run(([mode] if mode != 'release' else []) + files, os.path.join(E, d))
        row = lambda i: lines[i - 1] if i <= len(lines) else ''
        report('docs %s (%s): dcalc exit 0' % (doc, mode), rc == 0, rc)
        if mode == 'release':
            ref = list(csv.reader(open(os.path.join(OUTDIR, '%s_release.tsv' % doc)), delimiter='\t'))[1:]
            bad = [(i + 1, status(row(i + 1)), r[2]) for i, r in enumerate(ref) if (status(row(i + 1)), reason(row(i + 1))) != (r[2], r[3])]
            report('Docs %s (release): all %d rows equal the committed release table (status and reason)' % (doc, len(ref)), not bad and len(lines) == len(ref), bad[:5])
            continue
        for i in COND[doc]:
            l = row(i); ok = status(l) == 'Conditional' and '(TrustedBackend dcalc-lra' in l and all(r == 'Unsat' for _, r in obls(l))
            n = NOBL.get((doc, i)); ok = ok and (n is None or len(obls(l)) == n)
            report('Docs %s %d (beyond): Conditional%s, every obligation unsat' % (doc, i, ' with %d obligations' % n if n else ''), ok, (status(l), reason(l)[:160], len(obls(l))))
        for i in FORROWS[doc]:
            # t-2026-12-19-mettadinc-wx-for-nonsym: these rows now go to the symbolic-For path (docs/FOR_SYMBOLIC.md); their answers are gated by wx_fornonsym/run_fornonsym.py
            l = row(i); report('Docs %s %d (beyond): answered by the symbolic-For path (Method SymbolicFor), never Checked' % (doc, i), '(Method SymbolicFor)' in l and status(l) in ('Conditional', 'Refuted'), (status(l), reason(l)[:160]))
        report('Docs %s (beyond): no CheckStatistic row answers Checked or Estimated' % doc,
               not any('CheckStatistic' in l and status(l) in ('Checked', 'Estimated') for l in lines))
        if doc == 'wx':
            l = row(9); report('Docs wx 9 (beyond): InvalidInput naming the missing Step snooze (doc06 Table 10)', status(l) == 'InvalidInput' and 'Step snooze' in reason(l), (status(l), reason(l)[:160]))
        else:
            l = row(9); report('Docs ls 9 (beyond): InvalidInput, EngineStat is not a statistic of the store\'s item machine', status(l) == 'InvalidInput' and 'EngineStat' in reason(l), (status(l), reason(l)[:160]))
            l = row(10); report('Docs ls 10 (beyond): Unsupported, BoundedSets stays outside (stop-line)', status(l) == 'Unsupported' and 'BoundedSets' in reason(l), (status(l), reason(l)[:160]))
# ---- agree
s = open(os.path.join(AROOT, 'src', 'dcalc', 'admit.c')).read()
m = re.search(r'M4_LIBS\[\] = \{([^}]*)\}', s)
m4 = re.findall(r'"(\w+)"', m.group(1)) if m else []
report('Agree: Statistics in admit.c M4_LIBS', 'Statistics' in m4, m4)
report('Agree: Parallel and BoundedSets not in admit.c M4_LIBS (stop-lines)', 'Parallel' not in m4 and 'BoundedSets' not in m4, m4)
for f in ('registry/mettadinc_registry.json', 'registry/beyond/mettadinc_registry_beyond.json'):
    r = json.load(open(os.path.join(AROOT, f)))
    libs = r.get('libraries', {})
    report('Agree: every M4_LIBS library is a library of %s' % f, all(x in libs for x in m4), [x for x in m4 if x not in libs])
    report('Agree: %s Statistics constants include Symbolic and Lift' % f, {'Symbolic', 'Lift'} <= set(libs.get('Statistics', {}).get('constants', [])), libs.get('Statistics', {}).get('constants'))
    fr = r.get('first_release', {}).get('libraries', [])
    report('Agree: Statistics not in %s first_release (release 1 unchanged)' % f, 'Statistics' not in fr, fr)
# ---- exact
src = open(os.path.join(AROOT, 'src', 'dcalc', 'ops_stats.c')).read()
code = re.sub(r'/\*.*?\*/', '', src, flags=re.S)
hits = [w for w in ('double', 'float', 'strtod', 'atof', 'math.h', 'fabs', 'long double') if re.search(r'\b%s\b' % re.escape(w), code)]
report('Exact: src/dcalc/ops_stats.c has no floating point (double/float/strtod/atof/math.h)', not hits, hits)
print('wx-stats gates: %s (%d failed)' % ('PASS' if fails == 0 else 'FAIL', fails))
sys.exit(1 if fails else 0)

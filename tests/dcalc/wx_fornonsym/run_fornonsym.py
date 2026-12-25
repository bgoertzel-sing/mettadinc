#!/usr/bin/env python3
"""t-2026-12-19-mettadinc-wx-for-nonsym gates: symbolic (For $v C) over non-symbol carriers, beyond release only
(docs/FOR_SYMBOLIC.md).
  canary:   fixtures/fn_canary.metta, known answers in beyond mode.  Conditional on dcalc-lra and never Checked when
            every negation is unsatisfiable.  Refuted when there is a witness, and every witness must be replayed
            independently by ls_eval.  Le5 needs a parameter above 1000, so no finite prefix finds it.  InvalidInput
            when an action leaves the carrier.  Unsupported for a nonlinear body and for an unbuilt request.
            Release mode: every row is refused as at the start commit.
  release:  fixtures/fn_release.metta, a first-release module whose release answer is the Families For refusal.
            Release mode keeps that refusal.  In beyond mode, an Int parameter carrier is Unsupported.
  stoplines: fixtures/fn_stoplines.metta.  Parallel and BoundedSets are refused in both modes.
  docs:     the doc05 (ls) and doc06 (wx) rows whose first refusal at the start commit was For over a non-symbol
            carrier (for_rows_at_start.tsv).  In beyond mode, CheckNow/CheckUpdates rows equal the document's
            expected answer (examples_e2e/doc_expected.tsv), and every Refuted witness is replayed by ls_eval.
            CheckBlockPartition/CheckImplementation rows equal it too (built by step 21, gates in wx_lsmotiv).  The
            other rows are Unsupported, naming the request.  None is Checked.  Release mode: every ls/wx row equals
            the committed release table.
  names:    the added code names no declaration of the documents (U1).
DCALC_FN_DC overrides the dcalc binary and DCALC_FN_ROOT the tree read by names (run_fornonsym_mutants.py)."""
import csv, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
DC = os.environ.get('DCALC_FN_DC') or os.path.join(ROOT, 'build', 'dcalc', 'dcalc')
AROOT = os.environ.get('DCALC_FN_ROOT') or ROOT
FX = os.path.join(HERE, 'fixtures')
E = os.path.join(ROOT, 'docs', 'e0', 'docs')
E2E = os.path.join(ROOT, 'tests', 'dcalc', 'examples_e2e')
sys.path.insert(0, HERE)
import replay_witness   # noqa: E402
fails = 0
def report(name, ok, det=''):
    global fails
    print('%s  %s%s' % ('PASS' if ok else 'FAIL', name, '' if ok else '  :: %s' % (det,)))
    if not ok: fails += 1
def run(args, cwd):
    p = subprocess.run([DC] + args, cwd=cwd, capture_output=True, text=True, timeout=1200)
    return p.returncode, [l for l in p.stdout.splitlines() if ' => (Result ' in l]
def status(l): m = re.search(r'\(Result \(Status (\w+)\)', l); return m.group(1) if m else None
def reason(l): m = re.search(r'\(Reason "((?:[^"\\]|\\.)*)"\)', l); return m.group(1) if m else ''
def wobl(l): m = re.search(r'\(Witness \(Obligation "([^"]*)"\)', l); return m.group(1) if m else None
def req_of(l): m = re.match(r'(\S+) \((\w+) (\w+)', l); return m.group(1), (m.group(2), m.group(3))
COND = lambda l: '(TrustedBackend dcalc-lra' in l and '(Replayed False)' in l
FORP = 'symbolic For (beyond release): '

# ---------- canary ----------
CAN = os.path.join(FX, 'fn_canary.metta')
CANARY = [('CheckNow LowGate', 'Conditional', None), ('CheckUpdates LowGate', 'Refuted', 'update push'),
          ('CheckNow Exact', 'Conditional', None), ('CheckUpdates Exact', 'Conditional', None),
          ('CheckNow LowForHalf', 'Refuted', 'now half'), ('CheckUpdates SwOnly', 'InvalidInput', 'closed pull'),
          ('CheckUpdates SwGrow', 'Unsupported', None), ('CheckUpdates Le5', 'Refuted', 'update dbl'),
          ('MinimizeForQueries Pusher', 'Unsupported', None)]
rc, out = run(['--beyond-release', 'fn_canary.metta'], FX)
report('Canary (beyond): exit 0, %d results' % len(CANARY), rc == 0 and len(out) == len(CANARY), (rc, len(out)))
for (rq, st, ob), l in zip(CANARY, out):
    ok = status(l) == st and ('(Method SymbolicFor)' in l or st == 'Unsupported')
    if st == 'Conditional': ok = ok and COND(l)
    if ob: ok = ok and wobl(l) == ob and '(Replayed True)' in l
    if st == 'Unsupported' and rq.startswith('Min'): ok = ok and reason(l).startswith(FORP + 'MinimizeForQueries')
    if st == 'Unsupported' and 'SwGrow' in rq: ok = ok and 'nonlinear' in reason(l)
    report('Canary (beyond): %s -> %s%s' % (rq, st, ' (' + ob + ')' if ob else ''), ok, l[-300:])
    if ob:
        mod, req = req_of(l); r, det = replay_witness.replay([CAN], mod, req, l)
        report('Canary (beyond): %s witness replayed by ls_eval' % rq, r, det)
    if 'Le5' in rq:
        k = re.search(r'\("\$k" (\S+)\)', l)
        report('Canary (beyond): Le5 witness parameter is above 1000 (no finite prefix of Amt finds it)', bool(k) and replay_witness.Fraction(k.group(1)) > 1000, k and k.group(1))
rc, out = run(['fn_canary.metta'], FX)
report('Canary (release): %d results, all Unsupported (RationalArith outside the first release)' % len(CANARY),
       len(out) == len(CANARY) and all(status(l) == 'Unsupported' and reason(l) == 'library RationalArith is outside the first release' for l in out), out[:1])

# ---------- release reaches the For refusal (fixtures/fn_release.metta, a first-release module) ----------
FAM = 'Families: (For $v C) on a machine entry needs a symbol carrier C'
rc, out = run(['fn_release.metta'], FX)
report('Release fixture (release): both rows keep the Families For refusal', len(out) == 2 and all(status(l) == 'Unsupported' and reason(l) == FAM for l in out), [reason(l) for l in out])
rc, out = run(['--beyond-release', 'fn_release.metta'], FX)
report('Release fixture (beyond): CheckNow R Conditional (Bool states), CheckUpdates R Unsupported (the parameter carrier is Int)',
       len(out) == 2 and status(out[0]) == 'Conditional' and COND(out[0]) and status(out[1]) == 'Unsupported' and 'carrier type Int is outside' in reason(out[1]), [l[-200:] for l in out])

# ---------- stop-lines ----------
for mode, args in (('beyond', ['--beyond-release']), ('release', [])):
    rc, out = run(args + ['fn_stoplines.metta'], FX)
    want = ['Parallel', 'Parallel', 'BoundedSets', 'BoundedSets'] if mode == 'beyond' else ['RationalArith'] * 4
    report('Stop-lines (%s): Parallel/BoundedSets modules stay refused' % mode,
           len(out) == 4 and all(status(l) == 'Unsupported' and reason(l) == 'library %s is outside the first release' % w for l, w in zip(out, want)), [reason(l) for l in out])

# ---------- documents ----------
exp = {}
for r in csv.reader(open(os.path.join(E2E, 'doc_expected.tsv')), delimiter='\t'):
    if len(r) >= 3 and r[1].isdigit(): exp[(r[0], int(r[1]))] = r[2]
rows = list(csv.reader(open(os.path.join(HERE, 'for_rows_at_start.tsv')), delimiter='\t'))[1:]
DOCS = {'ls': ('05_live_memory_part2/validation_bundle', ['live_memory.metta', 'memory_goals.metta']),
        'wx': ('06_wmtm_worked_example/validation_bundle', ['wmtm_example.metta', 'live_memory.metta', 'memory_goals.metta'])}
report('Docs: 22 rows listed at the start commit (ls 18, wx 4)', len(rows) == 22, len(rows))
for doc, (d, files) in DOCS.items():
    cwd = os.path.join(E, d)
    rc, out = run(['--beyond-release'] + files, cwd)
    for r in rows:
        if r[0] != doc: continue
        i = int(r[1]); l = out[i - 1] if len(out) >= i else ''
        name = 'Docs %s %d %s (beyond)' % (doc, i, r[3][:40])
        if r[3].startswith(('(CheckNow ', '(CheckUpdates ')):
            want = exp.get((doc, i), '')
            ok = status(l) == want and '(Method SymbolicFor)' in l and (want != 'Conditional' or COND(l))
            report('%s: %s as the document (%s)' % (name, want, doc), ok, (status(l), reason(l)[:200]))
            if status(l) == 'Refuted':
                mod, req = req_of(l); ok2, det = replay_witness.replay([os.path.join(cwd, f) for f in files], mod, req, l)
                report('%s: witness replayed by ls_eval' % name, ok2, det)
        elif r[3].startswith(('(CheckBlockPartition ', '(CheckImplementation ')):   # built by step 21 (docs/LS_MOTIVATION.md); its gates are wx_lsmotiv
            want = exp.get((doc, i), '')
            report('%s: %s as the document (%s), by the step 21 path' % (name, want, doc), status(l) == want and re.search(r'\(Method Symbolic(Induction|Grade)\)', l) and (want != 'Conditional' or COND(l)), (status(l), reason(l)[:200]))
        else:
            rq = r[3][1:].split(' ')[0]
            report('%s: Unsupported, naming %s' % (name, rq), status(l) == 'Unsupported' and reason(l).startswith(FORP + rq + ' on a machine'), (status(l), reason(l)[:200]))
        report('%s: never Checked' % name, status(l) != 'Checked', status(l))
    rc, out = run(files, cwd)
    tab = list(csv.reader(open(os.path.join(E2E, 'out', doc + '_release.tsv')), delimiter='\t'))[1:]
    got = [(status(l), reason(l)) for l in out]
    report('Docs %s (release): every row equals the committed release table (%d rows)' % (doc, len(tab)),
           len(got) == len(tab) and all(g[0] == t[2] for g, t in zip(got, tab)) and not any(FORP in g[1] for g in got), len(got))

# ---------- names (U1) ----------
src = open(os.path.join(AROOT, 'src', 'dcalc', 'ops_stats.c')).read()
i = src.find('T-FOR-NONSYM'); j = src.find('T-LS-MOTIVATION (beyond release only): the interface', i); add = src[i:j if j >= 0 else None] if i >= 0 else ''   # the step 21 section is checked by wx_lsmotiv
add += ''.join(l for l in open(os.path.join(AROOT, 'src', 'dcalc', 'api.c')) if 'for_nonsym' in l or 'for_symbolic' in l)
names = set()
for f in ('05_live_memory_part2/validation_bundle/live_memory.metta', '06_wmtm_worked_example/validation_bundle/wmtm_example.metta'):
    names |= set(re.findall(r'^\s*\((?:Carrier|Map|Machine|Representation|DC\.Module|Statistic) ([A-Za-z][\w-]*)', open(os.path.join(E, f)).read(), re.M))
hit = sorted(n for n in names if re.search(r'"%s"|\b%s\b' % (re.escape(n), re.escape(n)), re.sub(r'/\*.*?\*/', '', add, flags=re.S)) and len(n) > 3)
report('Names: the added code (ops_stats.c T-FOR-NONSYM section, api.c hook) names no document declaration (%d names)' % len(names), bool(add) and not hit, hit)
print('wx_fornonsym gates: %s (%d failed)' % ('PASS' if fails == 0 else 'FAIL', fails))
sys.exit(1 if fails else 0)

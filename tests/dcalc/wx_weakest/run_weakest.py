#!/usr/bin/env python3
"""t-2026-12-22-mettadinc-wx-ex1-weakest gates (docs/WEAKEST_GREEDY_RADIUS.md), beyond release only.
  canary:  fixtures/weakest_canary.metta (hand-computed, see its header).  Beyond: GreedyL {s0 s1}{s2}{s3}
           3/8 Unknown and equal to the oracle greedy() replayed on the kernel, while ExhaustL is {s0 s2}{s1 s3}
           1/2 Checked (greedy and exhaustive disagree); CentersP centers p1 p3, Codes 2, 1 center refuted, every
           Radius check replayed in Python (cover, nearest-center classes, defect, CNF rebuilt and its sha256
           equal to CnfSha256); ColdCenters Checked with representatives p3 and p1; Radius without (Objective
           Codes), Radius with Greedy: Unsupported; Choose naming another Derive: InvalidInput.  With no proof
           backend CentersP is Unsupported.  Release: Greedy, Radius and the Choose form are refused as at base.
  docs:    doc03 ex1 GentleMemory copy with only rows 37, 43, 44 (beyond): WeakestGreedy Checked, 24 classes,
           weakness 1187/16384, Optimality Unknown, equal to greedy() replayed on the kernel (doc03 l.930);
           FewestCenters Checked, 10 centers, 9 refuted (doc03 l.901-913), Radius replay as above, and the doc's
           quoted ten centers cover every state; ColdStoreCenters Checked with 10 classes whose representatives
           are the centers.  Release: the three rows keep the committed release table status and reason.
Needs the pinned proof backend (DCALC_CADICAL, DCALC_CAKE_LPR and their SHA256 pins).
DCALC_WX_DC overrides the build dir; DCALC_WX_NODOCS=1 skips the docs section (run_weakest_mutants.py)."""
import csv, os, re, subprocess, sys
from fractions import Fraction as F
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import weaklib as w
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
DC = os.path.join(os.environ.get('DCALC_WX_DC') or os.path.join(ROOT, 'build', 'dcalc'), 'dcalc')
FX = os.path.join(HERE, 'fixtures')
EX1 = os.path.join(ROOT, 'docs', 'e0', 'docs', '03_four_worked_examples', 'validation_bundles', 'ex1_belief_memory')
OUTDIR = os.path.join(ROOT, 'tests', 'dcalc', 'examples_e2e', 'out')
fails = 0
def report(name, ok, det=''):
    global fails
    print('%s  %s%s' % ('PASS' if ok else 'FAIL', name, '' if ok else '  :: %s' % (str(det)[:300],)), flush=True)
    if not ok: fails += 1
def status(l): m = re.search(r'\(Result \(Status (\w+)\)', l or ''); return m.group(1) if m else 'MISSING'
def reason(l): m = re.search(r'\(Reason "((?:[^"\\]|\\.)*)"\)', l or ''); return m.group(1) if m else ''
def run(args, cwd, env=None):
    p = subprocess.run([DC] + args, cwd=cwd, capture_output=True, text=True, timeout=3600, env=env)
    rows = {}
    for l in p.stdout.splitlines():
        m = re.match(r'^(\S+) (.*?) => (\(Result .*)$', l)
        if m: rows[m.group(2)] = m.group(3)
    return p.returncode, rows
def radius_bad(l, states, lim):
    try: return w.check_radius(w.parse(l), states, lim)
    except Exception as x: return ['replay raised %r (answer lacks a Radius field)' % (x,)]
def val(l, head):
    x = w.find(w.find(w.parse(l), 'Value'), head); return w.text(x) if x is not None else None
if not all(os.environ.get(v) for v in ('DCALC_CADICAL', 'DCALC_CAKE_LPR', 'DCALC_CADICAL_SHA256', 'DCALC_CAKE_LPR_SHA256')):
    print('FAIL  proof backend pins exported (DCALC_CADICAL, DCALC_CAKE_LPR, *_SHA256)'); sys.exit(1)
L = ['s0', 's1', 's2', 's3']; P = ['p%d' % i for i in range(6)]; T = F(1, 10)
# ---- canary, beyond
rc, b = run(['--beyond-release', 'weakest_canary.metta'], FX)
report('Canary (--beyond-release): exit 0 and 7 rows', rc == 0 and len(b) == 7, (rc, len(b)))
g, e, c, cc = b.get('GreedyL'), b.get('ExhaustL'), b.get('CentersP'), b.get('ColdCenters')
report('Canary (--beyond-release): GreedyL Checked {s0 s1}{s2}{s3} 3/8 Unknown',
       status(g) == 'Checked' and val(g, 'Partition') == '(Partition (Block s0 s1) (Block s2) (Block s3))'
       and val(g, 'Weakness') == '(Weakness 3/8)' and val(g, 'Optimality') == '(Optimality Unknown)', (g or '')[:400])
try: gok = w.canonical(w.blocks(w.parse(g), L)) == w.canonical(w.greedy(w.kernel(w.parse(g), L), T))
except Exception as x: gok = False
report('Canary (--beyond-release): GreedyL = oracle greedy() on its kernel', gok)
report('Canary (--beyond-release): ExhaustL Checked {s0 s2}{s1 s3} 1/2 Checked (disagrees with Greedy)',
       status(e) == 'Checked' and val(e, 'Partition') == '(Partition (Block s0 s2) (Block s1 s3))'
       and val(e, 'Weakness') == '(Weakness 1/2)' and val(e, 'Optimality') == '(Optimality Checked)', (e or '')[:400])
report('Canary (--beyond-release): CentersP Checked, centers p1 p3, Codes 2, Kind Radius, Optimality Checked',
       status(c) == 'Checked' and val(c, 'Representatives') == '(Representatives p1 p3)' and val(c, 'Codes') == '(Codes 2)'
       and val(c, 'Kind') == '(Kind Radius)' and val(c, 'Optimality') == '(Optimality Checked)'
       and val(c, 'Partition') == '(Partition (Block p0 p3 p5) (Block p1 p2 p4))', (c or '')[:400])
bad = radius_bad(c, P, T) if c else ['no row']
report('Canary (--beyond-release): CentersP Radius replay (cover, classes, defect, refuted CNF sha256)', not bad, bad)
report('Canary (--beyond-release): ColdCenters Checked, representatives p3 and p1, defect 1/10',
       status(cc) == 'Checked' and val(cc, 'Representatives') == '(Representatives (Class 0 (Block p0 p3 p5) p3) (Class 1 (Block p1 p2 p4) p1))'
       and val(cc, 'Defect') == '(Defect (Interval 1/10 1/10))', (cc or '')[:400])
report('Canary (--beyond-release): Radius without (Objective Codes) Unsupported',
       status(b.get('RadiusNoObj')) == 'Unsupported' and reason(b.get('RadiusNoObj')) == 'WeakestWithin: (Kind Radius) is supported only with (Objective Codes), the fewest centers')
report('Canary (--beyond-release): Radius with (Search Greedy) Unsupported',
       status(b.get('RadiusGreedy')) == 'Unsupported' and 'Greedy' in reason(b.get('RadiusGreedy')))
report('Canary (--beyond-release): Choose naming another Derive InvalidInput',
       status(b.get('ChooseOther')) == 'InvalidInput' and reason(b.get('ChooseOther')) == 'InduceApprox: (Choose (Output CentersP Representatives)) must name the Derive of field 1')
env = {k: v for k, v in os.environ.items() if not k.startswith('DCALC_CA')}
rc, nb = run(['--beyond-release', 'weakest_canary.metta'], FX, env)
report('Canary (no proof backend): CentersP Unsupported (lower bound needs a proof backend)',
       status(nb.get('CentersP')) == 'Unsupported' and reason(nb.get('CentersP')).startswith('WeakestWithin: (Kind Radius) needs a checked lower bound'), reason(nb.get('CentersP')))
report('Canary (no proof backend): GreedyL unchanged', nb.get('GreedyL') == g)
# ---- canary, release
rc, r = run(['weakest_canary.metta'], FX)
want = {'GreedyL': ('Unsupported', 'WeakestWithin: search Greedy is outside the M2 fragment'),
        'CentersP': ('Unsupported', 'WeakestWithin: defect kind Radius is outside the M2 fragment'),
        'RadiusNoObj': ('Unsupported', 'WeakestWithin: defect kind Radius is outside the M2 fragment'),
        'RadiusGreedy': ('Unsupported', 'WeakestWithin: defect kind Radius is outside the M2 fragment'),
        'ColdCenters': ('Unsupported', 'InduceApprox: premise Derive CentersP is outside the M2 fragment'),
        'ChooseOther': ('InvalidInput', 'InduceApprox: field 1 is not (Representatives Center|First|(Choose map)), (Within b) or (Discount g)')}
for k, (s, why) in want.items():
    report('Canary (release): %s %s (%s)' % (k, s, why), (status(r.get(k)), reason(r.get(k))) == (s, why), (status(r.get(k)), reason(r.get(k))))
report('Canary (release): ExhaustL Checked as in beyond', status(r.get('ExhaustL')) == 'Checked' and val(r.get('ExhaustL'), 'Partition') == val(e, 'Partition') if e else False)
# ---- docs: doc03 ex1 with only rows 37 (WeakestGreedy), 43 (FewestCenters), 44 (ColdStoreCenters)
if os.environ.get('DCALC_WX_NODOCS') != '1':
    import tempfile
    KEEP = ('!(dc.run GentleMemory WeakestGreedy)', '!(dc.run GentleMemory FewestCenters)', '!(dc.run GentleMemory ColdStoreCenters)')
    src = open(os.path.join(EX1, 'belief_memory.metta')).read().splitlines()
    report('Docs ex1: the three rows are in belief_memory.metta', all(k in src for k in KEEP))
    td = tempfile.mkdtemp(prefix='wxw-docs-', dir=os.path.join(ROOT, 'build'))
    open(os.path.join(td, 'ex1_three.metta'), 'w').write('\n'.join(l for l in src if not l.startswith('!(') or l.strip() in KEEP) + '\n')
    S = ['(Tuple %d %d)' % (a, x) for a in range(16) for x in range(16)]   # Belief = Product Count Count, declaration order
    rc, d = run(['--beyond-release', 'ex1_three.metta'], td)
    report('Docs ex1 (--beyond-release): exit 0 and 3 rows', rc == 0 and len(d) == 3, (rc, list(d)))
    g, c, cs = d.get('WeakestGreedy'), d.get('FewestCenters'), d.get('ColdStoreCenters')
    if g:
        gb = w.blocks(w.parse(g), S)
        report('Docs ex1 (--beyond-release): WeakestGreedy Checked, 24 classes, 1187/16384, Unknown (doc03 l.930-931, Table 8)',
               status(g) == 'Checked' and len(gb) == 24 and val(g, 'Weakness') == '(Weakness 1187/16384)' and val(g, 'Optimality') == '(Optimality Unknown)',
               (status(g), len(gb), val(g, 'Weakness')))
        report('Docs ex1 (--beyond-release): WeakestGreedy blocks listed in Belief declaration order (state order check)',
               all(b == sorted(b) for b in gb) and [b[0] for b in gb] == sorted(b[0] for b in gb))
        D = w.kernel(w.parse(g), S)
        report('Docs ex1 (--beyond-release): WeakestGreedy = oracle greedy() replayed on its kernel', w.canonical(gb) == w.canonical(w.greedy(D, F(1, 5))))
        report('Docs ex1 (--beyond-release): WeakestGreedy defect = replayed diameter, within 1/5',
               val(g, 'Defect') == '(Defect (Interval %s %s))' % ((w.diameter(gb, D),) * 2) and w.diameter(gb, D) <= F(1, 5), val(g, 'Defect'))
    else: report('Docs ex1 (--beyond-release): WeakestGreedy row present', False)
    if c:
        report('Docs ex1 (--beyond-release): FewestCenters Checked, 10 centers, 9 refuted (doc03 l.901-913, Table 8)',
               status(c) == 'Checked' and val(c, 'Codes') == '(Codes 10)' and '(Refutes (Centers 9))' in c and val(c, 'Optimality') == '(Optimality Checked)', (status(c), val(c, 'Codes')))
        bad = radius_bad(c, S, F(1, 5))
        report('Docs ex1 (--beyond-release): FewestCenters Radius replay (cover, classes, defect, refuted CNF sha256)', not bad, bad)
        D = w.kernel(w.parse(c), S); q = [a * 16 + x for a, x in ((0, 0), (0, 2), (0, 8), (1, 2), (2, 0), (3, 11), (4, 2), (7, 8), (8, 0), (11, 3))]
        report('Docs ex1 (--beyond-release): the ten centers quoted by doc03 l.912-913 cover every state within 1/5 on the kernel',
               all(any(D[x][k] <= F(1, 5) for k in q) for x in range(256)))
    else: report('Docs ex1 (--beyond-release): FewestCenters row present', False)
    if cs and c:
        cen = w.find(w.find(w.parse(c), 'Value'), 'Representatives')[1:]
        cl = w.find(w.find(w.parse(cs), 'Value'), 'Representatives')[1:]
        report('Docs ex1 (--beyond-release): ColdStoreCenters Checked, 10 classes, representatives = the FewestCenters centers, classes = its partition',
               status(cs) == 'Checked' and len(cl) == 10 and sorted(w.text(x[3]) for x in cl) == sorted(w.text(x) for x in cen)
               and sorted(w.text(x[2]) for x in cl) == sorted(w.text(b) for b in w.find(w.find(w.parse(c), 'Value'), 'Partition')[1:]), (status(cs), len(cl)))
    else: report('Docs ex1 (--beyond-release): ColdStoreCenters row present', False, status(cs))
    rc, d = run(['ex1_three.metta'], td)
    rel = {r['request']: (r['status'], r['reason']) for r in csv.DictReader(open(os.path.join(OUTDIR, 'ex1_release.tsv')), delimiter='\t') if r['module'] == 'GentleMemory'}
    for k in ('WeakestGreedy', 'FewestCenters', 'ColdStoreCenters'):
        report('Docs ex1 (release): %s = committed release table %s' % (k, rel.get(k)), (status(d.get(k)), reason(d.get(k))) == rel.get(k), (status(d.get(k)), reason(d.get(k))))
print('%s  run_weakest: %d failed' % ('PASS' if not fails else 'FAIL', fails))
sys.exit(1 if fails else 0)

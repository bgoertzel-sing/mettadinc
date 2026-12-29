#!/usr/bin/env python3
"""t-2026-12-29-mettadinc-ex1-fewest-codes gates (docs/WEAKEST_CODES.md): (Objective Codes) and (Family F), beyond release only.
  canary:  fixtures/codes_canary.metta (expected answers in its header), each optimum against a brute force over every
           partition / every family member, each certificate replayed; objectives that disagree (StarCodes / StarDefault).
  backend: without a proof backend the refutation case is Unsupported, the clique cases stay Checked.
  release: the forms are refused, default-objective answers unchanged.
  docs:    the seven doc03 ex1 rows, distance tables recomputed from the model, not read from the answer.
Needs the pinned proof backend.  DCALC_WX_DC overrides the build dir; DCALC_WX_NODOCS=1 skips docs (mutants)."""
import os, re, subprocess, sys, tempfile
from fractions import Fraction as F
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import codeslib as w
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
DC = os.path.join(os.environ.get('DCALC_WX_DC') or os.path.join(ROOT, 'build', 'dcalc'), 'dcalc')
FX = os.path.join(HERE, 'fixtures')
EX1 = os.path.join(ROOT, 'docs', 'e0', 'docs', '03_four_worked_examples', 'validation_bundles', 'ex1_belief_memory')
fails = 0
def report(name, ok, det=''):
    global fails
    print('%s  %s%s' % ('PASS' if ok else 'FAIL', name, '' if ok else '  :: %s' % (str(det)[:300],)), flush=True)
    if not ok: fails += 1
def status(l): m = re.search(r'\(Result \(Status (\w+)\)', l or ''); return m.group(1) if m else 'MISSING'
def reason(l): m = re.search(r'\(Reason "((?:[^"\\]|\\.)*)"\)', l or ''); return m.group(1) if m else ''
def run(args, cwd, env=None):
    p = subprocess.run([DC] + args, cwd=cwd, capture_output=True, text=True, timeout=3600, env=env); rows = {}
    for l in p.stdout.splitlines():
        m = re.match(r'^(\S+) (.*?) => (\(Result .*)$', l)
        if m: rows[m.group(2)] = m.group(3)
    return p.returncode, rows
def guard(f, *a):
    try: return f(*a)
    except Exception as x: return ['replay raised %r' % (x,)]
def val(l, h):
    try: return w.field(w.parse(l), h)
    except Exception: return None
if not all(os.environ.get(v) for v in ('DCALC_CADICAL', 'DCALC_CAKE_LPR', 'DCALC_CADICAL_SHA256', 'DCALC_CAKE_LPR_SHA256')):
    print('FAIL  proof backend pins exported (DCALC_CADICAL, DCALC_CAKE_LPR, *_SHA256)'); sys.exit(1)

B, R = 'Canary (--beyond-release): ', 'Canary (release): '
K = list('abcdwxyz'); C5 = ['c%d' % i for i in range(5)]; FS = ['t0', 't1', 'u0', 'u1']
Q = [(p, n) for p in range(4) for n in range(4)]; QS = ['(Tuple %d %d)' % s for s in Q]
def tab(states, near, lo=F(1, 10)):
    ok = {frozenset(x.split()) for x in near}
    return [[F(0) if x == y else lo if frozenset((x, y)) in ok else F(1) for y in states] for x in states]
star = tab(K, ['a b', 'a c', 'a d', 'b c', 'b d', 'c d', 'a w', 'b x', 'c y', 'd z'])
ring = tab(C5, ['c0 c1', 'c1 c2', 'c2 c3', 'c3 c4', 'c0 c4'])
def fade(g):
    o = [F(0), F(0), F(0), F(1, 5)]; s = [2, 3, 2, 3]
    return [[max(abs(o[x] - o[y]), g * abs(o[s[x]] - o[s[y]])) for y in range(4)] for x in range(4)]
rr = [F(0), F(2, 3), F(1, 3), F(1)]
grid = [[max(abs(rr[a] - rr[c]), abs(rr[b] - rr[d])) for c, d in Q] for a, b in Q]
T, U = F(1, 10), F(1, 3)
rc, b = run(['--beyond-release', 'codes_canary.metta'], FX)
report(B + 'exit 0 and 15 rows', rc == 0 and len(b) == 15, (rc, len(b)))
for nm, st, D, bd, k in (('StarCodes', K, star, T, 4), ('RingCodes', C5, ring, T, 3), ('FadeCodes', FS, fade(F(1)), T, 3), ('FadeHalf', FS, fade(F(1, 2)), T, 2), ('GridCodes', QS, grid, U, 4)):
    l = b.get(nm)
    report(B + '%s Checked, %d codes' % (nm, k), status(l) == 'Checked' and val(l, 'Codes') == str(k), (status(l), val(l, 'Codes'), reason(l)))
    bad = guard(lambda: w.check_codes(w.parse(l), st, bd) + ([] if w.kernel(w.parse(l), st) == D else ['kernel is not the hand table']))
    report(B + '%s replay (partition, defect, clique or refuted CNF, kernel)' % nm, not bad, bad)
    if len(st) <= 8: bf = w.brute(D, bd); report(B + '%s = brute force minimum over all partitions' % nm, val(l, 'Codes') == str(bf[0]), bf)
bf = w.brute(star, T); sd = b.get('StarDefault')
nd = len(w.blocks(w.parse(sd), K)) if status(sd) == 'Checked' else None
report(B + 'StarDefault (largest weakness) has 5 classes, weakness 5/16: the objectives disagree', nd == 5 == bf[2] and val(sd, 'Weakness') == '5/16' and bf[0] == 4, (nd, bf))
def part(l): return w.text(w.find(w.parse(l), 'Partition')) if status(l) == 'Checked' else None
report(B + 'StarWeakness (Objective Weakness) = StarDefault', part(b.get('StarWeakness')) == part(sd) is not None)
report(B + 'StarCold (InduceApprox on StarCodes) Checked with 4 states', status(b.get('StarCold')) == 'Checked' and val(b.get('StarCold'), 'States') == '4', reason(b.get('StarCold')))
for nm, mem, k, par in (('GridTied', w.bucket_members(4, Q), 9, '(Buckets (Interval 0 0) (Interval 1 2) (Interval 3 3))'),
                        ('GridRound', w.grid_members((1, 3), (2, 3), [rr[p] for p, _ in Q], [rr[n] for _, n in Q]), 6, '(Grid (rp 1) (rn 2))')):
    l = b.get(nm); best, tot, adm = w.best_member(mem, grid, U)
    report(B + '%s Checked, %d codes, member %s' % (nm, k, par), status(l) == 'Checked' and (val(l, 'Codes'), val(l, 'Member')) == (str(k), par) and best[0] == k, (status(l), val(l, 'Codes'), val(l, 'Member'), best))
    bad = guard(lambda: w.check_common(w.parse(l), QS, U)[0] + ([] if ('(Count %d) (Admissible %d)' % (tot, adm)) in l else ['member counts'])
                + ([] if w.canonical(w.blocks(w.parse(l), QS)) == w.canonical([[i for i in range(16) if best[2][i] == c] for c in set(best[2])]) else ['classes']))
    report(B + '%s replay (classes of the best member, defect, counts)' % nm, not bad, bad)
for nm, s, frag in (('GridUntied', 'Unsupported', 'Tied True'), ('GridEmpty', 'Unsupported', 'no member of family Coarse'), ('FamilyDefault', 'Unsupported', 'only with'),
                    ('FamilyOther', 'InvalidInput', 'is of machine Grid, not Star'), ('CodesGreedy', 'Unsupported', '(Search Greedy) with (Objective Codes)')):
    report(B + '%s %s' % (nm, s), status(b.get(nm)) == s and frag in reason(b.get(nm)), (status(b.get(nm)), reason(b.get(nm))))
os.makedirs(os.path.join(ROOT, 'build'), exist_ok=True)
td = tempfile.mkdtemp(prefix='wxc-', dir=os.path.join(ROOT, 'build')); src = open(os.path.join(FX, 'codes_canary.metta')).read()
for nm, a, c in (('undeclared family', '(Family Coarse)', '(Family Nowhere)'), ('unknown objective', '(Objective Weakness)', '(Objective Size)')):
    open(os.path.join(td, 'bad.metta'), 'w').write(src.replace(a, c)); _, x = run(['--beyond-release', 'bad.metta'], td)
    report(B + '%s InvalidInput' % nm, src.count(a) == 1 and status(x.get('GridEmpty' if 'family' in nm else 'StarWeakness')) == 'InvalidInput')
# ---- 40 random 7-state distance tables (fixed seed), each optimum against the brute force over all 877 partitions
import random
rnd = random.Random(20261229); V = ['v%d' % i for i in range(7)]; mods, tabs = [], []
for t in range(40):
    dens = 9 if t % 2 else rnd.choice((3, 5, 7)); D = [[F(0)] * 7 for _ in V]
    for x in range(7):
        for y in range(x + 1, 7): D[x][y] = D[y][x] = F(rnd.randint(0, 2), 10) if rnd.randint(1, 10) <= dens else F(rnd.randint(3, 10), 10)
    if t % 2:   # odd tables: v0..v4 form a ring of compatible pairs, so the clique bound is often one short
        for x in range(5):
            for y in range(x + 1, 5): D[x][y] = D[y][x] = F(rnd.randint(1, 2), 10) if y - x in (1, 4) else F(rnd.randint(3, 10), 10)
    ent = ' '.join('(%s %s (Rat %d %d))' % (V[x], V[y], (1 - D[x][y]).numerator, (1 - D[x][y]).denominator) for x in range(7) for y in range(x + 1, 7))
    mods.append('(DC.Module Rnd%d (Profile Graded) (Carrier S (Of Symbol) (Enum %s)) (Map i (From S) (To S) (Cases %s)) (Tolerance T (On S) (SymmetricTable (Diagonal 1) %s)) '
                '(Machine M (States S) (Observe o i (Values T)) (Action a i)) (Measure U (On S) (Uniform)) '
                '(Derive Codes%d (WeakestWithin M (Within (Rat 1 5)) (Under U) (Objective Codes) (Search Exhaustive))))' % (t, ' '.join(V), ' '.join('(%s %s)' % (v, v) for v in V), ent, t)); tabs.append(D)
bad, kinds, disagree = [], {}, 0
for t, (mt, D) in enumerate(zip(mods, tabs)):
    open(os.path.join(td, 'rnd.metta'), 'w').write(mt + '\n!(dc.run Rnd%d Codes%d)\n' % (t, t)); _, x = run(['--beyond-release', 'rnd.metta'], td); l = x.get('Codes%d' % t)
    if status(l) != 'Checked': bad.append((t, status(l), reason(l))); continue
    bf = w.brute(D, F(1, 5)); disagree += bf[0] != bf[2]; c = guard(lambda: w.check_codes(w.parse(l), V, F(1, 5)) + ([] if w.kernel(w.parse(l), V) == D else ['kernel']))
    kd = 'refutation' if 'ColoringRefutation' in l else 'clique'; kinds[kd] = kinds.get(kd, 0) + 1
    if c or val(l, 'Codes') != str(bf[0]): bad.append((t, c, val(l, 'Codes'), bf))
report(B + '40 random tables: Codes = brute force minimum, certificates replay, both certificate kinds occur', not bad and len(kinds) == 2, (bad[:3], kinds))
print('INFO  random tables: certificates %s; %d of 40 where the largest-weakness partition has more codes' % (sorted(kinds.items()), disagree))
env = {k: v for k, v in os.environ.items() if not k.startswith('DCALC_CA')}
_, nb = run(['--beyond-release', 'codes_canary.metta'], FX, env)
report('No proof backend: RingCodes Unsupported', status(nb.get('RingCodes')) == 'Unsupported' and 'refutation' in reason(nb.get('RingCodes')), reason(nb.get('RingCodes')))
report('No proof backend: StarCodes and GridTied as with it', nb.get('StarCodes') == b.get('StarCodes') and nb.get('GridTied') == b.get('GridTied'))
# doc03 l.1106-1107: a refutation whose proof is not replayed yields Conditional with the solver's trusted-backend assumption
so = {k: v for k, v in os.environ.items() if not k.startswith('DCALC_CAKE_LPR')}
_, ns = run(['--beyond-release', 'codes_canary.metta'], FX, so); l = ns.get('RingCodes') or ''
report('Solver only (pinned CaDiCaL, no checker): RingCodes Conditional, 3 codes, SolverRefutation, Replayed False',
       status(l) == 'Conditional' and val(l, 'Codes') == '3' and '(Optimality Conditional)' in l and '(Kind SolverRefutation)' in l and '(Replayed False)' in l, (status(l), reason(l)))
m = re.search(r'\(Assumptions \(TrustedBackend cadical 3\.0\.1 SAT "([0-9a-f]{64})"\)\)', l)
report('Solver only: assumption names the solver and the CNF sha256', m is not None, l[-300:])
report('Solver only: partition and clique as with the checker', guard(lambda: [w.text(w.find(w.parse(l), h)) for h in ('Partition', 'Clique')]) == guard(lambda: [w.text(w.find(w.parse(b.get('RingCodes')), h)) for h in ('Partition', 'Clique')]) and part(b.get('RingCodes')) is not None)
report('Solver only: StarCodes and GridTied as with the checker (no assumption)', ns.get('StarCodes') == b.get('StarCodes') and ns.get('GridTied') == b.get('GridTied'))
up = dict(so, DCALC_CADICAL_SHA256='0' * 64)
_, nu = run(['--beyond-release', 'codes_canary.metta'], FX, up)
report('Solver with a wrong sha256 pin, no checker: RingCodes Unsupported', status(nu.get('RingCodes')) == 'Unsupported', status(nu.get('RingCodes')))
bc = dict(os.environ, DCALC_CAKE_LPR_SHA256='0' * 64)
_, nc_ = run(['--beyond-release', 'codes_canary.metta'], FX, bc)
report('Checker configured with a wrong pin: RingCodes Unsupported, never Conditional or Checked', status(nc_.get('RingCodes')) == 'Unsupported', status(nc_.get('RingCodes')))
rc, r = run(['codes_canary.metta'], FX)
adm = [n for n in r if n != 'StarDefault' and status(r[n]) not in ('InvalidInput', 'Unsupported')]
report(R + 'every Codes, Weakness and Family form refused', len(r) == 15 and not adm, adm or len(r))
report(R + 'StarDefault Checked as in beyond', part(r.get('StarDefault')) == part(sd) is not None)

if os.environ.get('DCALC_WX_NODOCS') != '1':
    A = 'Docs ex1 (--beyond-release): '
    ROWS = [('BeliefMemory', 'FewestAtFifth', 0, F(1), F(1, 5), 225, 'l.1086'), ('BeliefMemory', 'FewestAtHalf', 0, F(1), F(1, 2), 17, 'l.1086'),
            ('GentleMemory', 'Fewest', 1, F(1), F(1, 5), 21, 'l.1088'), ('GentleMemory', 'FewestDiscounted', 1, F(9, 10), F(1, 10), 54, 'l.922-924')]
    keep = ['!(dc.run %s %s)' % (r[0], r[1]) for r in ROWS] + ['!(dc.run GentleMemory %s)' % x for x in ('BestBuckets', 'BestGrid', 'ColdStoreBest')]
    L = open(os.path.join(EX1, 'belief_memory.metta')).read().splitlines()
    report('Docs ex1: the seven rows are in belief_memory.metta', all(k in L for k in keep))
    open(os.path.join(td, 'ex1_seven.metta'), 'w').write('\n'.join(l for l in L if not l.startswith('!(') or l.strip() in keep) + '\n')
    S = ['(Tuple %d %d)' % s for s in w.STATES]; rc, d = run(['--beyond-release', 'ex1_seven.metta'], td)
    report(A + 'exit 0 and 7 rows', rc == 0 and len(d) == 7, (rc, list(d))); G = w.distance(1); DT = {(0, F(1)): w.distance(0), (1, F(1)): G}
    for mod, nm, gen, g, bd, k, ref in ROWS:
        l = d.get(nm); D = DT[gen, g] if (gen, g) in DT else w.distance(gen, g)
        report(A + '%s Checked, %d codes (doc03 %s)' % (nm, k, ref), status(l) == 'Checked' and val(l, 'Codes') == str(k), (status(l), val(l, 'Codes'), reason(l)))
        bad = guard(lambda: w.check_codes(w.parse(l), S, bd) + ([] if w.kernel(w.parse(l), S) == D else ['kernel is not the model table']))
        report(A + '%s replay (partition, defect, clique or refuted CNF, kernel = model table)' % nm, not bad, bad)
    for nm, mem, k, par in (('BestBuckets', w.bucket_members(16, w.STATES), 49, '(Buckets %s)' % ' '.join('(Interval %d %d)' % x for x in ((0, 0), (1, 1), (2, 2), (3, 4), (5, 7), (8, 10), (11, 15)))),
                            ('BestGrid', w.grid_members((1, 40), (1, 40), w.SV, w.CV), 43, '(Grid (strength 10) (confidence 7))')):
        l = d.get(nm); best, tot, adm = w.best_member(mem, G, F(1, 5))
        report(A + '%s Checked, %d codes, member %s (doc03 l.925-928)' % (nm, k, par), status(l) == 'Checked' and (val(l, 'Codes'), val(l, 'Member')) == (str(k), par) and best[0] == k, (status(l), val(l, 'Codes'), val(l, 'Member'), best[:2]))
        bad = guard(lambda: w.check_common(w.parse(l), S, F(1, 5))[0] + ([] if ('(Count %d) (Admissible %d)' % (tot, adm)) in l else ['member counts'])
                    + ([] if w.canonical(w.blocks(w.parse(l), S)) == w.canonical([[i for i in range(256) if best[2][i] == c] for c in set(best[2])]) else ['classes']))
        report(A + '%s replay over all %d members (%d admissible)' % (nm, tot, adm), not bad, bad)
    # Table 8 caption (doc03 l.1070-1071) and l.1106-1107: Fewest without proof replay is Conditional on the solver
    open(os.path.join(td, 'ex1_fewest.metta'), 'w').write('\n'.join(x for x in L if not x.startswith('!(') or x.strip() == '!(dc.run GentleMemory Fewest)') + '\n')
    _, ds = run(['--beyond-release', 'ex1_fewest.metta'], td, so); l = ds.get('Fewest') or ''
    report(A + 'Fewest without a checker: Conditional, 21 codes, TrustedBackend cadical (doc03 l.1070-1071, l.1106-1107)',
           status(l) == 'Conditional' and val(l, 'Codes') == '21' and re.search(r'\(Assumptions \(TrustedBackend cadical 3\.0\.1 SAT "[0-9a-f]{64}"\)\)', l) is not None
           and guard(lambda: w.text(w.find(w.parse(l), 'Partition'))) == guard(lambda: w.text(w.find(w.parse(d['Fewest']), 'Partition'))), (status(l), val(l, 'Codes'), reason(l)))
    l = d.get('ColdStoreBest')
    def cold():
        rad, dfc = w.induce(w.blocks(w.parse(d['Fewest']), S), G, 1); iv = w.find(w.find(w.parse(l), 'Value'), 'Defect')[1]
        return [] if (F(val(l, 'Radius')), F(iv[1]), F(iv[2]), val(l, 'States')) == (rad, dfc, dfc, '21') else [(val(l, 'Radius'), iv, rad, dfc)]
    bad = guard(cold); report(A + 'ColdStoreBest Checked, 21 states, radius %s and defect recomputed on the classes of Fewest' % val(l, 'Radius'), status(l) == 'Checked' and not bad, (status(l), bad, reason(l)))
print('wx_codes: %s (%d failures)' % ('PASS' if not fails else 'FAIL', fails)); sys.exit(1 if fails else 0)

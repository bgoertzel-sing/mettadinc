#!/usr/bin/env python3
"""t-2026-12-23-mettadinc-wx-m2-large: independent check of the ten doc04 EvidenceMemory rows (729 states).
The machine, consumers and policies are transcribed here from the module EvidenceMemory (memory_goals.metta,
bundle l.221 ff) as plain Python, sharing no code with dcalc.  Behavioral equivalence is computed by Moore
partition refinement (split by observation, then by successor blocks until stable), which is not the method
dcalc uses (n x n fixed point plus a BFS per pair).  Then, against dcalc --beyond-release:
  rows 38-42: the Partition equals the Moore partition, block for block (2, 5, 5, 5, 25 classes, doc04 l.1349-1351);
  rows 25, 32, 37 Checked and row 30 Refuted, exactly as the oracle decides (Checked iff equal codes imply
         behaviorally equal); row 30's word witness is replayed;
  rows 24, 25, 30, 32, 37: the Prefixpoint kernel lists exactly the behaviorally distinct pairs x < y, each with
         distance 1, no pair missing or extra;
  row 24: Current, Update and Behavioral defects are 1 as the oracle finds, all three witnesses are replayed, and
         the Current witness is the pair doc04 l.1304-1306 names (empty memory / one support and one contradiction
         from c).
DCALC_WX_DC overrides the build dir."""
import itertools, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
DC = os.path.join(os.environ.get('DCALC_WX_DC') or os.path.join(ROOT, 'build', 'dcalc'), 'dcalc')
BD = os.path.join(ROOT, 'docs', 'e0', 'docs', '04_omega_memory_goals_part1', 'validation_bundle')
fails = 0
def report(name, ok, det=''):
    global fails
    print('%s  %s%s' % ('PASS' if ok else 'FAIL', name, '' if ok else '  :: %s' % (str(det)[:300],)), flush=True)
    if not ok: fails += 1
# ---- the model, from the bundle text
S = list(itertools.product(range(3), repeat=6)); IX = {s: i for i, s in enumerate(S)}
def bump(s, k): t = list(s); t[k] = min(2, t[k] + 1); return tuple(t)
ACT = {'%s.%s' % (nm, src): (lambda s, k=o + j: bump(s, k)) for nm, o in (('plus', 0), ('minus', 3)) for j, src in enumerate('abc')}
seen = lambda v: 1 if v else 0
OBS = {'contra': lambda s: sum(s[3:]) >= 1,
       'eff': lambda s: min(2, sum(map(seen, s[:3]))),
       'regen': lambda s: sum(map(seen, s[3:])) >= 2}
MACH = {'Contra': ['contra'], 'Eff': ['eff'], 'Regen': ['regen'], 'ContraRegen': ['contra', 'regen'], 'AllThree': ['contra', 'eff', 'regen']}
def majority(s): p, m = sum(s[:3]), sum(s[3:]); return 'support' if m < p else 'contradict' if p < m else 'tie'
def first(x): return 'more' if sum(map(seen, x)) >= 2 else 'a' if x[0] else 'b' if x[1] else 'c' if x[2] else 'none'
cap = lambda v: min(2, v)
ENC = {'majority': majority, 'counts': lambda s: (cap(sum(s[:3])), cap(sum(s[3:]))),
       'distinct': lambda s: (sum(map(seen, s[:3])), sum(map(seen, s[3:]))),
       'protected': lambda s: (cap(sum(s[:3])), cap(sum(s[3:]))) + tuple(map(seen, s[3:])),
       'minimal': lambda s: (first(s[:3]), first(s[3:]))}
def moore(mach):
    sig = {s: tuple(OBS[o](s) for o in MACH[mach]) for s in S}
    while True:
        new = {s: (sig[s],) + tuple(sig[f(s)] for f in ACT.values()) for s in S}
        ids = {}; new = {s: ids.setdefault(new[s], len(ids)) for s in S}
        if len(ids) == len(set(sig.values())): return new
        sig = new
CLS = {m: moore(m) for m in MACH}
def blocks_of(lab):
    d = {}
    for s in S: d.setdefault(lab[s], set()).add(s)
    return set(frozenset(b) for b in d.values())
# ---- dcalc's answers
p = subprocess.run([DC, '--beyond-release', 'memory_goals.metta'], cwd=BD, capture_output=True, text=True, timeout=3600)
A = {}
for l in p.stdout.splitlines():
    m = re.match(r'^EvidenceMemory (.*?) => (\(Result .*)$', l)
    if m: A[m.group(1)] = m.group(2)
report('dcalc --beyond-release memory_goals.metta answers EvidenceMemory (19 requests)', len(A) == 19, (p.returncode, len(A)))
def status(l): m = re.search(r'\(Result \(Status (\w+)\)', l or ''); return m.group(1) if m else 'MISSING'
TUP = r'\(Tuple ([012](?: [012]){5})\)'
def tup(t): return tuple(map(int, t.split()))
def partition(l):
    i = l.find('(Partition '); j = i; d = 0
    if i < 0: return None
    while True:
        d += {'(': 1, ')': -1}.get(l[j], 0); j += 1
        if d == 0: break
    return [[tup(t) for t in re.findall(TUP, b)] for b in l[i:j].split('(Block ')[1:]]
for row, req, mach, want in ((38, 'ContraMemory', 'Contra', 2), (39, 'EffMemory', 'Eff', 5), (40, 'RegenMemory', 'Regen', 5),
                             (41, 'AnchorMemory', 'ContraRegen', 5), (42, 'FullMemory', 'AllThree', 25)):
    bs = partition(A.get(req, '')) or []; orc = blocks_of(CLS[mach])
    ok = status(A.get(req)) == 'Checked' and len(orc) == want and sum(map(len, bs)) == 729 and set(map(frozenset, bs)) == orc
    report('mg %d %s Checked, partition = Moore partition of %s (%d classes)' % (row, req, mach, want), ok, (status(A.get(req)), len(bs), len(orc)))
def kernel(row, req, mach):
    l = A.get(req, ''); e = re.findall(r'\(Entry %s %s (\S+?)\)' % (TUP, TUP), l)
    got = {(tup(a), tup(b)) for a, b, _ in e}; c = CLS[mach]
    want = {(x, y) for i, x in enumerate(S) for y in S[i + 1:] if c[x] != c[y]}
    report('mg %d %s: kernel = the %d behaviorally distinct pairs of %s, all at distance 1' % (row, req, len(want), mach),
           len(e) == len(got) and got == want and all(d == '1' for _, _, d in e), (len(e), len(got ^ want)))
def run(s, word):
    for a in word: s = ACT[a](s)
    return s
def word_ok(l, enc, mach):
    m = re.search(r'\(WordWitness \(Pair %s %s\).*?\(Word((?: \(Do [\w.]+\))*)\) \(Query (\w+)\) \(Left (\w+)\) \(Right (\w+)\)' % (TUP, TUP), l)
    if not m: return False, 'no WordWitness'
    x, y = tup(m.group(1)), tup(m.group(2)); w = re.findall(r'\(Do ([\w.]+)\)', m.group(3)); q = m.group(4)
    a, b = OBS[q](run(x, w)), OBS[q](run(y, w))
    return q in MACH[mach] and ENC[enc](x) == ENC[enc](y) and a != b and (str(a), str(b)) == (m.group(5), m.group(6)), (x, y, w, q, a, b)
def adequate(enc, mach):
    d = {}
    for s in S: d.setdefault(ENC[enc](s), set()).add(CLS[mach][s])
    return all(len(v) == 1 for v in d.values())
for row, rep, enc, mach, doc in ((25, 'CountsC', 'counts', 'Contra', 'Checked'), (30, 'DistinctR', 'distinct', 'Regen', 'Refuted'),
                                 (32, 'ProtectedR', 'protected', 'Regen', 'Checked'), (37, 'MinimalAll', 'minimal', 'AllThree', 'Checked')):
    req = '(CheckBehavioral %s)' % rep; orc = 'Checked' if adequate(enc, mach) else 'Refuted'
    report('mg %d %s: dcalc = oracle = doc04 (%s)' % (row, req, doc), status(A.get(req)) == orc == doc, (status(A.get(req)), orc))
    if doc == 'Refuted':
        ok, det = word_ok(A.get(req, ''), enc, mach); report('mg %d %s: word witness replayed' % (row, req), ok, det)
    kernel(row, req, mach)
req = '(Defects MajorityC)'; l = A.get(req, ''); E = ENC['majority']; O = OBS['contra']
parts = {k: l[l.find('(Part %s ' % k):] for k in ('Current', 'Update', 'Behavioral')}
by = {}
for s in S: by.setdefault(E(s), []).append(s)
cur = any(len({O(s) for s in v}) > 1 for v in by.values())
upd = any(len({E(f(s)) for s in v}) > 1 for v in by.values() for f in ACT.values())
beh = not adequate('majority', 'Contra')
ones = all('(%s (Interval 1 1))' % k in l for k in parts)
report('mg 24 %s: Checked, Current/Update/Behavioral defects all 1 = oracle' % req, status(l) == 'Checked' and ones and cur and upd and beh, (status(l), ones, cur, upd, beh))
ok, det = word_ok(parts['Current'], 'majority', 'Contra')
report('mg 24 Current witness replayed and is the pair of doc04 l.1304-1306', ok and det[:3] == ((0,) * 6, (0, 0, 1, 0, 0, 1), []), det)
ok, det = word_ok(parts['Behavioral'], 'majority', 'Contra'); report('mg 24 Behavioral witness replayed', ok, det)
m = re.search(r'\(UpdateWitness \(Pair %s %s\) \(Do ([\w.]+)\) \(Codes (\w+) (\w+)\) \(Successors (\w+) (\w+)\)' % (TUP, TUP), parts['Update'])
ok = False
if m:
    x, y, a = tup(m.group(1)), tup(m.group(2)), m.group(3)
    ok = (E(x), E(y)) == (m.group(4), m.group(5)) and E(x) == E(y) and (E(ACT[a](x)), E(ACT[a](y))) == (m.group(6), m.group(7)) and m.group(6) != m.group(7)
report('mg 24 Update witness replayed', ok, m and m.group(0))
kernel(24, req, 'Contra')
print('run_m2large_mg: %s' % ('PASS' if not fails else 'FAIL (%d)' % fails))
sys.exit(1 if fails else 0)

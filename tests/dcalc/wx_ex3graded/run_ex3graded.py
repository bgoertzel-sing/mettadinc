#!/usr/bin/env python3
"""t-2026-12-20-mettadinc-wx-ex3-graded gates: KernelOf member tolerances with the RewardLawTV distance and GaugeFrom,
beyond release only (docs/EX3_GRADED_KERNEL.md).
  canary:   fixtures/kg_canary.metta.  Hand-built hives with known answers (worked by hand in the fixture comments and in
            README.md).  Under |r - r'| the rewards 1/2 apart would give degree 1/2; under RewardLawTV every degree is 0/1.
            Straight is coherent with cost 0.  Twisted is incoherent with cost 8/25 (72 added ordered pairs of 15x15,
            weight 1/225 each), and its holonomy on A swaps the row types P and Q.  The saturated TwistedG hive is
            coherent.  TwistedFrom: (GaugeFrom B G-B) is transported to A and C, giving method parts {id, swap} at every
            member, and is Checked; its saturated kernel is coherent.  TwistedBad: (GaugeFrom A T-A), where T-A commutes
            with no holonomy, so the transport around the cycle returns a different group: Refuted (GaugeTransport), and
            its KernelOf is Unsupported.  Gauge and GaugeFrom together are InvalidInput.  Twisted alone is Refuted
            (OutsideGauge).  KgNear has rewards 1/3 and 333333/1000000, exactly different, so 6 related entries.
  release:  the same fixture in release mode.  Every row is Unsupported (library Transfers is outside the first release).
  ex3:      doc03 ex3 (skill_share.metta, unedited) in beyond mode.  Rows 13-19 and 28 equal doc03's answers
            (doc_expected.tsv; values from doc03 l.1943-1950).  Every other ex3 row equals the committed
            examples_e2e/out/ex3_beyond.tsv.  Release mode: every row equals the committed ex3_release.tsv.
  names:    no string literal in the Hives/Transfers engine names an ex3 declaration (U1).
DCALC_EG_DC overrides the dcalc binary and DCALC_EG_ROOT the tree read by names (run_ex3graded_mutants.py)."""
import csv, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
DC = os.environ.get('DCALC_EG_DC') or os.path.join(ROOT, 'build', 'dcalc', 'dcalc')
AROOT = os.environ.get('DCALC_EG_ROOT') or ROOT
FX = os.path.join(HERE, 'fixtures')
E2E = os.path.join(ROOT, 'tests', 'dcalc', 'examples_e2e')
EX3 = os.path.join(ROOT, 'docs', 'e0', 'docs', '03_four_worked_examples', 'validation_bundles', 'ex3_skill_share')
fails = 0
def report(name, ok, det=''):
    global fails
    print('%s  %s%s' % ('PASS' if ok else 'FAIL', name, '' if ok else '  :: %s' % (str(det)[:400],)), flush=True)
    if not ok: fails += 1
def run(args, cwd):
    p = subprocess.run([DC] + args, cwd=cwd, capture_output=True, text=True, timeout=1800)
    return p.returncode, [l for l in p.stdout.splitlines() if ' => (Result ' in l]
def status(l): m = re.search(r'\(Result \(Status (\w+)\)', l); return m.group(1) if m else None
def reason(l): m = re.search(r'\(Reason "((?:[^"\\]|\\.)*)"\)', l); return m.group(1) if m else ''
def value(l): m = re.search(r'\(Value \(Rat (-?\d+) (\d+)\)\)', l); return (int(m.group(1)), int(m.group(2))) if m else None
def kernel(l, pat=r'\((\d+) (\d+) (\d+)\)'):   # Holonomy (Kernel (From M) (On C) (Entries (x z v) ...)) in the Value part
    v = l.split('(Evidence')[0]
    return {(int(a), int(b)): int(c) for a, b, c in re.findall(pat, v[v.find('(Entries'):])}
def rows_tsv(path):
    with open(path) as fh: return [tuple(r) for r in csv.reader(fh, delimiter='\t')][1:]
def tsv_rows(out):
    r = []
    for l in out:
        m = re.match(r'^(\S+) (.*?) => \(Result \(Status (\w+)\)', l)
        r.append((m.group(1), m.group(2), m.group(3), reason(l)))
    return r

# ---------- canary (beyond) ----------
TYPE = {0: 'P', 1: 'H', 2: 'Q', 3: 'P', 4: 'Q'}; SW = {'P': 'Q', 'Q': 'P', 'H': 'H'}
rc, out = run(['--beyond-release', 'kg_canary.metta'], FX)
report('Canary (beyond): exit 0, 14 results', rc == 0 and len(out) == 14, (rc, len(out)))
out += [''] * (14 - len(out))
C = 'Canary (beyond): '
report(C + 'Straight unsaturated coherent (Checked)', status(out[0]) == 'Checked', out[0][-300:])
report(C + 'Straight consensus cost 0', status(out[1]) == 'Checked' and value(out[1]) == (0, 1), out[1][-300:])
report(C + 'Twisted unsaturated incoherent (Refuted with a Triple)', status(out[2]) == 'Refuted' and '(Witness (Triple' in out[2], out[2][-300:])
report(C + 'Twisted consensus cost 8/25', status(out[3]) == 'Checked' and value(out[3]) == (8, 25), value(out[3]))
hol = kernel(out[4])
want = {(x, z): int(TYPE[z] == SW[TYPE[x]]) for x in range(5) for z in range(5)}
report(C + 'Twisted holonomy on A swaps row types P and Q (25 entries)', status(out[4]) == 'Checked' and hol == want, hol)
report(C + 'TwistedG saturated coherent (Checked)', status(out[5]) == 'Checked', out[5][-300:])
report(C + 'TwistedG CheckTransferHive Checked', status(out[6]) == 'Checked', out[6][-300:])
tg = out[7][out[7].find('(TransportedGauges'):]
SWAPM = '(Methods (Entries (Map p q) (Map q p)))'; IDM = '(Methods (Entries (Map p p) (Map q q)))'
okg = all(re.search(r'\(%s %s %s\)' % (mb, re.escape(IDM), re.escape(SWAPM)), tg) for mb in 'ABC')
report(C + 'TwistedFrom (GaugeFrom B G-B) Checked, transported method parts {id, swap} at A, B, C', status(out[7]) == 'Checked' and okg, out[7][-400:])
report(C + 'TwistedFrom saturated kernel coherent (Checked)', status(out[8]) == 'Checked', out[8][-300:])
report(C + 'TwistedBad (GaugeFrom A T-A) Refuted by the transport around the cycle', status(out[9]) == 'Refuted' and '(GaugeTransport (Cycle A B C))' in out[9], out[9][-300:])
report(C + 'TwistedBad KernelOf Unsupported (GaugeFrom inconsistent)', status(out[10]) == 'Unsupported' and 'GaugeFrom' in reason(out[10]), out[10][-300:])
report(C + 'Gauge and GaugeFrom together InvalidInput', status(out[11]) == 'InvalidInput', out[11][-300:])
report(C + 'Twisted CheckTransferHive Refuted (holonomy outside the trivial gauge)', status(out[12]) == 'Refuted' and 'OutsideGauge' in out[12], out[12][-300:])
report(C + 'KgNear: 1/3 and 333333/1000000 are different rewards (Related 6)', status(out[13]) == 'Checked' and '(Related 6)' in out[13], out[13][-300:])

# ---------- canary (release) ----------
rc, out = run(['kg_canary.metta'], FX)
report('Canary (release): exit 0, 14 results, all Unsupported (Transfers outside the first release)',
       rc == 0 and len(out) == 14 and all(status(l) == 'Unsupported' and reason(l) == 'library Transfers is outside the first release' for l in out),
       [(status(l), reason(l)) for l in out][:3])

# ---------- ex3 ----------
MINE = {13, 14, 15, 16, 17, 18, 19, 28}
rc, out = run(['--beyond-release', 'skill_share.metta'], EX3)
committed = rows_tsv(os.path.join(E2E, 'out', 'ex3_beyond.tsv'))
got = tsv_rows(out)
report('Ex3 (beyond): exit 0, %d results' % len(committed), rc == 0 and len(got) == len(committed), (rc, len(got)))
if len(got) == len(committed):
    other = [i + 1 for i in range(len(got)) if i + 1 not in MINE and got[i] != committed[i]]
    report('Ex3 (beyond): every row outside 13-19, 28 equals the committed ex3_beyond.tsv', not other, other)
    L = {i + 1: out[i] for i in range(len(out))}
    report('Ex3 row 13 FromBase: Checked (doc03 Table 11/14), gauges A mh, B mv, C mv',
           status(L[13]) == 'Checked' and '(A (Methods (Entries (Map up up) (Map right right) (Map down down) (Map left left))) (Methods (Entries (Map up down) (Map right right) (Map down up) (Map left left))))' in L[13]
           and '(B (Methods (Entries (Map up up) (Map right right) (Map down down) (Map left left))) (Methods (Entries (Map up up) (Map right left) (Map down down) (Map left right))))' in L[13]
           and '(C (Methods (Entries (Map up up) (Map right right) (Map down down) (Map left left))) (Methods (Entries (Map up up) (Map right left) (Map down down) (Map left right))))' in L[13], L[13][-400:])
    report('Ex3 row 14 Unsaturated: Refuted, least witness ((A,(0,1)),(B,(1,4)),(C,(1,0))) (doc03 l.1943)',
           status(L[14]) == 'Refuted' and '(Triple (Node A (Tuple 0 1)) (Node B (Tuple 1 4)) (Node C (Tuple 1 0)))' in L[14], L[14][-300:])
    ents = re.findall(r'\(\(Tuple (\d) (\d)\) \(Tuple (\d) (\d)\) (\d)\)', L[15].split('(Evidence')[0])
    holk = {((int(a), int(b)), (int(c), int(d))): int(v) for a, b, c, d, v in ents}
    # A's response tolerance (identical reward rows), computed independently by doc03's own Python model of the robots
    # (validation_bundles/ex3_skill_share/robots.py and d4.py, Ben Goertzel's oracle bundle), not by the engine
    sys.dont_write_bytecode = True; sys.path.insert(0, EX3); cwd = os.getcwd(); os.chdir(EX3)
    try:
        import d4, robots
        RA = robots.Robot('A', 'id', d4.progress)
        tol = {(x, z): int(all(RA.resp(x, m) == RA.resp(z, m) for m in d4.DIRS)) for x in RA.states for z in RA.states}
    finally:
        os.chdir(cwd)
    over = sorted(k for k, v in holk.items() if v > tol.get(k, 0))
    report('Ex3 row 15 Holonomy: exceeds A\'s tolerance at 12 pairs, least ((0,1),(4,1)) (doc03 l.1945)',
           status(L[15]) == 'Checked' and len(holk) == 441 and len(tol) == 441 and len(over) == 12 and over[0] == ((0, 1), (4, 1)), (len(holk), len(tol), len(over), over[:2]))
    report('Ex3 row 16 ConsensusCost: 4/147 (doc03 l.1946)', status(L[16]) == 'Checked' and value(L[16]) == (4, 147), value(L[16]))
    report('Ex3 row 17 SaturatedFull: Checked (doc03 l.1949)', status(L[17]) == 'Checked', L[17][-200:])
    report('Ex3 row 18 SaturatedCopied: Refuted, witness ((A,(0,0)),(B,(0,0)),(A,(0,4))) (doc03 l.1950)',
           status(L[18]) == 'Refuted' and '(Triple (Node A (Tuple 0 0)) (Node B (Tuple 0 0)) (Node A (Tuple 0 4)))' in L[18], L[18][-300:])
    report('Ex3 row 19 SaturatedTransported: Checked (doc03 l.1949)', status(L[19]) == 'Checked', L[19][-200:])
    report('Ex3 row 28 DockSaturated: Checked (doc03 Table 12)', status(L[28]) == 'Checked', L[28][-200:])
    report('Ex3 (beyond): among rows 13-19, 28 only 13, 17, 19, 28 (doc03 Checked) and the value rows 15, 16 answer Checked',
           sorted(i for i in MINE if status(L[i]) == 'Checked') == [13, 15, 16, 17, 19, 28], sorted(i for i in MINE if status(L[i]) == 'Checked'))
rc, out = run(['skill_share.metta'], EX3)
report('Ex3 (release): every row equals the committed ex3_release.tsv', rc == 0 and tsv_rows(out) == rows_tsv(os.path.join(E2E, 'out', 'ex3_release.tsv')), rc)

# ---------- names (U1) ----------
NAMES = r'SkillShare|SkillShareDock|PalletBay|FromBase|FlipUD|FlipLR|FullGauge|Copied|Transported|Strict|Unsaturated|SaturatedFull|SaturatedCopied|SaturatedTransported|DockSaturated|Docking|StaleGauge|OldLibrary|FreeA|FreeB|FreeC|respond-A|progress|docking|r270-cell|md-cell|mv-cell|mh-cell'
bad = []
for fn in ('ops_transfers.c', 'ops_hives.c'):
    for i, l in enumerate(open(os.path.join(AROOT, 'src', 'dcalc', fn)), 1):
        for lit in re.findall(r'"((?:[^"\\]|\\.)*)"', l):
            if re.search(r'(?<![\w-])(%s)(?![\w-])' % NAMES, lit): bad.append('%s:%d %s' % (fn, i, lit[:60]))
report('Names: no string literal in ops_transfers.c / ops_hives.c names an ex3 declaration', not bad, bad[:5])
print('run_ex3graded: %s' % ('PASS' if fails == 0 else 'FAIL (%d)' % fails))
sys.exit(1 if fails else 0)

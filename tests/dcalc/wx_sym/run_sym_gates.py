#!/usr/bin/env python3
"""t-2026-12-16-mettadinc-wx-sym gates (T-SYM).  Runs build/dcalc/dcalc (or $DCALC) on the fixtures below, beyond
release and in release, and checks each request's status plus result fragments (or, for refusals, a reason fragment).
  fixtures/sym_now_wide.metta -- CheckNow wider than SYM_NOW_ENUM_MAXW = 12 bits: projection encodings (Gather,
  Slice of distinct state bits) are answered up to SYM_NOW_PROJ_MAXW = 30 bits; a Checked answer carries an LRAT
  proof checked by cake_lpr, a Refuted one a replayed witness whose least pair agrees with the 12-bit enumeration
  path; non-projections, wider projections and wide CheckBehavioral are Unsupported with the limit named.
Prints PASS/FAIL per check; exit 1 on any FAIL."""
import hashlib, os, re, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
DC = os.path.abspath(os.environ.get('DCALC', os.path.join(ROOT, 'build', 'dcalc', 'dcalc')))
PROOF = '(Proof (Solver cadical-3.0.1) (Format LRAT) (Checker cake_lpr-033aad5)'
BEH = 'no separating word of length <= 2 on the projection (SYM_BEH_REFUTE_DEPTH); a behavioral proof is outside this step of M3'
NOTPROJ = 'an encoding wider than 12 bits that is not a projection of distinct state bits is outside this step of M3'
# fixture -> [(claim, status, [fragments that must occur])], beyond release (release: release_fd80df5.tsv)
GATES = {'sym_now_wide.metta': [
    ('(CheckNow InLo)', 'Checked', ['(Holds (Fibers 8192))', PROOF, '(Replayed True)']),
    ('(CheckNow OutLo)', 'Refuted', ['(Witness (Pair 0 16384) (Word) (Observe o))', '(Replayed True)']),
    ('(CheckNow OutLo12)', 'Refuted', ['(Witness (Pair 0 16384) (Word) (Observe o))', '(Replayed True)']),
    ('(CheckNow OutHi)', 'Checked', ['(Holds (Fibers 8192))', PROOF, '(Replayed True)']),
    ('(CheckNow InDup)', 'Unsupported', ['CheckNow: ' + NOTPROJ]),
    ('(CheckNow InMix)', 'Unsupported', ['CheckNow: ' + NOTPROJ]),
    ('(CheckNow Big31)', 'Unsupported', ['a projection encoding wider than 30 bits is outside this step of M3 (SYM_NOW_PROJ_MAXW)']),
    ('(CheckNow Big30)', 'Checked', ['(Holds (Fibers 1073741824))', PROOF, '(Replayed True)']),
    ('(CheckBehavioral InLo)', 'Unsupported', ['CheckBehavioral: an encoding wider than 12 bits is outside the partition engine (SYM_NOW_ENUM_MAXW); ' + BEH])],
  'sym_induce_proj.metta': [
    ('RotSlice', 'Checked', ['(States 8192)', '(Bits 0 1 2 3 4 5 6 7 8 9 10 11 12)', '(ActingActions 1 2)', PROOF, '(Replayed True)']),
    ('(InduceExact OutLo)', 'Refuted', ['(Refutation (Obligation Current))', '(CurrentWitness (Pair 0 16384) (Observe o) (Codes 0 0) (Left 0) (Right 1))', '(Replayed True)']),
    ('(InduceExact InLo)', 'Refuted', ['(Refutation (Obligation Update))', '(UpdateWitness (Pair 0 32768) (Action a) (Codes 0 0) (Left 0) (Right 1))', '(Replayed True)']),
    ('(InduceExact SwLo12)', 'Refuted', ['(UpdateWitness (Pair 0 32768) (Action a) (Codes 0 0) (Left 0) (Right 1))', '(Replayed True)']),
    ('(InduceExact InDup)', 'Unsupported', ['InduceExact: an encoding that is not a projection of distinct state bits is outside this step of M3']),
    ('(Defects SwLo)', 'Checked', ['(Current (Interval 0 0)) (Update (Interval 1 1)) (Behavioral (Interval 1 1))', '(Part Behavioral (Witness (Pair 0 32768) (Word a) (Observe o)))', PROOF, '(Replayed True)']),
    ('(Defects RotLo)', 'Checked', ['(Current (Interval 0 0)) (Update (Interval 0 0)) (Behavioral (Interval 0 0))', PROOF, '(Replayed True)']),
    ('(Defects InLo)', 'Unsupported', ['Defects: behavioral defect: ' + BEH]),
    ('(CheckBehavioral SwLo)', 'Refuted', ['(Witness (Pair 0 32768) (Word a) (Observe o))', '(Replayed True)']),
    ('(MeasureBehavioral SwLo)', 'Checked', ['(Defect (Interval 1 1))', '(Witness (Pair 0 32768) (Word a) (Observe o))', '(Replayed True)']),
    ('(CheckBehavioral TwoLo)', 'Refuted', ['(Witness (Pair 0 32768) (Word q p) (Observe o))', '(Replayed True)']),
    ('(CheckBehavioral InLo)', 'Unsupported', ['CheckBehavioral: an encoding wider than 12 bits is outside the partition engine (SYM_NOW_ENUM_MAXW); ' + BEH]),
    ('(Defects OutLo)', 'Checked', ['(Current (Interval 1 1)) (Update (Interval 0 0)) (Behavioral (Interval 1 1))', '(Part Current (CurrentWitness (Pair 0 16384) (Observe o) (Codes 0 0) (Left 0) (Right 1)))', '(Part Update (Obligation Exact))', PROOF, '(Replayed True)'])],
  'sym_cone.metta': [
    ('RingQ', 'Checked', ['(Classes 1024) (Rounds 9) (ConeConfigurations 1024)', '(Cone 0 1 2 3 4 5 6 7 8 9)', '(SelfCheck Stable)', PROOF, '(Replayed True)']),
    ('LiveQ', 'Checked', ['(Classes 10) (Rounds 8) (ConeConfigurations 1024) (ReachableConeConfigurations 10)', '(SelfCheck Stable)', PROOF, '(Replayed True)']),
    ('LeakQ', 'Unsupported', ['the reach machine Ring2 does not preserve the observation cone']),
    ('WideQ', 'Unsupported', ['the observation cone has 20 state bits; cones wider than SYM_CONE_ENUM_MAXW = 18 bits are not enumerated'])],
  'sym_discrete.metta': [
    ('HalvesQ', 'Checked', ['(Discrete True) (Classes 1048576) (ConeBits 20)', '(Kind ReadOffTests)', '(Test (Bit 10) (Word s0) (Observe o 0) (Reads Plain) ' + PROOF, '(Replayed True)']),
    ('LiveQ', 'Checked', ['(Discrete True) (Classes 4) (ConeBits 20)', '(Reach (Iterations 4) (BddNodes 737) (SelfCheck Closed))', PROOF, '(Replayed True)']),
    ('SpinQ', 'Unsupported', ['the quotient is not shown discrete: an action of the reach machine moves more than SYM_IMG_MAXMOVE = 12 bits']),
    ('NegQ', 'Unsupported', ['the quotient is not shown discrete: no read-off test for state bit 1 with words up to SYM_READOFF_DEPTH = 6'])],
  'sym_discrete_narrow.metta': [   # review 1 F2: cone 20 bits < carrier 22 bits
    ('HalvesQ', 'Checked', ['(Discrete True) (Classes 1048576) (ConeBits 20)', '(Kind ReadOffTests)', '(ConeExact (Bits 0 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19) ' + PROOF, '(Replayed True)']),
    ('LiveQ', 'Checked', ['(Discrete True) (Classes 4) (ConeBits 20)', '(ConeExact (Bits 0 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19) ' + PROOF, '(Reach (Iterations 4) (BddNodes 781) (SelfCheck Closed))', '(Replayed True)']),
    ('SpinQ', 'Unsupported', ['the quotient is not shown discrete: an action of the reach machine moves more than SYM_IMG_MAXMOVE = 12 bits']),
    ('NegQ', 'Unsupported', ['the quotient is not shown discrete: no read-off test for state bit 1 with words up to SYM_READOFF_DEPTH = 6'])]}
# carrier width of the discrete-quotient rows (a ConeBits below it needs a ConeExact proof)
CARRIER_W = {('sym_discrete.metta', 'HalvesQ'): 20, ('sym_discrete.metta', 'LiveQ'): 20,
             ('sym_discrete_narrow.metta', 'HalvesQ'): 22, ('sym_discrete_narrow.metta', 'LiveQ'): 22}
fails = 0
def report(name, ok, det=''):
    global fails; fails += 0 if ok else 1
    print('%s  %s%s' % ('PASS' if ok else 'FAIL', name, '' if ok else '  :: ' + det[:300]), flush=True)
STORE = os.path.join(ROOT, 'build', 'sym_gate_proofs')
def replay_proofs(fx, mode, out):
    """Every (Proof ...) names a CNF by sha256; the run stored it (DCALC_PROOF_STORE) with its LRAT, and the gate
    re-checks the pair with cake_lpr itself: a Checked answer whose proof was not produced, or does not check, fails."""
    cake = os.environ.get('DCALC_CAKE_LPR'); n = 0
    for claim, line in out.items():
        for dg in re.findall(r'\(CnfSha256 "([0-9a-f]*)"\)', line):
            n += 1; cnf, lrat = os.path.join(STORE, dg + '.cnf'), os.path.join(STORE, dg + '.lrat')
            ok = len(dg) == 64 and os.path.exists(cnf) and os.path.exists(lrat) and hashlib.sha256(open(cnf, 'rb').read()).hexdigest() == dg
            if ok and cake:
                c = subprocess.run([cake, cnf, lrat], capture_output=True, text=True, timeout=600); ok = c.returncode == 0 and 's VERIFIED UNSAT' in c.stdout
            report('%s %s %s: proof %s replayed by cake_lpr' % (fx, mode, claim, dg[:12]), ok and bool(cake), 'missing, mismatched or rejected (DCALC_CAKE_LPR %s)' % cake)
    return n
def run(fx, beyond):
    os.makedirs(STORE, exist_ok=True); os.makedirs(STORE + '.tmp', exist_ok=True)   # same file system: the store is filled by rename
    p = subprocess.run([DC] + (['--beyond-release'] if beyond else []) + [fx], cwd=os.path.join(HERE, 'fixtures'),
                       capture_output=True, text=True, timeout=600, env=dict(os.environ, DCALC_PROOF_STORE=STORE, DCALC_PROOF_DIR=STORE + '.tmp'))
    out = {}
    for l in p.stdout.splitlines():
        if ' => ' in l:
            k, v = l.split(' => ', 1); out[k.split(' ', 1)[1] if ' ' in k else k] = v
    return out
# release mode: the statuses and reasons the fd80df5 binary gave (release_fd80df5.tsv, recorded by t-2026-12-17-mettadinc-
# wx-dproc-lawmap; release 1 unchanged under decision 2)
REL = [l.rstrip('\n').split('\t') for l in open(os.path.join(HERE, 'release_fd80df5.tsv')).readlines()[1:] if l.strip()]
# review 1 note: start from an empty proof store, so no proof stored by an earlier run (or a correct build) can stand in
for d in (STORE, STORE + '.tmp'): shutil.rmtree(d, ignore_errors=True)
for fx, rows in GATES.items():
    for beyond in (True, False):
        mode = 'beyond' if beyond else 'release'; out = run(fx, beyond)
        if not beyond:   # t-2026-12-17-mettadinc-wx-dproc-lawmap step 0 (decision 2): release refuses as fd80df5 did
            want = [r for r in REL if r[0] == fx]
            report('%s release: %d results, as at fd80df5' % (fx, len(want)), len(out) == len(want), 'got %d' % len(out))
            for _, claim, st, why in want:
                line = out.get(claim, ''); m = re.search(r'\(Status (\w+)\)', line); rs = re.search(r'\(Reason "((?:\\.|[^"\\])*)"', line)
                report('%s release %s -> %s, reason as at fd80df5' % (fx, claim, st), m and m.group(1) == st and (rs.group(1) if rs else '') == why, line[:240])
            continue
        report('%s %s: %d results' % (fx, mode, len(rows)), len(out) == len(rows), 'got %d' % len(out))
        replay_proofs(fx, mode, out)
        for claim, st, frags in rows:
            line = out.get(claim, ''); m = re.search(r'\(Status (\w+)\)', line)
            got = m.group(1) if m else None
            miss = [f for f in frags if f not in line]
            report('%s %s %s -> %s' % (fx, mode, claim, st), got == st and not miss, 'status %s, missing %s' % (got, miss))
            if 'ReadOffTests' in line:
                nc = line.split('(ConeExact', 1)[1].count(PROOF) if '(ConeExact' in line else 0
                report('%s %s %s: one proof per read-off test' % (fx, mode, claim), line.count('(Test (Bit ') == line.count(PROOF) - nc > 0, line[:200])
                cb = re.search(r'\(ConeBits (\d+)\)', line); W = CARRIER_W.get((fx, claim))
                if cb and W: report('%s %s %s: ConeBits %s of carrier %d, a ConeExact proof when narrower' % (fx, mode, claim, cb.group(1), W), int(cb.group(1)) == W or nc >= 1, line[:200])
            if st == 'Checked' and PROOF in frags: report('%s %s %s: no Conditional' % (fx, mode, claim), 'Conditional' not in line and 'TrustedBackend' not in line, line)
print('run_sym_gates: %d fixtures, both modes: %s' % (len(GATES), 'PASS' if not fails else 'FAIL (%d)' % fails))
sys.exit(1 if fails else 0)

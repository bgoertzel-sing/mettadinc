#!/usr/bin/env python3
"""t-2026-12-16-mettadinc-wx-small Do 5: gates for T-SMALL (ours).
Runs build/dcalc/dcalc (or $DCALC) on fixtures/small_induce.metta, beyond release and in release, and checks every
request's status and, for refusals, a reason fragment:
  - (InduceApprox R) on a bare Representation name is Checked beyond release, on R's own machine (Subject
    (Representation R) (Machine M)) with R's code-equality classes over that machine's states ({a b},{c d} for R on M,
    {p q},{r} for RN on N); in release it keeps the M2 lowering refusal (Unsupported) byte for byte.
  - a name that is not a Representation (Machine, Refinement derivation, Map, undeclared) is refused (InvalidInput)
    with what the name is, in both modes.
  - (InduceExact (Output D Representation)) and a Derive of it are Checked beyond release WITHOUT (Use Hyperseed)
    (partition {a},{b},{c d}); in release they keep the M7 opt-in refusal (Unsupported).
  - an Output from an induced machine (an ExactAbstraction has no Representation field) and an Output from an
    undeclared name are refused (InvalidInput) in both modes.
  - fixtures/small_bvwidth.metta (Do 4b): a BitVectors width mismatch in a Cases row (Graded and Crisp) and an Eq width
    mismatch in a Body or Cases map are refused (InvalidInput) beyond release with the BitVectors width reason, not an
    empty reason or 'not total'; in release every request is Unsupported (library Contracts is outside the first release).
Prints PASS/FAIL per check; exit 1 on any FAIL."""
import os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
DC = os.path.abspath(os.environ.get('DCALC', os.path.join(ROOT, 'build', 'dcalc', 'dcalc')))
FX = os.path.join(HERE, 'fixtures', 'small_induce.metta'); FXW = os.path.join(HERE, 'fixtures', 'small_bvwidth.metta')
BARE_REL = 'is not evaluated; only (Output D Representation) is (library Core/M2)'
HYP_REL = 'the (Output D Representation) form is evaluated only on a (Use Hyperseed) module (M7)'
NOFIELD = 'result ExactAbstraction has no field Representation'
# (claim, beyond status, beyond reason fragment, release status, release reason fragment)
ROWS = [('(InduceApprox R)', 'Checked', None, 'Unsupported', 'a bare Representation name (R) ' + BARE_REL),
        ('(InduceApprox RN)', 'Checked', None, 'Unsupported', 'a bare Representation name (RN) ' + BARE_REL),
        ('(InduceApprox M)', 'InvalidInput', 'M is a Machine, expected Representation', None, None),
        ('(InduceApprox Rf)', 'InvalidInput', 'Rf is a derivation of type Refinement, expected Representation', None, None),
        ('(InduceApprox enc)', 'InvalidInput', 'enc is a Map, expected Representation', None, None),
        ('(InduceApprox NoSuch)', 'InvalidInput', 'undeclared name NoSuch (expected Representation)', None, None),
        ('(InduceApprox (Output Rf Representation))', 'Checked', None, 'Checked', None),
        ('(InduceExact (Output Rf Representation))', 'Checked', None, 'Unsupported', HYP_REL),
        ('Ind', 'Checked', None, 'Unsupported', HYP_REL),
        ('(InduceExact (Output Ind Representation))', 'InvalidInput', NOFIELD, None, None),
        ('(InduceApprox (Output Ind Representation))', 'InvalidInput', NOFIELD, None, None),
        ('(InduceExact (Output NoSuch Representation))', 'InvalidInput', 'Output from NoSuch, which is not a derivation', None, None)]
# structural checks beyond release: claim -> fragments that must all occur in the result line
SHAPE = {'(InduceApprox R)': ['(Subject (Representation R) (Machine M))', '(Block a b)', '(Block c d)'],
         '(InduceApprox RN)': ['(Subject (Representation RN) (Machine N))', '(Block p q)', '(Block r)'],
         '(InduceExact (Output Rf Representation))': ['(Partition (Block a) (Block b) (Block c d))'],
         'Ind': ['(Partition (Block a) (Block b) (Block c d))']}
BVOP = '(BitOr a b): operands of widths 4 and 2; the BitVectors operators are defined on equal widths only'
BVEQ = '(Eq a b): BitVector operands of widths 4 and 2; Eq on BitVectors is defined on equal widths only'
WROWS = [('SwCasesWidth', 'Map f: Cases row 0 on #b0000: ' + BVOP), ('SwBodyEq', 'Map f: Body on #b0000: ' + BVEQ),
         ('SwCasesEq', 'Map f: Cases row 0 on #b0000: ' + BVEQ), ('SwCrispCasesWidth', 'Map f: Cases row 0 on #b0000: ' + BVOP)]
NOTSHAPE = {'(InduceApprox R)': ['(Block p', '(Machine N)'], '(InduceApprox RN)': ['(Block a', '(Machine M)']}
fails = 0
def report(name, ok, det=''):
    global fails; fails += 0 if ok else 1
    print('%s  %s%s' % ('PASS' if ok else 'FAIL', name, '' if ok else '  :: ' + det), flush=True)
def run(beyond, fx=FX):
    p = subprocess.run([DC] + (['--beyond-release'] if beyond else []) + [os.path.basename(fx)], cwd=os.path.dirname(fx),
                       capture_output=True, text=True, timeout=600)
    rows = []
    for l in p.stdout.splitlines():
        if ' => ' not in l: continue
        st = re.search(r'\(Status (\w+)\)', l); rs = re.search(r'\(Reason "((?:[^"\\]|\\.)*)"\)', l)
        rows.append((l.split(' => ')[0], st.group(1) if st else '?', rs.group(1) if rs else '', l))
    return p.returncode, rows
for beyond in (True, False):
    mode = 'beyond' if beyond else 'release'
    rc, rows = run(beyond)
    report('%s: exit 0 and %d results' % (mode, len(ROWS)), rc == 0 and len(rows) == len(ROWS), 'rc %d, %d results' % (rc, len(rows)))
    for (claim, bst, bwhy, rst, rwhy), row in zip(ROWS, rows):
        want, why = (bst, bwhy) if beyond else (rst or bst, rwhy if rst else bwhy)
        ok = row[0] == 'SmallInduce ' + claim and row[1] == want and (why is None or why in row[2])
        if beyond and ok:
            ok = all(f in row[3] for f in SHAPE.get(claim, [])) and not any(f in row[3] for f in NOTSHAPE.get(claim, []))
        report('%s: %s %s%s' % (mode, claim, want, '' if why is None else ' (' + why[:60] + ')'), ok,
               '%s %s %s' % (row[0][:60], row[1], (row[2] or row[3])[:300]))
    rc, rows = run(beyond, FXW)
    report('%s: small_bvwidth exit 0 and %d results' % (mode, len(WROWS)), rc == 0 and len(rows) == len(WROWS), 'rc %d, %d results' % (rc, len(rows)))
    for (mod, why), row in zip(WROWS, rows):
        want, why = ('InvalidInput', why) if beyond else ('Unsupported', 'library Contracts is outside the first release')
        ok = row[0].startswith(mod + ' ') and row[1] == want and why in row[2]
        report('%s: small_bvwidth %s %s (%s)' % (mode, mod, want, why[:60]), ok, '%s %s %s' % (row[0][:40], row[1], row[2][:300]))
print('run_small_gates: %s (%d failed)' % ('PASS' if not fails else 'FAIL', fails))
sys.exit(1 if fails else 0)

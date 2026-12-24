#!/usr/bin/env python3
"""t-2026-12-20-mettadinc-wx-mg-lowering step 4: gates for T-MG-LOWERING (docs/MG-LOWERING.md).
Canary (hand-computed, fixtures/mg_canary.metta), release guard (fixtures/mg_release.metta), the 25 doc04 rows
(memory_goals.metta against tests/dcalc/examples_e2e/doc_expected.tsv), and no other row moving, in either mode,
against the start tables at 68c5a15 (fixtures/mg_{beyond,release}_start.tsv).  DCALC_MG_DC overrides the build dir
(run_mg_lowering_mutants.py).  Exit 0 iff every line is PASS."""
import csv, os, re, subprocess, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
BD = os.environ.get('DCALC_MG_DC') or os.path.join(ROOT, 'build', 'dcalc')
DC = os.path.join(BD, 'dcalc')
FX = os.path.join(ROOT, 'tests', 'dcalc', 'mg_lowering', 'fixtures')
BUNDLE = os.path.join(ROOT, 'docs', 'e0', 'docs', '04_omega_memory_goals_part1', 'validation_bundle')
ROWS = list(range(12, 25)) + [57, 58, 59, 60, 61, 63, 67, 68, 69, 71, 74, 75]
EXTRA = [27, 34, 35, 36]
PAIRS = list(range(83, 90))   # step 18b (t-2026-12-22-mettadinc-wx-mg-pairs): moved by Pairs-restricted CheckImplementation, gated in tests/dcalc/mg_pairs
M2L = [24, 25, 30, 32, 37, 38, 39, 40, 41, 42]   # T-M2-LARGE rows (EvidenceMemory, 729 states), answered beyond release since that task
RECAP = []   # was [37, 39, 42] (Unsupported at the M2 state cap); now in M2L. Old note:   # outside the 25: still Unsupported; L3 admits the eff map, so the first cause moves to the M2 state cap (729 states)   # outside the order's 25: also lifted by L3 (EvidenceMemory base-type To maps); each must equal doc04
fails = 0
def report(name, ok, det=''):
    global fails
    print('%s  %s%s' % ('PASS' if ok else 'FAIL', name, '' if ok else '  :: %s' % (det,)), flush=True)
    if not ok: fails += 1
def status(l): m = re.search(r'\(Result \(Status (\w+)\)', l); return m.group(1) if m else 'MISSING'
def reason(l): m = re.search(r'\(Reason "((?:[^"\\]|\\.)*)"\)', l); return m.group(1) if m else ''
def classes(l):
    i = l.find('(Partition')
    if i < 0: return None
    d = c = 0
    for k in range(i, len(l)):
        if l[k] == '(':
            d += 1
            if d == 2 and l.startswith('(Block', k): c += 1
        elif l[k] == ')':
            d -= 1
            if d == 0: return c
    return None
def run(args, f, cwd):
    p = subprocess.run([DC] + args + [f], cwd=cwd, capture_output=True, text=True, timeout=1800)
    out = []
    for l in p.stdout.splitlines():
        m = re.match(r'(\S+) (.*?) => ', l)
        if m: out.append((m.group(1), m.group(2), l))
    return p.returncode, out
# ---- canary (beyond): hand answers in the fixture comments
CAN = [('(CheckNow NagAsNag)', 'Checked', None), ('(CheckNow AntiAsNag)', 'Checked', None), ('(CheckNow BothAsNag)', 'Refuted', None),
       ('(CheckNow IsOpenNag)', 'Refuted', None), ('(CheckNow CloForClo)', 'Checked', None), ('(CheckNow OpenForClo)', 'Refuted', None),
       ('(CheckNow YoungClo)', 'Refuted', None), ('(CheckNow OldOpenForBoth)', 'Refuted', None),
       ('(CheckNow LtAsYoung)', 'Checked', None), ('(CheckNow LtForNag)', 'Refuted', None),
       ('BothMemory', 'Checked', 2), ('AntiMemory', 'Checked', 3), ('CloMemory', 'Checked', 2), ('OldOpenMemory', 'Checked', 3)]
rc, out = run(['--beyond-release'], 'mg_canary.metta', FX)
got = {r: l for _, r, l in out}
report('Canary (--beyond-release): %d answers, exit 0' % len(CAN), rc == 0 and len(out) == len(CAN), (rc, len(out)))
for req, st, nc in CAN:
    l = got.get(req, '')
    report('Canary (--beyond-release): %s %s%s' % (req, st, '' if nc is None else ', %d classes' % nc),
           status(l) == st and (nc is None or classes(l) == nc), (status(l), classes(l), reason(l)[:160]))
rc, out = run([], 'mg_canary.metta', FX)
report('Canary (release): every answer Unsupported (Families/NatArith are beyond release)', rc == 0 and len(out) == len(CAN) and all(status(l) == 'Unsupported' for _, _, l in out),
       [(r, status(l)) for _, r, l in out])
# ---- release guard: L1/L2/L3 refused in release, admitted beyond
REL = ['OpenMemory', 'BothMemory', 'AntiMemory', '(CheckNow OpenAsOpen)', '(CheckNow AntiAsOpen)', '(CheckNow StAsOpen)']
rc, out = run([], 'mg_release.metta', FX); got = {r: l for _, r, l in out}
for req in REL:
    want = 'Checked' if req == 'OpenMemory' else 'Unsupported'
    report('Release guard (release): %s %s' % (req, want), status(got.get(req, '')) == want, (status(got.get(req, '')), reason(got.get(req, ''))[:160]))
rc, out = run(['--beyond-release'], 'mg_release.metta', FX); got = {r: l for _, r, l in out}
for req in REL:
    report('Release guard (--beyond-release): %s Checked' % req, status(got.get(req, '')) == 'Checked', (status(got.get(req, '')), reason(got.get(req, ''))[:160]))
# ---- doc04 rows
exp = {int(r[1]): r[2] for r in csv.reader(open(os.path.join(ROOT, 'tests', 'dcalc', 'examples_e2e', 'doc_expected.tsv')), delimiter='\t') if r and r[0] == 'mg'}
for mode, args in (('beyond', ['--beyond-release']), ('release', [])):
    start = [r for r in csv.reader(open(os.path.join(FX, 'mg_%s_start.tsv' % mode)), delimiter='\t')][1:]
    rc, out = run(args, 'memory_goals.metta', BUNDLE)
    report('Docs mg %s: %d answers as at start, exit 0' % (mode, len(start)), rc == 0 and len(out) == len(start), (rc, len(out)))
    moved = []
    for i, (s, (mod, req, l)) in enumerate(zip(start, out), 1):
        if mode == 'beyond' and (i in ROWS or i in EXTRA or i in RECAP or i in M2L or i in PAIRS): continue
        if (s[0], s[1], s[2], s[3]) != (mod, req, status(l), reason(l)): moved.append((i, s[2], status(l), reason(l)[:100]))
    report('Docs mg %s: no row outside the 25 changes status or reason' % mode if mode == 'beyond' else 'Docs mg release: every row unchanged (status and reason)', not moved, moved[:8])
    if mode != 'beyond': continue
    for i in M2L:   # T-M2-LARGE lifted the M2 state cap beyond release (docs/M2_LARGE.md); full checks in wx_m2large/run_m2large_mg.py
        mod, req, l = out[i - 1]
        e = exp.get(i, ''); m = re.match(r'value: (\d+) classes', e)
        want = 'Checked' if (m or i == 24) else e
        report('Docs mg %d %s %s (729 states, T-M2-LARGE): %s' % (i, mod, req, want) + (' with %s classes' % m.group(1) if m else ''),
               status(l) == want and (not m or classes(l) == int(m.group(1))), (status(l), classes(l) if m else '', reason(l)[:160]))
    for i in EXTRA:
        mod, req, l = out[i - 1]
        report('Docs mg %d %s %s (outside the 25, lifted too): %s (doc04)' % (i, mod, req, exp.get(i, '')), status(l) == exp.get(i), (status(l), reason(l)[:160]))
    for i in ROWS:
        mod, req, l = out[i - 1] if i <= len(out) else ('', '', '')
        e = exp.get(i, '')
        if i == 24: continue   # checked in the M2L loop above (T-M2-LARGE)
        m = re.match(r'value: (\d+) classes', e)
        if m: report('Docs mg %d %s %s: Checked, %s classes (doc04)' % (i, mod, req, m.group(1)), status(l) == 'Checked' and classes(l) == int(m.group(1)), (status(l), classes(l), reason(l)[:160]))
        else: report('Docs mg %d %s %s: %s (doc04)' % (i, mod, req, e), status(l) == e, (status(l), reason(l)[:160]))
print('%s  mg_lowering gates: %d failing' % ('PASS' if not fails else 'FAIL', fails))
sys.exit(1 if fails else 0)

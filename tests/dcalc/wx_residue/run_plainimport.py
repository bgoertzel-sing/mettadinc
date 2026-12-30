#!/usr/bin/env python3
"""t-2026-12-19-mettadinc-wx-residue step 3 gates: a same-file (Import M (Only ..)) in a module that uses neither
Contracts/Transfers nor Families is inlined in beyond mode by the M6 rule (src/dcalc/api.c m6_inline_imports;
docs/UNTIL_STEPS.md "Plain imports").  Release mode is unchanged.
  canary:  fixtures/plain_import_canary.metta, hand answers.  Beyond: Guest CheckNow Checked, CheckUpdates Refuted
           at (s0, s1) under step, MinimizeForQueries 3 blocks; GuestMissing (step not on its Only list) InvalidInput.
           Release: the Guest rows Unsupported as at the start commit, GuestMissing InvalidInput.
  docs:    doc03 ex1 GentleMemory rows 22-44, beyond, against doc03 Tables 5 and 8 (DOC below).  Every answered row
           must equal the document, or be one of the listed divergences (DIVERGE), or be a row the document states
           no answer for (NOTSTATED).  No row may be Checked where the document says Refuted, or the reverse.
DCALC_PLAIN_DC overrides the build dir."""
import csv, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'tools')); import dcalc_rescache   # runall-speed: shares the ex1 run between sections
DC = os.path.join(os.environ.get('DCALC_PLAIN_DC') or os.path.join(ROOT, 'build', 'dcalc'), 'dcalc')
FX = os.path.join(HERE, 'fixtures')
EX1 = os.path.join(ROOT, 'docs', 'e0', 'docs', '03_four_worked_examples', 'validation_bundles', 'ex1_belief_memory')
fails = 0
def report(name, ok, det=''):
    global fails
    print('%s  %s%s' % ('PASS' if ok else 'FAIL', name, '' if ok else '  :: %s' % (det,)), flush=True)
    if not ok: fails += 1
def status(l): m = re.search(r'\(Result \(Status (\w+)\)', l); return m.group(1) if m else 'MISSING'
def reason(l): m = re.search(r'\(Reason "((?:[^"\\]|\\.)*)"\)', l); return m.group(1) if m else ''
def run(args, cwd):
    p = dcalc_rescache.run([DC] + args, cwd, 3600)
    return p.returncode, [(m.group(1), m.group(2), l) for l in p.stdout.splitlines() for m in [re.match(r'^(\S+) (.*?) => \(Result ', l)] if m]

for mode, args in (('beyond', ['--beyond-release']), ('release', [])):
    rc, rows = run(args + ['plain_import_canary.metta'], FX)
    R = {(a, b): l for a, b, l in rows}; tag = 'Canary (%s): ' % mode
    g = lambda mn, rq: R.get((mn, rq), '')
    report(tag + 'exit 0, 4 rows', rc == 0 and len(R) == 4, (rc, len(R)))
    if mode == 'beyond':
        report(tag + 'Guest CheckNow FlagOnly Checked', status(g('Guest', '(CheckNow FlagOnly)')) == 'Checked', reason(g('Guest', '(CheckNow FlagOnly)')))
        l = g('Guest', '(CheckUpdates FlagOnly)')
        report(tag + 'Guest CheckUpdates FlagOnly Refuted at (s0, s1), step', status(l) == 'Refuted' and re.search(r'\(Pair s0 s1\)', l) and '(Action step)' in l, (status(l), l[-300:]))
        l = g('Guest', 'Quotient')
        report(tag + 'Guest Quotient Checked, 3 blocks', status(l) == 'Checked' and len(re.findall(r'\(Block s\d\)', l.split('(Evidence')[0])) == 3, (status(l), reason(l)))
    else:
        for rq, why in (('(CheckNow FlagOnly)', 'Representation FlagOnly is outside the M0 fragment'), ('(CheckUpdates FlagOnly)', 'Representation FlagOnly is outside the M0 fragment'),
                        ('Quotient', 'Machine Run2 is outside the M2 fragment')):
            l = g('Guest', rq); report(tag + 'Guest %s Unsupported as at the start commit' % rq, status(l) == 'Unsupported' and why in reason(l), (status(l), reason(l)))
    l = g('GuestMissing', '(CheckNow FlagOnly3)')
    report(tag + 'GuestMissing InvalidInput (step is not on the Only list)', status(l) == 'InvalidInput' and 'undeclared name step' in reason(l), (status(l), reason(l)))

# Regression (step 5 bytediff): an Only list naming a home Machine keeps its previous path (the M6 rule copies no
# Machine).  Validation fixture forty_bits.metta FortyBitsScreens ZeroRates/ParityRates answer as at the start commit 9db0c33:
# beyond Checked; release Unsupported 'library Discovery is outside the first release' (release was never on the plain-import path).
VP = os.path.join(ROOT, 'docs', 'e0', 'docs', '01_language_specification', 'validation_package', 'fixtures')
FB_EXPECT = {'beyond': ('Checked', None), 'release': ('Unsupported', 'library Discovery is outside the first release')}
for mode, args in (('beyond', ['--beyond-release']), ('release', [])):
    rc, rows = run(args + ['forty_bits.metta'], VP)
    R = {(a, b): l for a, b, l in rows}
    est, ers = FB_EXPECT[mode]
    for rq in ('ZeroRates', 'ParityRates'):
        l = R.get(('FortyBitsScreens', rq), '')
        ok = status(l) == est and (ers is None or ers in reason(l))
        report('forty_bits (%s): FortyBitsScreens %s %s as at the start commit (Only names a home Machine)' % (mode, rq, est), ok, (status(l), reason(l)))

# doc03 ex1 GentleMemory rows (Table 5: defects under the gentle rule; Table 8: statuses; row 41: doc03 l.847 'drift is 3/22, 3/22, 3/20 and 6/35 at horizons one to four')
DOC = {22: ('status', 'Checked'), 23: ('current', '5/104'), 24: ('defect', '3/22'), 27: ('defect', '27/220'),
       28: ('status', 'Checked'), 29: ('status', 'Refuted'), 30: ('status', 'Checked'), 31: ('current', '33/340'),
       32: ('current', '1/5'), 33: ('current', '4/11'), 34: ('codes', '49'), 35: ('codes', '43'),
       36: ('codes', '21'), 37: ('status', 'Checked'), 39: ('status', 'Checked'), 41: ('defect', '6/35'), 43: ('status', 'Checked')}
NOTSTATED = {25: 'h=4: Table 5 gives h=3 3/20 and all 1/5, nothing at h=4', 38: 'no sentence on FewestDiscounted', 40: 'cold store on Grid10x7, no status sentence',
             42: 'cold store on best buckets, no status sentence', 44: '10 centers at 1/5 and 19.9 bits for six beliefs, no status word'}
DIVERGE = {26: ('1/5', '6/35', 'h=5: ours 1/5; doc_expected.tsv says 6/35, inferred from the distance of the length-five witness at doc03 l.817-819; Table 5 states no h=5 value (h=3 3/20, all 1/5)'),
           }   # row -> (ours, document's, why)
# t-2026-12-29-mettadinc-ex1-fewest-codes built (Objective Codes) and (Family F): rows 34-36 left DIVERGE and are held to
# DOC above: 34 BestBuckets and 35 BestGrid, doc03 Table 8 l.1092 'BestBuckets, BestGrid  Checked  49 and 43 codes';
# 36 Fewest, l.1088 'Fewest (gentle, 1/5)  Checked  21 codes'.  'codes' wants status Checked and that count.  These rows
# are answered now, so Unsupported fails them.
ANSWERED = (34, 35, 36)
rc, rows = run(['--beyond-release', 'belief_memory.metta'], EX1)
report('Docs ex1 (beyond): exit 0, 61 rows', rc == 0 and len(rows) == 61, (rc, len(rows)))
def val(l, k):
    if k == 'current': m = re.search(r'\(Current \(Interval (\S+) (\S+)\)\)', l)
    else: m = re.search(r'\(Defect \(Interval (\S+) (\S+)\)\)', l)
    return m.group(1) if m and m.group(1) == m.group(2) else None
for i in range(22, 45):
    mn, rq, l = rows[i - 1] if len(rows) >= i else ('', '', '')
    st = status(l)
    if st == 'Unsupported' and i in ANSWERED:
        report('Docs ex1 %d %s: status Checked as doc03' % (i, rq), False, (st, reason(l)[:100])); continue
    if st == 'Unsupported': print('INFO  ex1 %d %s: still Unsupported (%s)' % (i, rq, reason(l)[:100])); continue
    if i in DIVERGE:
        report('Docs ex1 %d %s: listed divergence (%s)' % (i, rq, DIVERGE[i][2]), st == DIVERGE[i][0] or val(l, 'defect') == DIVERGE[i][0], (st, val(l, 'defect'))); continue
    if i in NOTSTATED:
        report('Docs ex1 %d %s: answered %s; the document states no answer (%s)' % (i, rq, st, NOTSTATED[i]), st in ('Checked', 'Refuted', 'Estimated', 'InvalidInput', 'Unknown'), st); continue
    k, want = DOC.get(i, ('?', '?'))
    if k == 'codes':
        m = re.search(r'\(Codes (\d+)\)', l); got = m.group(1) if m else None
        report('Docs ex1 %d %s: Checked, %s codes as doc03' % (i, rq, want), st == 'Checked' and got == want, (st, got)); continue
    got = st if k == 'status' else val(l, k)
    report('Docs ex1 %d %s: %s %s as doc03' % (i, rq, k, want), got == want, (st, got))
print('wx-residue plain-import gates: %s (%d failed)' % ('PASS' if not fails else 'FAIL', fails))
sys.exit(1 if fails else 0)

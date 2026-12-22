#!/usr/bin/env python3
"""t-2026-12-18-mettadinc-wx-checkinterp (worked examples step 11, T-CHECKINTERP) gates for CheckInterpretation on the
table engine (src/dcalc/ops_interp.c, beyond release only; semantics docs/CHECKINTERP.md).
  Gates:   fixtures/ci_gates.metta (no NatArith, no doc04 names), 17 requests with hand answers: renaming Checked,
           changes of content Refuted at their least record, tuple answers, Via along a map, the Accepts check reading
           custody (frame + Conditional/Estimated Unsupported, agent + Conditional Checked), InvalidInput for no
           decoder / a non-registry Accepts / different schemas without Via / a map from or to another machine, and a
           consumer whose machine the table engine refuses Unsupported.  Release: all 14 Unsupported with the start
           reason, the 2 undeclared names InvalidInput; nothing answered by this path.
  Mg:      doc04 mg rows 70-77: beyond = doc04's answers where the consumer machines answer (70 Checked, 72 Refuted at
           (Tuple open 3 ben normal), 73 Checked, 76 77 InvalidInput) and Unsupported with the machine's own reason where
           one does not (71 BenFirstGoal, 74 75 AntiNagGoal); every answered row's consumer machines have a memory row
           that is not Unsupported.  Release = step1_first_refusal.tsv (the start commit's reasons).
  Nosym:   ops_interp.c names nothing of the symbolic engine; its object file has no undefined symbol of it.
  Names:   no string literal in ops_interp.c is the name of a Consumer, Machine, Map, port, Representation or
           AbstractionMap declared in memory_goals.metta or ci_gates.metta (no special-casing of names).
DCALC_CI_DC overrides the build dir (run_checkinterp_mutants.py), DCALC_CI_ROOT the tree read by Nosym/Names."""
import os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
BD = os.environ.get('DCALC_CI_DC') or os.path.join(ROOT, 'build', 'dcalc')
DC = os.path.join(BD, 'dcalc')
AROOT = os.environ.get('DCALC_CI_ROOT') or ROOT
FX = os.path.join(HERE, 'fixtures')
MG = os.path.join(ROOT, 'docs', 'e0', 'docs', '04_omega_memory_goals_part1', 'validation_bundle')
M0 = 'request CheckInterpretation is outside the M0 fragment'
fails = 0
def report(name, ok, det=''):
    global fails
    print('%s  %s%s' % ('PASS' if ok else 'FAIL', name, '' if ok else '  :: %s' % (det,)))
    if not ok: fails += 1
def status(l): m = re.search(r'=> \(Result \(Status (\w+)\)', l); return m.group(1) if m else 'MISSING'
def reason(l): m = re.search(r'\(Reason "((?:[^"\\]|\\.)*)"\)', l); return m.group(1) if m else ''
def wit(l): m = re.search(r'\(Value \(Refuted \(RecordWitness \(Record (.*?)\) \(OldAnswer', l); return m.group(1) if m else None
def ours(l): return '(Kind TableInterpretation)' in l or '(RecordWitness ' in l
def run(args, cwd, timeout=900):
    p = subprocess.run([DC] + args, cwd=cwd, capture_output=True, text=True, timeout=timeout)
    return p.returncode, [l for l in p.stdout.splitlines() if ' => (Result ' in l]
GATES = [('Shows/UnlitHides renaming', 'Checked', None),
         ('Shows/UnlitShows', 'Refuted', '(Tuple on day)'),
         ('Shows/GlareShows', 'Refuted', '(Tuple on day)'),
         ('Shows/PairShows tuple answer', 'Checked', None),
         ('Shows/AgentCond agent + Conditional', 'Checked', None),
         ('Shows/FrameCond frame + Conditional', 'Unsupported', 'Consumer FrameCond has (Custody Frame) and (Accepts Checked (Conditional (TrustedBackend cvc5))), which admits more than Checked'),
         ('FrameEst/Shows frame + Estimated', 'Unsupported', 'Consumer FrameEst has (Custody Frame) and (Accepts Checked Estimated), which admits more than Checked'),
         ('Shows/BadAccepts', 'InvalidInput', 'Consumer BadAccepts: Accepts clause is not a registry form'),
         ('Shows/NoDecode', 'InvalidInput', 'Consumer NoDecode declares no decoder'),
         ('Shows/NotShows machine refused', 'Unsupported', 'Consumer NotShows: Machine NotShine is outside the M2 fragment: Observe x: Map notshine: Body uses Not'),
         ('Shows/Shows2 Via ToLit', 'Checked', None),
         ('Shows/Shows2 no Via', 'InvalidInput', 'Machine Shine of Shows reads carrier Lamp and Machine Shine2 of Shows2 reads carrier Lamp2'),
         ('UnlitHides/Shows2 Via ToLit (Source)', 'InvalidInput', 'Via ToLit: its Source Shine is not Machine Unlit of the old consumer UnlitHides'),
         ('Shows/UnlitShows Via ToLit (Target)', 'InvalidInput', 'Via ToLit: its Target Shine2 is not Machine Unlit of the new consumer UnlitShows'),
         ('Shows/Missing', 'InvalidInput', 'undeclared name Missing (expected Consumer)'),
         ('Shows/Shows2 Via NoSuchMap', 'InvalidInput', 'undeclared name NoSuchMap (expected AbstractionMap)'),
         ('Shows/Shows2Hides Via ToLit', 'Refuted', '(Tuple on day)')]
# t-2026-12-20-mettadinc-wx-mg-lowering (docs/MG-LOWERING.md L1, Not/And Bodies): beyond release only, the Not Body of
# NotShine and the AntiNag/BenFirst goal machines are now lowered, so these rows are answered (ours); release unchanged.
MG_LOWERED_GATES = {'Shows/NotShows machine refused': ('Checked', None)}
MG_LOWERED_MGX = {71: ('Checked', None), 74: ('Refuted', '(Tuple open 0 ben normal)'), 75: ('Checked', None)}
for mode in ('--beyond-release', 'release'):
    a = [mode] if mode != 'release' else []
    rc, lines = run(a + ['ci_gates.metta'], FX)
    tag = 'beyond' if a else 'release'
    report('Gates (%s): dcalc exit 0, %d requests' % (tag, len(GATES)), rc == 0 and len(lines) == len(GATES), (rc, len(lines)))
    for (nm, st, det), l in zip(GATES, lines):
        if a and nm in MG_LOWERED_GATES: st, det = MG_LOWERED_GATES[nm]
        if a:
            ok = status(l) == st and (st != 'Checked' or ours(l)) and (st != 'Refuted' or (ours(l) and wit(l) == det)) \
                 and (st in ('Checked', 'Refuted') or det in reason(l))
            report('Gates (beyond): %s %s%s' % (nm, st, ' at ' + det if st == 'Refuted' else ''), ok, (status(l), wit(l), reason(l)[:160]))
        else:
            want = ('InvalidInput', det) if 'undeclared' in (det or '') else ('Unsupported', M0)
            ok = not ours(l) and status(l) == want[0] and want[1] in reason(l)
            report('Gates (release): %s not answered (%s)' % (nm, want[0]), ok, (status(l), reason(l)[:160]))
# Mg: rows 70-77
MGX = {70: ('Checked', None), 71: ('Unsupported', 'Consumer BenFirstFollowUps: Machine BenFirstGoal is outside the M2 fragment'),
       72: ('Refuted', '(Tuple open 3 ben normal)'), 73: ('Checked', None),
       74: ('Unsupported', 'Consumer AntiNagFollowUps: Machine AntiNagGoal is outside the M2 fragment'),
       75: ('Unsupported', 'Consumer AntiNagWaits: Machine AntiNagGoal is outside the M2 fragment'),
       76: ('InvalidInput', 'Machine Nag of NagFollowUps reads carrier Record and Machine NagByDeadline of DeadlineFollowUps reads carrier DeadlineRecord'),
       77: ('InvalidInput', 'Via ToDeadline: its Source Nag is not Machine DaysGoal of the old consumer DaysFollowUps')}
REL = {}
for l in open(os.path.join(HERE, 'step1_first_refusal.tsv')):
    f = l.rstrip('\n').split('\t')
    if f[0] == 'A': REL[int(f[1])] = (f[7], f[8])
src = open(os.path.join(MG, 'memory_goals.metta')).read()
cons = dict(re.findall(r'\(Consumer (\S+)\s+\(Of (\S+?)\)', src))
memo = {mach: d for d, mach in re.findall(r'\(Derive (\S+)\s+\(MinimizeForQueries (\S+?)\)\)', src)}
for mode in ('--beyond-release', 'release'):
    a = [mode] if mode != 'release' else []
    rc, lines = run(a + ['memory_goals.metta'], MG)
    tag = 'beyond' if a else 'release'
    report('Mg (%s): dcalc exit 0, rows 70-77 present' % tag, rc == 0 and len(lines) >= 77, (rc, len(lines)))
    if len(lines) < 77: continue
    for row in range(70, 78):
        l = lines[row - 1]
        if a:
            st, det = MG_LOWERED_MGX.get(row, MGX[row])
            ok = status(l) == st and (st not in ('Checked', 'Refuted') or ours(l)) and (st != 'Refuted' or wit(l) == det) \
                 and (st in ('Checked', 'Refuted') or det in reason(l))
            report('Mg (beyond): row %d %s%s' % (row, st, ' at ' + det if st == 'Refuted' else ''), ok, (status(l), wit(l), reason(l)[:160]))
            if st in ('Checked', 'Refuted'):   # useless-if: answered while a consumer machine it depends on is Unsupported
                req = re.search(r'\(CheckInterpretation (\S+) (\S+?)[ )]', l)
                ms = [cons.get(req.group(1)), cons.get(req.group(2))] if req else [None]
                mrows = [next((x for x in lines if x.startswith('ItemGoals %s =>' % memo.get(mm, '?'))), '') for mm in ms]
                report('Mg (beyond): row %d consumer machines %s answer (memory rows not Unsupported)' % (row, ms),
                       all(mr and status(mr) not in ('Unsupported', 'MISSING') for mr in mrows), [status(mr) for mr in mrows])
        else:
            st, rs = REL[row]
            report('Mg (release): row %d = start (%s, %s)' % (row, st, rs[:50]), status(l) == st and reason(l) == rs and not ours(l), (status(l), reason(l)[:120]))
# Nosym
import shutil
csrc = open(os.path.join(AROOT, 'src', 'dcalc', 'ops_interp.c')).read()
code = re.sub(r'/\*.*?\*/', '', csrc, flags=re.S)
hits = sorted(set(re.findall(r'\b(dc_req_sym|sym_\w+|dc_bdd_\w+|Sym\w+|ops_sym)\b', code)))
report('Nosym: ops_interp.c (code, comments stripped) names nothing of the symbolic engine', not hits, hits)
obj = os.path.join(BD, 'ops_interp.o'); nm = shutil.which('nm') or shutil.which('gcc-nm')
if nm and os.path.exists(obj):
    u = subprocess.run([nm, '-u', obj], capture_output=True, text=True).stdout.split()
    bad = [s for s in u if re.match(r'(dc_req_sym|sym_|dc_bdd_)', s)]
    report('Nosym: ops_interp.o has no undefined symbol of the symbolic engine (%d undefined)' % len(u), not bad and len(u) > 0, bad)
else: report('Nosym: nm and ops_interp.o present', False, (nm, obj))
# Names: no string literal of the handler is a declared Consumer/Machine/Map/port/Representation/AbstractionMap name
names = set()
for f in (os.path.join(MG, 'memory_goals.metta'), os.path.join(FX, 'ci_gates.metta')):
    t = open(f).read()
    names |= set(re.findall(r'\((?:Consumer|Machine|Map|Representation|AbstractionMap|Derive)\s+([^\s()]+)', t))
    names |= set(re.findall(r'\((?:Observe|Action)\s+([^\s()]+)\s', t))
lits = set(re.findall(r'"([^"\\]*)"', code))
clash = sorted(lits & names)
report('Names: no string literal of ops_interp.c is one of the %d declared consumer/machine/map/port names' % len(names), not clash and len(names) > 50, clash)
print('%s run_checkinterp: %d failure(s)' % ('PASS' if not fails else 'FAIL', fails))
sys.exit(1 if fails else 0)

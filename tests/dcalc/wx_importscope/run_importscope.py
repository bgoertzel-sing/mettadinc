#!/usr/bin/env python3
"""t-2026-12-18-mettadinc-wx-import-nameclash (worked examples step 12, IMPORT-NAMECLASH) gates for name scoping of
(Import M (Only ..)) (src/dcalc/families.c imp_deps/imp_rename/imp_order, beyond release only; rule docs/IMPORT-SCOPE.md).
  Gates (beyond): fixtures/is_gates.metta (no doc04/doc05 names), hand answers:
     G1 IsLocal: IsHome's helpers step/bad clash with local ones; the imported Walk keeps IsHome's step (a -> b, so the
        block Lawful = not local-bad is left: Refuted), the local machine Stay keeps the local identity step (Checked).
     G2 IsSame: the clashing carrier S has the same text; still two objects: Walk Refuted, local Stay Checked.
     G3 IsAtom: IsAtomHome uses q as a map and as an atom; this module declares q: Unsupported naming both q's.
     G4 IsDup: a name on the Only list also declared here: InvalidInput (admission, unchanged).
     G5 IsQual: the qualified name IsHome.step is declared here: Unsupported naming it.
     G6 IsPlain: no clash; the imported Walk's carrier S comes before Walk: Refuted (was InvalidInput, order).
     G7 (review 1 F1) IsTwo/IsTwoRev: IsTwinA and IsTwinB both declare S, step, bad; importing WalkA and WalkB, in either
        order, is refused naming both S's (was: the second machine silently ran on the first module's helpers, Checked
        with one order, Refuted with the other).  IsTwoOnly: an Only-listed S of IsTwinA next to the helper S of IsTwinB:
        refused naming both.  IsOneB: control, IsTwinB alone: Refuted (WalkB reaches b, c).
  Gates (release): every request answers as at the start commit 4061bc5 (the table below, recorded with it).
  Ls: doc05 ls rows 21-24 (LiveArbitration): beyond = the next cause, (For $v C) on a non-symbol carrier; release =
     the start commit's RationalArith reason; row 25 InvalidInput in both modes, as at the start.
  Names: no string literal in families.c names a declaration of live_memory.metta's LiveArbitration or of
     memory_goals.metta's ClaimArbitration (no special-casing).
DCALC_IS_DC overrides the build dir (run_importscope_mutants.py), DCALC_IS_ROOT the tree read by Names."""
import os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
BD = os.environ.get('DCALC_IS_DC') or os.path.join(ROOT, 'build', 'dcalc')
DC = os.path.join(BD, 'dcalc')
AROOT = os.environ.get('DCALC_IS_ROOT') or ROOT
FX = os.path.join(HERE, 'fixtures')
LS = os.path.join(ROOT, 'docs', 'e0', 'docs', '05_live_memory_part2', 'validation_bundle')
fails = 0
def report(name, ok, det=''):
    global fails
    print('%s  %s%s' % ('PASS' if ok else 'FAIL', name, '' if ok else '  :: %s' % (det,)))
    if not ok: fails += 1
def status(l): m = re.search(r'=> \(Result \(Status (\w+)\)', l); return m.group(1) if m else 'MISSING'
def reason(l): m = re.search(r'\(Reason "((?:[^"\\]|\\.)*)"\)', l); return m.group(1) if m else ''
def run(args, cwd, timeout=900):
    p = subprocess.run([DC] + args, cwd=cwd, capture_output=True, text=True, timeout=timeout)
    return p.returncode, [l for l in p.stdout.splitlines() if ' => (Result ' in l]
TWO = 'which the imported %s uses, and %s of this module are two declarations'
BOTH = 'brought in by another Import, are two declarations with one name (beyond release, ours)'
BEYOND = [('G1 IsLocal Walk keeps IsHome step', 'Refuted', None),
          ('G1 IsLocal Stay keeps local step', 'Checked', None),
          ('G2 IsSame Walk (same-text carrier)', 'Refuted', None),
          ('G2 IsSame Stay', 'Checked', None),
          ('G3 IsAtom name/atom clash refused naming both', 'Unsupported',
           'Families: (Import IsAtomHome (Only ..)): q of IsAtomHome, ' + TWO % ('Flip', 'q') + ', and Q uses q where a name and an atom read alike (beyond release, ours)'),
          ('G4 IsDup Only name redeclared', 'InvalidInput',
           'Import IsHome: Only names Walk, which this module also declares (Machine Walk); an imported name must not be redeclared'),
          ('G5 IsQual qualified name taken', 'Unsupported',
           'Families: (Import IsHome (Only ..)): the name IsHome.step for step of IsHome is also declared in this module (beyond release, ours)'),
          ('G6 IsPlain no clash, order', 'Refuted', None),
          ('G7 IsTwo import-vs-import helper clash refused', 'Unsupported',
           'Families: (Import IsTwinB (Only ..)): S of IsTwinB, which the imported WalkB uses, and S of IsTwinA, ' + BOTH),
          ('G7 IsTwoRev same, imports reversed', 'Unsupported',
           'Families: (Import IsTwinA (Only ..)): S of IsTwinA, which the imported WalkA uses, and S of IsTwinB, ' + BOTH),
          ('G7 IsTwoOnly Only-listed vs helper refused', 'Unsupported',
           'Families: S of IsTwinB and S of IsTwinA, both brought in by Import, are two declarations with one name (beyond release, ours)'),
          ('G7 IsOneB control, one import', 'Refuted', None)]
NODECL = 'Machine Walk: field States names no declared carrier (S)'
NOBODY = 'Families: the map of port %s is not a declared map with a Body'
RELEASE = [('InvalidInput', NODECL), ('InvalidInput', NODECL), ('Unsupported', NOBODY % 'bad'), ('Unsupported', NOBODY % 'bad'),
           ('Unsupported', NOBODY % 'go'), ('InvalidInput', BEYOND[5][2]), ('Unsupported', NOBODY % 'bad'), ('Unsupported', NOBODY % 'bad'),
           ('Unsupported', NOBODY % 'bad'), ('Unsupported', NOBODY % 'bad'), ('Unsupported', NOBODY % 'bad'), ('Unsupported', NOBODY % 'bad')]
rc, out = run(['--beyond-release', 'is_gates.metta'], FX)
report('Gates (beyond): %d results' % len(BEYOND), len(out) == len(BEYOND), len(out))
for (nm, st, rs), l in zip(BEYOND, out):
    ok = status(l) == st and (rs is None or reason(l) == rs)
    report('Gates (beyond): %s %s' % (nm, st), ok, l[-300:])
rc, out = run(['is_gates.metta'], FX)
report('Gates (release): %d results' % len(RELEASE), len(out) == len(RELEASE), len(out))
for i, ((st, rs), l) in enumerate(zip(RELEASE, out)):
    report('Gates (release): %s as at the start commit (%s)' % (BEYOND[i][0], st), status(l) == st and reason(l) == rs, l[-300:])
NEXT = 'symbolic For (beyond release): '   # t-2026-12-19-mettadinc-wx-for-nonsym: was the Families For refusal; now the symbolic-For path names the unbuilt request (docs/FOR_SYMBOLIC.md)
RAT = 'library RationalArith is outside the first release'
for mode, args in (('beyond', ['--beyond-release']), ('release', [])):
    rc, out = run(args + ['live_memory.metta', 'memory_goals.metta'], LS)
    arb = [l for l in out if l.startswith('LiveArbitration ')]
    report('Ls (%s): 5 LiveArbitration rows (21-25)' % mode, len(arb) == 5, len(arb))
    for k, l in enumerate(arb[:4]):
        want = ('Unsupported', NEXT) if mode == 'beyond' else ('Unsupported', RAT)
        ok = status(l) == want[0] and (reason(l).startswith(NEXT) and 'is not built' in reason(l) if mode == 'beyond' else reason(l) == want[1])
        report('Ls (%s): row %d %s, %s' % (mode, 21 + k, want[0], want[1][:40]), ok, l[-300:])
    if len(arb) == 5:
        want = 'InvalidInput'
        report('Ls (%s): row 25 %s as at the start' % (mode, want), status(arb[4]) == want, arb[4][-200:])
# Names: no declaration name of LiveArbitration / ClaimArbitration as a string literal in families.c
def decl_names(path, mod):
    txt = open(path).read(); i = txt.index('(DC.Module ' + mod)
    j = txt.find('(DC.Module ', i + 1); body = txt[i:j if j > 0 else len(txt)]
    return set(re.findall(r'^\s*\((?:Carrier|Map|Machine|Const|Simulation|BlockPartition) ([^\s()]+)', body, re.M)) | {mod}
names = decl_names(os.path.join(LS, 'live_memory.metta'), 'LiveArbitration') | decl_names(os.path.join(LS, 'memory_goals.metta'), 'ClaimArbitration')
src = open(os.path.join(AROOT, 'src', 'dcalc', 'families.c')).read()
src = re.sub(r'/\*.*?\*/', '', src, flags=re.S); src = re.sub(r'//[^\n]*', '', src)
lits = set(re.findall(r'"((?:[^"\\]|\\.)*)"', src))
hit = sorted(n for n in names if any(re.search(r'(^|[^\w-])%s($|[^\w-])' % re.escape(n), l) for l in lits) and n not in ('Bool',))
report('Names: no string literal in families.c names a declaration of LiveArbitration/ClaimArbitration (%d names)' % len(names), not hit, hit)
print('run_importscope: %s' % ('PASS' if fails == 0 else 'FAIL (%d)' % fails))
sys.exit(1 if fails else 0)

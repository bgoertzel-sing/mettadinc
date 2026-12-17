#!/usr/bin/env python3
"""t-2026-12-17-mettadinc-wx-ratarith gates for the RationalArith library (doc05 s7.1 l.1996, library table l.2914:
primitives Le, Lt, Min, Max on Rational and Int), admitted beyond release only (admit.c M4_LIBS, model.c m->ratarith).
  values:  fixtures/rat_values.metta -- exact values of Le/Lt/Min/Max (and Div) on rationals that one double cannot
           tell apart (3333333333333333/10^16 vs 1/3), non-normalised operands and carrier elements ((Rat 2 4) is
           1/2), the sign in the numerator ((Rat 1 -2) is -1/2), integers; beyond: Checked, a wrong value would be
           InvalidInput naming it.  Division by zero and (Rat p 0): InvalidInput naming the cause, never a value.
           Without (Use RationalArith) the same Lt is not evaluated.  Release: every RationalArith module Unsupported.
  agree:   admit.c M4_LIBS and both registries (registry/mettadinc_registry.json, registry/beyond/...): every
           M4_LIBS library is a registry library; RationalArith is in M4_LIBS and in both registries with exactly the
           doc's primitives; it is in neither first_release list (release 1 unchanged); the generated registry C
           files carry it too.
  ls:      ls rows 21-24 (doc05 LiveArbitration) are never Checked; release keeps the start commit's reason.
DCALC_RATARITH_DC overrides the build dir, DCALC_RATARITH_ROOT the tree read by 'agree' (run_ratarith_mutants.py)."""
import json, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
BD = os.environ.get('DCALC_RATARITH_DC') or os.path.join(ROOT, 'build', 'dcalc')
DC = os.path.join(BD, 'dcalc')
AROOT = os.environ.get('DCALC_RATARITH_ROOT') or ROOT
FX = os.path.join(HERE, 'fixtures', 'rat_values.metta')
LS = os.path.join(ROOT, 'docs', 'e0', 'docs', '05_live_memory_part2', 'validation_bundle')
OUTSIDE = 'library RationalArith is outside the first release'
fails = 0
def report(name, ok, det=''):
    global fails
    print('%s  %s%s' % ('PASS' if ok else 'FAIL', name, '' if ok else '  :: %s' % (det,)))
    if not ok: fails += 1
def status(l): m = re.search(r'\(Status (\w+)\)', l); return m.group(1) if m else 'MISSING'
def reason(l): m = re.search(r'\(Reason "(.*)"\)\)$', l); return m.group(1) if m else ''
def run(args, cwd):
    p = subprocess.run([DC] + args, cwd=cwd, capture_output=True, text=True, timeout=900)
    return p.returncode, p.stdout.splitlines()
# values
WANT = {'RLT': ('Checked', ''), 'RLE': ('Checked', ''), 'RMN': ('Checked', ''), 'RMX': ('Checked', ''),
        'RDZ': ('InvalidInput', 'RationalArith: (Div 1 0) divides by zero, which has no value'),
        'RZD': ('InvalidInput', 'RationalArith: (Rat 1 0) has denominator zero, so it is no rational')}
for mode in ('--beyond-release', 'release'):
    rc, lines = run(([mode] if mode != 'release' else []) + [FX], ROOT)
    out = dict((l.split(' ', 1)[0], l) for l in lines if ' (CheckNow R) => ' in l)
    report('values (%s): dcalc exit 0, 7 requests' % mode, rc == 0 and len(out) == 7, (rc, len(out)))
    for mod, (st, why) in WANT.items():
        l = out.get(mod, '')
        if mode == 'release': ok, w = status(l) == 'Unsupported' and reason(l) == OUTSIDE, 'Unsupported: ' + OUTSIDE
        else: ok, w = status(l) == st and why in reason(l), st + (' naming "%s"' % why if why else '')
        report('Values (%s): %s %s' % (mode, mod, w), ok, (status(l), reason(l)[:200]))
    l = out.get('RNO', '')
    report('Values (%s): RNO (no Use RationalArith) not Checked' % mode, status(l) not in ('Checked', 'MISSING'), (status(l), reason(l)[:120]))
# agree
s = open(os.path.join(AROOT, 'src', 'dcalc', 'admit.c')).read()
m = re.search(r'M4_LIBS\[\] = \{([^}]*)\}', s)
m4 = re.findall(r'"(\w+)"', m.group(1)) if m else []
report('Agree: RationalArith in admit.c M4_LIBS', 'RationalArith' in m4, m4)
for f in ('registry/mettadinc_registry.json', 'registry/beyond/mettadinc_registry_beyond.json'):
    r = json.load(open(os.path.join(AROOT, f)))
    libs = r.get('libraries', {})
    report('Agree: every M4_LIBS library is a library of %s' % f, all(x in libs for x in m4), [x for x in m4 if x not in libs])
    report('Agree: %s RationalArith primitives = Le Lt Min Max (doc05 l.2914)' % f,
           libs.get('RationalArith', {}).get('primitives') == ['Le', 'Lt', 'Min', 'Max'], libs.get('RationalArith'))
    fr = r.get('first_release', {}).get('libraries', [])
    report('Agree: RationalArith not in %s first_release (release 1 unchanged)' % f, 'RationalArith' not in fr, fr)
for g in ('registry_gen.c', 'registry_beyond_gen.c'):
    t = open(os.path.join(AROOT, 'src', 'dcalc', g)).read()
    report('Agree: generated %s carries the RationalArith library' % g, '"RationalArith"' in t or 'RationalArith' in t, '')
# ls rows 21-24 (1-based output lines of the e2e ls run)
for mode in ('--beyond-release', 'release'):
    rc, lines = run(([mode] if mode != 'release' else []) + ['live_memory.metta', 'memory_goals.metta'], LS)
    for r in (21, 22, 23, 24):
        l = lines[r - 1] if len(lines) >= r else ''
        ok = l.startswith('LiveArbitration ') and status(l) not in ('Checked', 'MISSING')
        if mode == 'release': ok = ok and status(l) == 'Unsupported' and reason(l) == OUTSIDE
        report('ls (%s): row %d LiveArbitration not Checked%s' % (mode, r, ', reason unchanged' if mode == 'release' else ''), ok, (status(l), reason(l)[:160]))
print('run_ratarith: %s' % ('PASS' if fails == 0 else 'FAIL (%d)' % fails))
sys.exit(1 if fails else 0)

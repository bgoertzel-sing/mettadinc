#!/usr/bin/env python3
"""M6 gates (t-2026-11-13-mettadinc-m6): Contracts/Hives/Transfers opt-in, both modes, independent replay, tamper canaries."""
import os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
DCALC = os.environ.get('DCALC', os.path.join(ROOT, 'build/dcalc/dcalc')); OUT = os.environ.get('DCALC_OUT', os.path.join(ROOT, 'build/dcalc/out-m6')); os.makedirs(OUT, exist_ok=True)
FX = os.path.join(ROOT, 'docs/e0/docs/01_language_specification/validation_package/fixtures')
sys.path.insert(0, os.path.join(ROOT, 'tools')); import dcalc_rescache
RP = os.path.join(HERE, 'replay_m6.py'); fails = 0
def report(name, ok, detail=''):
    global fails; fails += not ok; print('%s  %s  %s' % ('PASS' if ok else 'FAIL', name, detail))
def st(l): m = re.search(r'\(Status (\w+)\)', l); return m.group(1) if m else '?'
def rows(txt): return [l for l in txt.splitlines() if ' => ' in l]
def replay(fx, out):
    t = dcalc_rescache.run_pure([sys.executable, RP, fx, out], 120)   # runall-speed: same script + same two files = same verdict
    return t.returncode, (t.stdout.strip().splitlines() or [''])[-1]
# (fixture, module whose rows are M6 Contracts rows, their expected beyond-release statuses); rows of other
# modules belong to earlier milestones and must answer the same status in both modes
CASES = (('affine_contracts.metta', 'AffineContracts', ['Checked', 'Checked', 'Refuted']),
         ('receipt_packets.metta', 'PacketMerges', ['Checked', 'Refuted']),
         ('parity_triangle.metta', 'ParityTriangle', ['Refuted', 'Checked', 'Checked', 'Checked']),
         ('skill_hive.metta', 'SkillHive|SkillHiveOriented|TickLibrary', ['Refuted', 'Checked', 'Checked', 'Checked', 'Checked', 'Refuted', 'Refuted', 'Checked', 'Checked', 'Refuted', 'Checked', 'Checked', 'Refuted', 'Refuted']),
         (os.path.join(HERE, 'fixtures', 'holo3.metta'), 'Holo3', ['Checked', 'Checked']),   # review-1 F3: (phi, iota^-1) in G
         (os.path.join(HERE, 'fixtures', 'iw2.metta'), 'Iw2', ['Checked', 'Checked']),   # review-2 F4: Def 10.2 intertwining on method parts only
         (os.path.join(HERE, 'fixtures', 'kof_hyp.metta'), 'KofHyp', ['Unsupported', 'Unsupported', 'Unsupported', 'Checked']),   # review-2 F5: Prop 10.4 hypotheses
         (os.path.join(HERE, 'fixtures', 'within_er.metta'), 'WithinER', ['Checked', 'Refuted', 'Refuted', 'Refuted', 'Checked', 'InvalidInput']),   # WX-TRANSFER: (Within d) <= boundary, tight/absent bound, Within premise in ComposeTransfers, refuted premise
         (os.path.join(HERE, 'fixtures', 'inline_ms.metta'), 'InlineUse', ['Refuted', 'Checked', 'Checked', 'Checked', 'Checked']),   # WX-TRANSFER D4: imported MethodSystem/Transfer/Derive keep their home meaning (importer's own ra -> InlineHome__ra; exact AB Refuted)
         (os.path.join(HERE, 'fixtures', 'inline_deep.metta'), 'DeepHome|DeepUse', ['InvalidInput', 'InvalidInput', 'Checked', 'Checked']),
         # WX-TRANSFER-2: Body responses on Subset/Product carriers (exact, refuted, Within, value pullback, multi-symmetry gauge,
         # a non-symmetry in the gauge; Product missing a factor, type-form From, no value, operator outside the fragment)
         (os.path.join(HERE, 'fixtures', 'wx2_body.metta'), 'Wx2Body', ['Checked', 'Refuted', 'Checked', 'Refuted', 'Checked', 'Refuted', 'InvalidInput', 'Unsupported', 'InvalidInput', 'Unsupported', 'InvalidInput']),
         # WX-TRANSFER-2 Do3 (wx-transfer review 2 F1): an Only-imported name that the module also declares is InvalidInput
         # WX-FINDTRANSFERS (t-2026-12-16-mettadinc-wx-findtransfers) Do3: FindTransfers / TransportSkill positives and negatives
         (os.path.join(HERE, 'fixtures', 'wxf_find.metta'), 'WxfFind', ['Checked'] * 7 + ['InvalidInput'] * 4 + ['Unsupported']),
         (os.path.join(HERE, 'fixtures', 'wx2_only_dup.metta'), 'DupOk|DupMs|DupMap|DupSym|DupHid', ['Refuted', 'Refuted', 'InvalidInput', 'InvalidInput', 'InvalidInput', 'Refuted']),
         # WX-TRANSFER-2: Ben's doc03 Example 3 module, unedited; every answered row equals doc03 Tables 12-14 and is replayed
         (os.path.join(ROOT, 'docs/e0/docs/03_four_worked_examples/validation_bundles/ex3_skill_share/skill_share.metta'), 'SkillShare|SkillShareDock|PalletBay',
          ['Checked', 'Checked', 'Checked', 'Checked', 'Checked', 'Refuted', 'Checked', 'Checked', 'Refuted', 'Checked', 'Refuted', 'Checked', 'Checked',
           'Refuted', 'Checked', 'Checked', 'Checked', 'Refuted', 'Checked', 'Checked', 'Checked',   # WX-FINDTRANSFERS: rows 5, 20, 21 (doc03 Table 14); wx-ex3-graded: rows 13-19 (doc03 Table 11, l.1943-1950)
           'Refuted', 'Checked', 'Checked', 'Refuted', 'Refuted', 'Checked', 'Checked', 'Refuted', 'Checked', 'Refuted', 'Checked']))   # wx-ex3-graded: row 28 (doc03 Table 12).  wx-transfer review 1 F1: an identical importer Transfer over a differently declared A is not reused (deep closure)
ismod = lambda l, mod: l.split(' ', 1)[0] in mod.split('|')   # mod may name several modules: 'A|B'
mine = lambda ls, mod: [l for l in ls if ismod(l, mod)]
for fx, mod, want in CASES:
    f = os.path.join(FX, fx); base = os.path.basename(fx)[:-6]   # fx may be an absolute path (review fixtures)
    r = subprocess.run([DCALC, f], capture_output=True, text=True, timeout=120); rel = rows(r.stdout); got = [st(l) for l in mine(rel, mod)]
    report('%s release mode: every answer Unsupported' % base, got == ['Unsupported'] * len(want), str(got))
    r = subprocess.run([DCALC, '--beyond-release', f], capture_output=True, text=True, timeout=120)
    o = os.path.join(OUT, base + '.out'); open(o, 'w').write(r.stdout); allr = rows(r.stdout); ls = mine(allr, mod); got = [st(l) for l in ls]
    oth = lambda X: [(l.split(' => ')[0], st(l)) for l in X if not ismod(l, mod)]
    report('%s other-module rows: same statuses in both modes' % base, oth(rel) == oth(allr), '%d rows' % len(oth(allr)))
    report('%s beyond-release statuses' % base, got == want, str(got))
    report('%s every Checked/Refuted row says Replayed True' % base, all('(Replayed True)' in l for l in ls if st(l) in ('Checked', 'Refuted')))
    rc, last = replay(f, o); report('%s independent replay' % base, rc == 0 and last.endswith('PASS'), last[:70])
    # canaries: each single edit must be rejected by the replayer
    full = r.stdout.splitlines(); idx = [i for i, l in enumerate(full) if ' => ' in l and ismod(l, mod)]
    edits = []
    for i in idx:
        l = full[i]
        if st(l) == 'Checked': edits.append(('Checked->Refuted', i, l.replace('(Status Checked)', '(Status Refuted)', 1)))
        if st(l) == 'Unsupported': edits.append(('Unsupported->Checked', i, l.replace('(Status Unsupported)', '(Status Checked)', 1)))   # review-2 F5: a refused KernelOf must not replay as Checked
        if st(l) == 'Refuted':
            edits.append(('Refuted->Checked', i, l.replace('(Status Refuted)', '(Status Checked)', 1)))
            edits.append(('OutputGap changed', i, re.sub(r'\(OutputGap \(Rat (-?\d+) (\d+)\)\)', lambda m: '(OutputGap (Rat %d %s))' % (int(m.group(1)) + 1, m.group(2)), l, 1)))
            edits.append(('witness not audited', i, re.sub(r'\(Audited \((Rat -?\d+ \d+|Tuple [^()]*)\)\)', lambda m: '(Audited (Rat 7777 1))' if m.group(1).startswith('Rat') else '(Audited (Tuple Nowhere Nowhere))', l, 1)))
            edits.append(('witness pair swapped to a meeting pair', i, re.sub(r'\(Reference \((Rat -?\d+ \d+|Tuple [^()]*)\)\)', lambda m: '(Reference (Rat 1 1))' if m.group(1).startswith('Rat') else '(Reference (Tuple Empty Empty))', l, 1)))
        g = re.search(r'\(Value \(Grade \(Rat (-?\d+) (\d+)\) \(Rat (-?\d+) (\d+)\)\)\)', l)
        v = re.search(r'\(Value \(Rat (-?\d+) (\d+)\)\)', l)
        dd = re.search(r'\(Defect \(Rat (-?\d+) (\d+)\)\)', l)
        if dd: edits.append(('Defect changed', i, l.replace(dd.group(0), '(Defect (Rat %d %s))' % (int(dd.group(1)) + 1, dd.group(2)), 1)))
        if v: edits.append(('scalar Value changed', i, l.replace(v.group(0), '(Value (Rat %d %s))' % (int(v.group(1)) + 1, v.group(2)), 1)))
        if g: edits.append(('Grade eta changed', i, l.replace(g.group(0), '(Value (Grade (Rat %s %s) (Rat %d %s)))' % (g.group(1), g.group(2), int(g.group(3)) + 1, g.group(4)), 1)))
    for k, (nm, i, nl) in enumerate(edits):
        if nl == full[i]: continue   # edit not applicable to this row shape
        t = list(full); t[i] = nl; tp = os.path.join(OUT, '%s_canary%d.out' % (base, k)); open(tp, 'w').write('\n'.join(t) + '\n')
        rc, last = replay(f, tp); report('%s canary %d (%s, row %d) rejected' % (base, k, nm, idx.index(i) + 1), rc != 0, last[:60])
    # WX-TRANSFER-2 review 1: per row, not a total count -- every replayable row (Checked/Refuted/Unsupported) needs an
    # applied canary; InvalidInput rows have no witness to edit (the old total-count test passed only by coincidence)
    _need = [i for i in idx if st(full[i]) in ('Checked', 'Refuted', 'Unsupported')]; _cov = {i for nm, i, nl in edits if nl != full[i]}
    report('%s canaries: at least one per row' % base, all(i in _cov for i in _need), '%d of %d replayable rows covered, %d applied' % (sum(1 for i in _need if i in _cov), len(_need), len(_cov and [1 for nm, i, nl in edits if nl != full[i]])))
# WX-TRANSFER-2 review 1: in DupHid a local Symmetry id-s takes the name of the Map id-s that the import copies without
# Only naming it.  Lookups are head-qualified, so the status alone cannot show whether the copy was renamed
# (DupHome__id-s) or kept as a second declaration of id-s; the binding digest (a hash of the inlined module) can.
# b0308909.. = renamed (one id-s); the pre-fix inliner, which kept both, gave eebd2d31..
_dh = [l for l in open(os.path.join(OUT, 'wx2_only_dup.out')).read().splitlines() if l.startswith('DupHid (CheckTransfer AB) => ')]
report('wx2_only_dup DupHid: copied id-s renamed, not a second declaration (digest)', len(_dh) == 1 and 'b0308909eb5b544d5b350b7f60425b92dc995d6f8e1e41d7066864c09dec3be4' in _dh[0], _dh[0][60:200] if _dh else 'no row')
# WX-TRANSFER-2 review 5 (high): the Only-name duplicate check is not limited to beyond mode or to (Use Contracts|Transfers)
# modules: plain Crisp UseDup / UseDupMap are InvalidInput in BOTH modes; the control UseOk (imports T, declares no T) is Checked.
_fc = os.path.join(HERE, 'fixtures', 'wx2_only_dup_crisp.metta')
for _mode in ([], ['--beyond-release']):
    _r = subprocess.run([DCALC] + _mode + [_fc], capture_output=True, text=True, timeout=120); _got = [(l.split(' ', 1)[0], st(l)) for l in rows(_r.stdout)]
    if _mode: open(os.path.join(OUT, 'wx2_only_dup_crisp.out'), 'w').write(_r.stdout)
    report('wx2_only_dup_crisp %s mode: UseOk Checked, UseDup and UseDupMap InvalidInput (no Use, any mode)' % ('beyond' if _mode else 'release'),
           _got == [('UseOk', 'Checked'), ('UseDup', 'InvalidInput'), ('UseDupMap', 'InvalidInput')], str(_got))
# negative gates (MILESTONES.md M6, negative tests 1-8; review-1 F2): mutants of skill_hive built at run time
SH = os.path.join(FX, 'skill_hive.metta'); _s = open(SH).read(); _i = _s.index('!(dc.run SkillHive'); SH_BODY, SH_REQS = _s[:_i], _s[_i:]
def neg(name, body, reqs):
    f = os.path.join(OUT, 'neg_%s.metta' % name); open(f, 'w').write(body + reqs)
    t = subprocess.run([DCALC, '--beyond-release', f], capture_output=True, text=True, timeout=60)
    return rows(t.stdout)
def run1(name, req): return neg(name, SH_BODY, '!(dc.run SkillHive %s)\n' % req)
r = run1('n1', '(ComposeTransfers (Output GoodCAchecked Transfer) (Output BCchecked Transfer) (Output ABchecked Transfer))')
report('neg1 wrong-direction composition -> InvalidInput', [st(l) for l in r] == ['InvalidInput'], r[0][-80:] if r else 'no row')
r = run1('n2', '(CheckKernelCoherence (Output GoodCAchecked Transfer))')
report('neg2 checked transfer read as a kernel/hive -> InvalidInput', [st(l) for l in r] == ['InvalidInput'], r[0][-80:] if r else 'no row')
_g = '    (Gauge A MirrorA) (Gauge B MirrorB) (Gauge C MirrorC))'; assert SH_BODY.count(_g) == 1
r = [l for l in neg('n3a', SH_BODY.replace(_g, '    (Gauge A MirrorA))'), SH_REQS) if '(Output Saturated Hive)' in l and 'CheckKernelCoherence' in l]
report('neg3a gauge saturated only at the base member -> Refuted with an intransitive triple', len(r) == 1 and st(r[0]) == 'Refuted' and '(Witness (Triple' in r[0], str([st(l) for l in r]))
_m = '(Symmetry MirrorB (Of B) (States flip-state) (Methods flip-method))'; assert SH_BODY.count(_m) == 1
r = [l for l in neg('n3b', SH_BODY.replace(_m, '(Symmetry MirrorB (Of B) (States same-state) (Methods same-method))'), SH_REQS) if '(Output Saturated Hive)' in l and 'CheckKernelCoherence' in l]
report('neg3b gauges at every member but not intertwined -> Refuted with an intransitive triple', len(r) == 1 and st(r[0]) == 'Refuted' and '(Witness (Triple' in r[0], str([st(l) for l in r]))
_e = '(Derive Saturated (KernelOf Beacons (Saturate Gauge))))'; assert SH_BODY.count(_e) == 1
_b7 = SH_BODY.replace(_e, '(Derive Saturated (KernelOf Beacons (Saturate Gauge)))\n  (Derive VPBad (CheckValuePullback BadCA)))')
r = neg('n7', _b7, ''.join('!(dc.run SkillHive %s)\n' % q for q in [
    '(ComposeTransfers (Output ABchecked Transfer) (Output BCchecked Transfer) (Output VPBad Transfer))',
    '(ComposeTransfers (Output ABchecked Transfer) (Output BCchecked Transfer) (Output VPBad ValueCertificate))',
    '(CheckKernelCoherence (Output VPBad Transfer))']))
report('neg7 value-pullback (sensitivity) certificate used as an adequacy/transfer premise -> InvalidInput', [st(l) for l in r] == ['InvalidInput'] * 3, str([st(l) for l in r]))
GC = os.path.join(FX, 'graded_closure.metta')
t = subprocess.run([DCALC, '--beyond-release', GC], capture_output=True, text=True, timeout=60)
r = [l for l in rows(t.stdout) if '(CheckTransitive (Output Thresholded Relation)' in l]
report('neg6 thresholded closure is not an equivalence closure -> Refuted with a transitivity witness', len(r) == 1 and st(r[0]) == 'Refuted' and 'TransitivityWitness' in r[0], str([st(l) for l in r]))
AC = os.path.join(FX, 'affine_contracts.metta')
t = subprocess.run([DCALC, '--beyond-release', AC], capture_output=True, text=True, timeout=60); full = t.stdout.splitlines()
ci = [i for i, l in enumerate(full) if l.startswith('AffineContracts Composite =>')]
ok8 = len(ci) == 1 and '(Grade (Rat 6 1) (Rat 1 2))' in full[ci[0]]
if ok8:
    u = list(full); u[ci[0]] = u[ci[0]].replace('(Grade (Rat 6 1) (Rat 1 2))', '(Grade (Rat 6 1) (Rat 3 10))', 1)
    tp = os.path.join(OUT, 'neg8_unamplified.out'); open(tp, 'w').write('\n'.join(u) + '\n')
    rc, last = replay(AC, tp); ok8 = rc != 0
report('neg8 composite residual 1/10+1/5 without amplification (6, 3/10) -> rejected by the replayer', ok8, '')
# KernelOf as a request (review-1 F4): Checked with a construction certificate, replayed; one tampered entry is rejected
_kq = ''.join('!(dc.run SkillHive %s)\n' % q for q in ['(KernelOf Beacons)', '(KernelOf Beacons (Saturate Gauge))'])
kf = os.path.join(OUT, 'kernelof.metta'); open(kf, 'w').write(SH_BODY + _kq)
tb = subprocess.run([DCALC, '--beyond-release', kf], capture_output=True, text=True, timeout=60).stdout
tr = subprocess.run([DCALC, kf], capture_output=True, text=True, timeout=60).stdout
kr = rows(tb)
report('KernelOf as a request: beyond-release Checked with a construction certificate', [st(l) for l in kr] == ['Checked'] * 2 and all('(Construction (Kind KernelOf)' in l for l in kr), str([st(l) for l in kr]))
report('KernelOf as a request: release mode Unsupported', [st(l) for l in rows(tr)] == ['Unsupported'] * 2, str([st(l) for l in rows(tr)]))
ko = os.path.join(OUT, 'kernelof.out'); open(ko, 'w').write(tb)
rc, last = replay(kf, ko); report('KernelOf rows replayed (construction recomputed)', rc == 0, last)
for k, (old, new) in enumerate([(' 1) (Entry', ' 0) (Entry'), (' 0) (Entry', ' 1) (Entry')]):
    u = tb.splitlines(); i = [j for j, l in enumerate(u) if old in l]
    if not i: report('KernelOf tamper %d applicable' % k, False, 'pattern absent'); continue
    u[i[0]] = u[i[0]].replace(old, new, 1); tp = os.path.join(OUT, 'kernelof_t%d.out' % k); open(tp, 'w').write('\n'.join(u) + '\n')
    rc, last = replay(kf, tp); report('KernelOf tamper %d (entry %s->%s) rejected' % (k, old.strip()[0], new.strip()[0]), rc != 0, last)
# neg4 / neg5 have no mechanism in this milestone (review-1 F2): stated as NOT IMPLEMENTED, never counted as PASS
# review-2 F1: negative test 4 (an Unmeasured correspondence is not zero-filled)
_n4 = os.path.join(HERE, 'fixtures', 'neg4_unmeasured.metta')
_o4 = subprocess.run([DCALC, '--beyond-release', _n4], capture_output=True, text=True, timeout=60).stdout
report('neg4 Unmeasured correspondence -> Unknown with an Open Triple (not zero-filled)', '(Status Unknown)' in _o4 and '(Open (Triple' in _o4 and '(Status Refuted)' not in _o4, _o4[:160])
_zf = os.path.join(OUT, 'neg4_measured_control.metta')
open(_zf, 'w').write(open(_n4).read().replace('Opposite Unmeasured', 'Opposite Measured'))
_oz = subprocess.run([DCALC, '--beyond-release', _zf], capture_output=True, text=True, timeout=60).stdout
report('neg4 control: the same hive measured gives a definite verdict (Refuted), so Unknown is due to Unmeasured', '(Status Refuted)' in _oz, _oz[:120])
# review-2 F6: LeastCoherentRefinement scope is cliques + equal-weight chordless cycles; anything else must be
# Unsupported with a reason that names the gap (never a wrong optimum, never a silent fallback).
_pt = os.path.join(FX, 'parity_triangle.metta'); _pts = open(_pt).read()
_pb = _pts[_pts.index('(DC.Module'):_pts.index(';; @end')].rstrip()
_pw = _pb.replace('(DC.Module ParityTriangle', '(DC.Module LcrWeighted', 1).replace('(Weights (M1 (Rat 1 3)) (M2 (Rat 1 3)) (M3 (Rat 1 3)))', '(Weights (M1 (Rat 1 2)) (M2 (Rat 1 4)) (M3 (Rat 1 4)))')
assert _pw != _pb
_lw = os.path.join(OUT, 'lcr_weighted.metta'); open(_lw, 'w').write(_pw + '\n!(dc.run LcrWeighted (LeastCoherentRefinement Triangle))\n!(dc.run LcrWeighted (ConsensusCost Triangle))\n')
_ol = subprocess.run([DCALC, '--beyond-release', _lw], capture_output=True, text=True, timeout=60).stdout.splitlines()
# M6-rest: the general exact LP lifts the F6 scope limit; the same hive is now Checked and its certificate must replay.
_lo = os.path.join(OUT, 'lcr_weighted.out'); open(_lo, 'w').write('\n'.join(_ol) + '\n')
_rr = subprocess.run([sys.executable, os.path.join(HERE, '..', 'm6rest', 'replay_m6rest.py'), _lw, _lo], capture_output=True, text=True)
report('F6 (M6-rest) LCR on unequal-weight parity triangle -> Checked by the exact LP, certificate replayed', len(_ol) == 2 and '(Status Checked)' in _ol[0] and '(Method LinearProgram)' in _ol[0] and _rr.returncode == 0, (_ol or [''])[0][:140])
report('F6 control: ConsensusCost on the same weighted hive is still evaluated (scope limit is LCR only)', len(_ol) == 2 and '(Status Unsupported)' not in _ol[1] and '(Status InvalidInput)' not in _ol[1], (_ol + ['', ''])[1][:120])
# review-2 F1: negative test 5 (merge claims with unmeasured receipt identities answer Unknown)
_n5 = os.path.join(HERE, 'fixtures', 'neg5_receipts.metta')
_o5 = subprocess.run([DCALC, '--beyond-release', _n5], capture_output=True, text=True, timeout=60).stdout
_s5 = [l.split('(Status ', 1)[1].split(')', 1)[0] for l in _o5.splitlines() if '(Status ' in l]
report('neg5 merge model: fork with unmeasured shared distinctions -> every merge-dependent claim Unknown (CheckImplementation x2, ThenContracts), refused through the Fork', _s5 == ['Unknown'] * 3 and '(Open (Fork Copies (Of ForkMemory) (Merge join) (Shared Unmeasured)))' in _o5 and 'ReceiptIdentities' not in _o5, str(_s5))
_c5 = os.path.join(OUT, 'neg5_measured.metta')
open(_c5, 'w').write(open(_n5).read().replace('(Shared Unmeasured)', '(Shared Measured)'))   # control: shared distinctions measured
_oc = subprocess.run([DCALC, '--beyond-release', _c5], capture_output=True, text=True, timeout=60).stdout
_sc = [l.split('(Status ', 1)[1].split(')', 1)[0] for l in _oc.splitlines() if '(Status ' in l]
report('neg5 control: identities recorded gives definite verdicts (no Unknown), so Unknown is due to the unmeasured identities', len(_sc) == 3 and 'Unknown' not in _sc and all(x in ('Checked', 'Refuted') for x in _sc), str(_sc))
_r5 = subprocess.run([DCALC, _n5], capture_output=True, text=True, timeout=60).stdout
report('neg5 release mode: Fork is beyond-release only (no Unknown/Checked from release)', 'Unknown' not in _r5 and '(Status Checked)' not in _r5, _r5[:120])
# WX-TRANSFER Do3: an invalid (negative) or duplicate (Within d) is InvalidInput in both modes (admission), never Checked
_wb = os.path.join(HERE, 'fixtures', 'within_bad.metta')
for _md in ([], ['--beyond-release']):
    _ow = subprocess.run([DCALC] + _md + [_wb], capture_output=True, text=True, timeout=60).stdout
    _sw = [l.split('(Status ', 1)[1].split(')', 1)[0] for l in _ow.splitlines() if '(Status ' in l]
    report('within_bad %s: negative and duplicate Within -> InvalidInput x2' % ('beyond' if _md else 'release'), _sw == ['InvalidInput'] * 2, str(_sw))
# wx-transfer review 1 F1: the shallow-reuse inliner's output for inline_deep (DeepUse Chain Checked, captured from fd712b7)
# must be rejected by the independent replayer; the pre-fix replayer accepted it.
rc, last = replay(os.path.join(HERE, 'fixtures', 'inline_deep.metta'), os.path.join(HERE, 'fixtures', 'inline_deep_shallow.out'))
report('inline_deep shallow-reuse output (wrong Checked) rejected by replay', rc != 0, last[:70])
print('m6_gates: %s' % ('PASS' if not fails else 'FAIL (%d)' % fails)); sys.exit(1 if fails else 0)

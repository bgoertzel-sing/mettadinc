#!/usr/bin/env python3
"""Gates for t-2026-12-01-mettadinc-wx-mapcall: map calls in bodies (plain (F a), parameterised (G p x) with Switch,
partial (Observe (lab lo)) and Action port families (step $s)).  Each form has a positive gate (hand answer Checked),
a mutant (hand answer Refuted: the call must really be evaluated) and a negative (argument outside its carrier or an
unknown head -> not Checked).  Every gate runs in release mode and with --beyond-release."""
import os, re, subprocess, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
DC = os.environ.get('DCALC', os.path.join(ROOT, 'build', 'dcalc', 'dcalc'))
FXD = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures')
fails = 0
def report(name, ok, det=''):
    global fails
    print(('PASS  ' if ok else 'FAIL  ') + name + ('' if ok else '  :: ' + str(det)[:300]))
    if not ok: fails += 1
def rows(path, args=()):
    o = subprocess.run([DC] + list(args) + [path], capture_output=True, text=True, timeout=120, cwd=FXD)
    out = {}
    for l in o.stdout.splitlines():
        if ' => ' not in l: continue
        k, v = l.split(' => ', 1)
        st = re.search(r'\(Status ([A-Za-z]+)\)', v); rs = re.search(r'\(Reason "([^"]*)"', v)
        out[k.strip()] = (st.group(1) if st else None, rs.group(1) if rs else '', v)
    return out
G = [  # (fixture, request, expected status or '!Checked', reason substring, label)
    ('mapcall_plain.metta',   'MP (CheckNow R)',      'Checked',  '', 'plain (tag $a) to a Table map'),
    ('mapcall_plain.metta',   'MPM (CheckNow R)',     'Refuted',  '', 'plain mutant: tag r->k1'),
    ('mapcall_plain.metta',   'MPX (CheckNow R)',     '!Checked', 'nosuch', 'plain negative: unknown head'),
    ('mapcall_param.metta',   'MQ (CheckNow R)',      'Checked',  '', 'param (pick lo $a), Switch on $s'),
    ('mapcall_param.metta',   'MQM (CheckNow R)',     'Refuted',  '', 'param mutant: (pick hi $a)'),
    ('mapcall_param.metta',   'MQX (CheckNow R)',     '!Checked', 'zz', 'param negative: zz not in Pol'),
    ('mapcall_partial.metta', 'MR (CheckNow R)',      'Checked',  '', 'partial Observe (lab lo), Body calls tag'),
    ('mapcall_partial.metta', 'MRM (CheckNow R)',     'Refuted',  '', 'partial mutant: tag r->k1'),
    ('mapcall_partial.metta', 'MRX (CheckNow R)',     '!Checked', 'zz', 'partial negative: (lab zz)'),
    ('mapcall_port.metta',    'MF (CheckUpdates R)',  'Checked',  '', 'port family (step $s) over Cases+Switch'),
    ('mapcall_port.metta',    'MFM (CheckUpdates R)', 'Refuted',  '', 'port mutant: nxt q->p'),
    ('mapcall_port.metta',    'MFX (CheckUpdates R)', '!Checked', 'w', 'port negative: (step w)'),
]
for mode in ([], ['--beyond-release']):
    tag = ' [%s]' % (mode[0] if mode else 'release')
    cache = {}
    for fx, req, want, rsn, label in G:
        if fx not in cache: cache[fx] = rows(os.path.join(FXD, fx), mode)
        g = cache[fx].get(req)
        ok = g is not None and ((g[0] != 'Checked' and rsn in g[1]) if want == '!Checked' else g[0] == want)
        report('%s: %s -> %s%s' % (req, label, want, tag), ok, g)
print('m0_mapcall gates: %s' % ('FAIL (%d)' % fails if fails else 'all PASS'))
sys.exit(1 if fails else 0)

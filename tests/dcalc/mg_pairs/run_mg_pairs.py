#!/usr/bin/env python3
"""t-2026-12-22-mettadinc-wx-mg-pairs: known-answer canary for (Pairs P) in CheckImplementation (docs/MG-PAIRS.md).
Usage: run_mg_pairs.py [path/to/dcalc]. Exit 0 iff every row matches the hand-computed expectation."""
import os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
DC = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '../../../build/dcalc/dcalc'))
FX = os.path.join(HERE, 'fixtures')
# (request substring, status, AuditedPairs or None, reason substring or None)
BEYOND = [
    ('NoPairs', 'Refuted', None, 'violates the affine bound'),
    ('Diag', 'Checked', '2', None),
    ('AllTrue', 'Refuted', None, 'violates the affine bound'),
    ('NoneTrue', 'Checked', '0', None),
    ('NotBool', 'InvalidInput', None, 'must map To Bool'),
    ('Partial', 'Unsupported', None, 'has no Bool value'),
    ('Missing', 'InvalidInput', None, 'undeclared name nosuch'),
]
def run(flags):
    r = subprocess.run([DC] + flags + ['pairs_canary.metta'], cwd=FX, capture_output=True, text=True, timeout=120)
    return r.returncode, r.stdout.splitlines()
def field(rx, l):
    m = re.search(rx, l); return m.group(1) if m else None
bad = 0
rc, lines = run(['--beyond-release'])
if rc != 0 or len(lines) != len(BEYOND): print('FAIL beyond rc=%d lines=%d' % (rc, len(lines))); sys.exit(1)
wit = {}
for (name, st, ap, why), l in zip(BEYOND, lines):
    got = (field(r'\(Status (\w+)\)', l), field(r'\(AuditedPairs (\d+)\)', l), field(r'\(Reason "([^"]*)"', l) or '')
    ok = ('CheckImplementation %s ' % name) in l and got[0] == st and got[1] == ap and (why is None or why in got[2])
    wit[name] = field(r'(\(Witness .*?\)\)\))', l)
    print('%-4s %-9s %-12s AuditedPairs=%s' % ('ok' if ok else 'FAIL', name, got[0], got[1])); bad += not ok
same = wit['NoPairs'] is not None and wit['NoPairs'] == wit['AllTrue']
print('%-4s all-True Pairs gives the same witness as no Pairs' % ('ok' if same else 'FAIL')); bad += not same
rc, lines = run([])   # release guard: Contracts is outside the first release, Pairs changes nothing there
rel = rc == 0 and len(lines) == 7 and all('(Status Unsupported)' in l and 'outside the first release' in l for l in lines[:6]) and '(Status InvalidInput)' in lines[6]
print('%-4s release: 6x Unsupported (Contracts outside first release) + load-time InvalidInput' % ('ok' if rel else 'FAIL')); bad += not rel
print('mg_pairs: %d failures' % bad); sys.exit(1 if bad else 0)

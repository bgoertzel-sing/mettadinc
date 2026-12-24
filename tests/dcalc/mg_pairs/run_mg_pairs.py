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
    ('NoPairs', 'Refuted', None, 'violates the affine bound'),   # Grade 0 15/16: one grid step below gap 1
    ('NoPairs', 'Checked', '4', None),   # Grade 0 1: gap equals bound (strict >)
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
    wit.setdefault(name, field(r'(\(Witness .*?\)\)\))', l))
    print('%-4s %-9s %-12s AuditedPairs=%s' % ('ok' if ok else 'FAIL', name, got[0], got[1])); bad += not ok
same = wit['NoPairs'] is not None and wit['NoPairs'] == wit['AllTrue']
print('%-4s all-True Pairs gives the same witness as no Pairs' % ('ok' if same else 'FAIL')); bad += not same
rc, lines = run([])   # release guard: Contracts is outside the first release, Pairs changes nothing there
rel = rc == 0 and len(lines) == 9 and all('(Status Unsupported)' in l and 'outside the first release' in l for l in lines[:8]) and '(Status InvalidInput)' in lines[8]
print('%-4s release: 8x Unsupported (Contracts outside first release) + load-time InvalidInput' % ('ok' if rel else 'FAIL')); bad += not rel
# doc04 rows 83-89 (memory_goals bundle, --beyond-release): status must equal doc_expected.tsv; Refuted rows name the affine bound
import csv
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
BUNDLE = os.path.join(ROOT, 'docs', 'e0', 'docs', '04_omega_memory_goals_part1', 'validation_bundle')
exp = {int(r[1]): r[2].split()[0] for r in csv.reader(open(os.path.join(ROOT, 'tests', 'dcalc', 'examples_e2e', 'doc_expected.tsv')), delimiter='\t') if r and r[0] == 'mg'}
r = subprocess.run([DC, '--beyond-release', 'memory_goals.metta'], cwd=BUNDLE, capture_output=True, text=True, timeout=1800)
rows = [l for l in r.stdout.splitlines() if re.match(r'(\S+) (.*?) => ', l)]
if r.returncode != 0 or len(rows) < 89: print('FAIL doc04 mg rc=%d rows=%d' % (r.returncode, len(rows))); bad += 1
else:
    for i in range(83, 90):
        l = rows[i - 1]; st = field(r'\(Result \(Status (\w+)\)', l); why = field(r'\(Reason "([^"]*)"', l) or ''
        ok = st == exp.get(i) and (st != 'Refuted' or 'violates the affine bound' in why)
        print('%-4s doc04 mg %d %-9s (doc04 %s)' % ('ok' if ok else 'FAIL', i, st, exp.get(i))); bad += not ok
print('mg_pairs: %d failures' % bad); sys.exit(1 if bad else 0)

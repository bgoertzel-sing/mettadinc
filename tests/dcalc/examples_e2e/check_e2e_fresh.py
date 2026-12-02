#!/usr/bin/env python3
"""WX-GRADED v2 review 1 F1 (t-2026-12-02-mettadinc-wx-graded-v2): e2e-table freshness gate.
Re-runs every worked-example request with the current binary into build/e2e_fresh/out (run_e2e.py --out), rebuilds the
per-document tables there (make_tables with OUT/H redirected), and fails if any committed out/*.tsv or doc0N_*.md differs.
Fix a failure by regenerating: python3 tests/dcalc/examples_e2e/run_e2e.py && (cd tests/dcalc/examples_e2e && python3 make_tables.py)."""
import difflib, os, shutil, subprocess, sys
H = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(H, '../../..'))
F = os.path.join(ROOT, 'build/e2e_fresh'); FO = os.path.join(F, 'out')
# The committed tables were made with the pinned proof backend; without it ex2 CheckBlockPartition rows are Conditional.
miss = [v for v in ('DCALC_CADICAL', 'DCALC_CAKE_LPR', 'DCALC_CADICAL_SHA256', 'DCALC_CAKE_LPR_SHA256') if not os.environ.get(v)]
if miss: print('e2e_fresh: FAIL (proof backend not pinned, unset: %s)' % ' '.join(miss)); sys.exit(1)
shutil.rmtree(F, ignore_errors=True); os.makedirs(FO)
p = subprocess.run([sys.executable, os.path.join(H, 'run_e2e.py'), '--out', FO], cwd=ROOT, capture_output=True, text=True)
print(p.stdout.rstrip())
if p.returncode: print(p.stderr[-2000:]); print('e2e_fresh: FAIL (run_e2e rc=%d)' % p.returncode); sys.exit(1)
shutil.copy(os.path.join(H, 'doc_expected.tsv'), F)
sys.path.insert(0, H); import make_tables as mt
mt.OUT, mt.H = FO, F; mt.main()
bad = 0
pairs = [(os.path.join('out', n), os.path.join(FO, n)) for n in sorted(os.listdir(FO))] + \
        [(n, os.path.join(F, n)) for n in sorted(mt.DOCS.values())]
for rel, fresh in pairs:
    com = os.path.join(H, rel)
    a = open(com).read() if os.path.exists(com) else ''
    b = open(fresh).read()
    if a != b:
        bad += 1; print('STALE %s' % rel)
        for l in list(difflib.unified_diff(a.splitlines(), b.splitlines(), 'committed', 'fresh', lineterm='', n=0))[:12]: print('   ', l[:200])
    else: print('FRESH %s' % rel)
print('e2e_fresh: %s (%d of %d committed files stale)' % ('FAIL' if bad else 'PASS', bad, len(pairs)))
sys.exit(1 if bad else 0)

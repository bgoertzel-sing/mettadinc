#!/usr/bin/env python3
"""t-2026-12-30-mettadinc-ex1-codes-repair, acceptance 4: run_until.py (ex1 rows 20, 21) and run_plainimport.py
(rows 34, 35, 36) still catch a wrong answer in the rows whose expectation changed.  Not a dcalc-run-all section.
Each gate runs unmodified against a stand-in dcalc that calls the real one and alters one ex1 beyond row:
  control: nothing altered, the gate must pass.
  count:   the row's first (Codes N) becomes N-1; status: the row's Checked becomes Unsupported.
  A plant is caught when the gate exits 1 and one of its FAIL lines names the row.
DCALC_CACHE must name a directory (tools/dcalc_rescache.py): the real ex1 run is then made once and reused."""
import os, re, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
REAL = os.path.join(ROOT, 'build', 'dcalc', 'dcalc')
GATES = {'run_until.py': ('DCALC_UNTIL_DC', ((20, 'FewestAtFifth'), (21, 'FewestAtHalf'))),
         'run_plainimport.py': ('DCALC_PLAIN_DC', ((34, 'BestBuckets'), (35, 'BestGrid'), (36, 'Fewest')))}
STANDIN = r'''#!%s
import os, re, sys
sys.path.insert(0, %r); import dcalc_rescache
os.environ['DCALC_CACHE'] = os.environ.pop('PLANT_CACHE')
for v in ('DCALC_UNTIL_DC', 'DCALC_PLAIN_DC'): os.environ.pop(v, None)
p = dcalc_rescache.run([%r] + sys.argv[1:], os.getcwd(), 5400)
row, kind = os.environ['PLANT'].split(':')
n = 0
for l in p.stdout.splitlines():
    if sys.argv[1:] == ['--beyond-release', 'belief_memory.metta'] and re.match(r'^\S+ %%s => ' %% re.escape(row), l):
        old = l; n += 1
        if kind == 'count': l = re.sub(r'\(Codes (\d+)\)', lambda m: '(Codes %%d)' %% (int(m.group(1)) - 1), l, count=1)
        if kind == 'status': l = l.replace('(Status Checked)', '(Status Unsupported)', 1)
        if l == old: sys.exit('plant had no effect')
    print(l)
sys.stderr.write(p.stderr); sys.exit(p.returncode)
''' % (sys.executable, os.path.join(ROOT, 'tools'), REAL)
cache = os.environ.get('DCALC_CACHE')
if not cache: sys.exit('set DCALC_CACHE to a directory')
d = os.path.join(ROOT, 'build', 'planted_codes'); shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
with open(os.path.join(d, 'dcalc'), 'w') as fh: fh.write(STANDIN)
os.chmod(os.path.join(d, 'dcalc'), 0o755)
fails = 0
for gate, (var, rows) in GATES.items():
    plants = [(None, 'none', 'control')] + [(i, rq, k) for i, rq in rows for k in ('count', 'status')]
    for i, rq, kind in plants:
        env = {k: v for k, v in os.environ.items() if k != 'DCALC_CACHE'}
        env.update({var: d, 'PLANT_CACHE': os.path.abspath(cache), 'PLANT': '%s:%s' % (rq, kind)})
        p = subprocess.run([sys.executable, os.path.join(HERE, gate)], cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
        F = [l for l in p.stdout.splitlines() if l.startswith('FAIL')]
        if i is None: ok = p.returncode == 0 and not F; name = 'control, nothing altered: gate passes'
        else: ok = p.returncode == 1 and any(re.search(r'\bex1 %d\b' % i, l) for l in F); name = 'row %d %s, wrong %s: gate fails and names the row' % (i, rq, kind)
        fails += not ok
        print('%s  %s %s' % ('PASS' if ok else 'FAIL', gate, name), flush=True)
        for l in F or ([] if ok else p.stdout.splitlines()[-4:]): print('        gate said: ' + l[:230], flush=True)
print('planted codes: %s (%d failed)' % ('PASS' if not fails else 'FAIL', fails))
sys.exit(1 if fails else 0)

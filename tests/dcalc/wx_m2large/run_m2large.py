#!/usr/bin/env python3
"""t-2026-12-23-mettadinc-wx-m2-large gates (docs/M2_LARGE.md).  Fixtures from make_fixtures.py (hand-computed
answers in its docstring): the saturating counter Ctr<n> with n = 300 (above the release bound 256 and above 255,
so an 8-bit state index or a pair index taken mod 256 shows), n = 1024 (at the beyond cap) and n = 1025 (one above).
  beyond, n = 300:  CtrMemory Checked with 300 singleton blocks covering s0..s299; CheckNow TopRep Checked;
           CheckUpdates TopRep Refuted with an UpdateWitness replayed here (both codes lo, after inc lo vs hi);
           CheckBehavioral TopRep Refuted with a WordWitness replayed here (codes equal, the word separates top,
           and it is the shortest: n-1-max(i,j) steps, 298 for (s0 s1); Left/Right are top after the word); CheckNow/CheckUpdates/CheckBehavioral
           IdRep and CheckBehavioral StillRep Checked.
  beyond, n = 1024: CtrMemory Checked (1024 singleton blocks), CheckBehavioral StillRep Checked.
  beyond, n = 1025: CtrMemory and CheckBehavioral StillRep Unsupported, reason names the cap 1024.
  release (all n):  CtrMemory and every CheckBehavioral Unsupported with the release reason (256), as at base;
           CheckNow/CheckUpdates rows (never bounded) answer as in beyond, byte for byte.
  Every run: exit 0, peak RSS <= 2 GiB.
DCALC_WX_DC overrides the build dir (run_m2large_mutants.py)."""
import os, re, resource, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
DC = os.path.join(os.environ.get('DCALC_WX_DC') or os.path.join(ROOT, 'build', 'dcalc'), 'dcalc')
FX = os.path.join(HERE, 'fixtures')
CAP = 1024
fails = 0
def report(name, ok, det=''):
    global fails
    print('%s  %s%s' % ('PASS' if ok else 'FAIL', name, '' if ok else '  :: %s' % (str(det)[:300],)), flush=True)
    if not ok: fails += 1
def status(l): m = re.search(r'\(Result \(Status (\w+)\)', l or ''); return m.group(1) if m else 'MISSING'
def reason(l): m = re.search(r'\(Reason "((?:[^"\\]|\\.)*)"\)', l or ''); return m.group(1) if m else ''
def run(args):
    r0 = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    p = subprocess.run([DC] + args, cwd=FX, capture_output=True, text=True, timeout=3600)
    rss = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    rows = {}
    for l in p.stdout.splitlines():
        m = re.match(r'^(\S+) (.*?) => (\(Result .*)$', l)
        if m: rows[m.group(2)] = m.group(3)
    return p.returncode, rows, max(rss, r0)
def idx(s): return int(s[1:])
def blocks(l):
    m = re.search(r'\(Partition ((?:\(Block[^()]*\)\s*)*)\)', l or '')
    return [b.split() for b in re.findall(r'\(Block ([^()]*)\)', m.group(1))] if m else None
def check_minimize(tag, l, n):
    b = blocks(l)
    ok = status(l) == 'Checked' and b is not None and len(b) == n and all(len(x) == 1 for x in b) \
        and sorted(idx(x[0]) for x in b) == list(range(n))
    report('%s CtrMemory Checked, %d singleton blocks covering s0..s%d' % (tag, n, n - 1), ok,
           (status(l), None if b is None else (len(b), [x for x in b if len(x) != 1][:3])))
def band(i, n): return 'hi' if i == n - 1 else 'lo'
def inc(i, n): return min(i + 1, n - 1)
def check_update_witness(tag, l, n):
    m = re.search(r'\(UpdateWitness \(Pair (s\d+) (s\d+)\) \(Action inc\) \(Codes (\w+) (\w+)\) \(Left (\w+)\) \(Right (\w+)\)\)', l or '')
    if status(l) != 'Refuted' or not m: report('%s CheckUpdates TopRep Refuted with an UpdateWitness' % tag, False, (status(l), (l or '')[:200])); return
    x, y = idx(m.group(1)), idx(m.group(2))
    ok = x < n and y < n and (m.group(3), m.group(4)) == (band(x, n), band(y, n)) == ('lo', 'lo') \
        and (m.group(5), m.group(6)) == (band(inc(x, n), n), band(inc(y, n), n)) and m.group(5) != m.group(6)
    report('%s CheckUpdates TopRep Refuted, UpdateWitness (%s %s) replayed: codes lo lo, after inc %s %s'
           % (tag, m.group(1), m.group(2), m.group(5), m.group(6)), ok, m.group(0))
def check_word_witness(tag, l, n):
    m = re.search(r'\(WordWitness \(Pair (s\d+) (s\d+)\) \(Codes (\w+) (\w+)\) \(Word((?: \(Do \w+\))*)\) \(Query top\) \(Left (\w+)\) \(Right (\w+)\)', l or '')
    if status(l) != 'Refuted' or not m: report('%s CheckBehavioral TopRep Refuted with a WordWitness' % tag, False, (status(l), (l or '')[:200])); return
    x, y = idx(m.group(1)), idx(m.group(2)); word = re.findall(r'\(Do (\w+)\)', m.group(5))
    a, b = x, y
    for _ in word: a, b = inc(a, n), inc(b, n)
    need = n - 1 - max(x, y)
    ok = x < n and y < n and x != y and (m.group(3), m.group(4)) == (band(x, n), band(y, n)) and m.group(3) == m.group(4) \
        and set(word) <= {'inc'} and (a == n - 1) != (b == n - 1) and len(word) == need \
        and (m.group(6), m.group(7)) == (str(a == n - 1), str(b == n - 1))
    report('%s CheckBehavioral TopRep Refuted, WordWitness (%s %s) replayed: separates top after %d steps (shortest %d)'
           % (tag, m.group(1), m.group(2), len(word), need), ok, (m.group(1), m.group(2), m.group(3), m.group(4), len(word), m.group(6), m.group(7)))
def unsup(tag, rows, row, cap, req):
    l = rows.get(row); want = '%s: more than %d states is outside the M2 table engine' % (req, cap)
    report('%s %s Unsupported (%s)' % (tag, row, want), status(l) == 'Unsupported' and reason(l) == want, (status(l), reason(l)))
REL = {}
for n in (300, 1024, 1025):
    f = 'ctr_%d.metta' % n
    for mode in ('beyond', 'release'):
        tag = 'Ctr%d (%s):' % (n, '--beyond-release' if mode == 'beyond' else 'release')
        rc, rows, rss = run((['--beyond-release'] if mode == 'beyond' else []) + [f])
        report('%s exit 0, peak RSS %d MiB <= 2048 MiB' % (tag, rss // 1024), rc == 0 and rss <= 2 * 1024 * 1024, (rc, rss))
        REL[(n, mode)] = rows
        report('%s CheckNow TopRep Checked' % tag, status(rows.get('(CheckNow TopRep)')) == 'Checked', status(rows.get('(CheckNow TopRep)')))
        if mode == 'release':
            unsup(tag, rows, 'CtrMemory', 256, 'MinimizeForQueries')
            for r in [k for k in rows if k.startswith('(CheckBehavioral')]: unsup(tag, rows, r, 256, 'CheckBehavioral')
            same = [k for k in rows if not k.startswith('(CheckBehavioral') and k != 'CtrMemory']
            report('%s unbounded rows %s equal beyond byte for byte' % (tag, ' '.join(same)),
                   all(rows[k] == REL[(n, 'beyond')].get(k) for k in same), [k for k in same if rows[k] != REL[(n, 'beyond')].get(k)])
        elif n <= CAP:
            check_minimize(tag, rows.get('CtrMemory'), n)
            report('%s CheckBehavioral StillRep Checked' % tag, status(rows.get('(CheckBehavioral StillRep)')) == 'Checked', status(rows.get('(CheckBehavioral StillRep)')))
            if n == 300:
                check_update_witness(tag, rows.get('(CheckUpdates TopRep)'), n)
                check_word_witness(tag, rows.get('(CheckBehavioral TopRep)'), n)
                for r in ('(CheckNow IdRep)', '(CheckUpdates IdRep)', '(CheckBehavioral IdRep)'):
                    report('%s %s Checked' % (tag, r), status(rows.get(r)) == 'Checked', status(rows.get(r)))
        else:
            unsup(tag, rows, 'CtrMemory', CAP, 'MinimizeForQueries')
            unsup(tag, rows, '(CheckBehavioral StillRep)', CAP, 'CheckBehavioral')
print('run_m2large: %s' % ('PASS' if not fails else 'FAIL (%d)' % fails))
sys.exit(1 if fails else 0)

#!/usr/bin/env python3
"""runall-speed Do 3: compare an old-style and a new-style dcalc-run-all on the same commit.
Usage: compare_runs.py OLD_LOG OLD_BUILD NEW_LOG NEW_BUILD
  *_LOG   the run's stdout (the `resource NAME: exit ...` lines and the final `dcalc-run-all: PASS|FAIL`)
  *_BUILD the run's build/ directory (or a copy): NAME.out per section, dcalc-resources.tsv
Checks, per section: present in both runs, same exit, same number of PASS lines, same number of FAIL lines (from
build/NAME.out, or from the section's block in the run log when it writes no .out file), and for
mutant sections the same set of `mutant <name>` rows reported caught (PASS); a mutant section with no such row (wx_sym,
wx_dproc, wx_bvtable, wx_small: `PASS  m3 caught by the gates`) compares the names of its PASS rows instead.
Prints a table and the wall/CPU totals.
Exit 0 iff every section matches and both runs say the same final word."""
import os, re, sys
RES = re.compile(r'^resource (\S+): exit (-?\d+), wall ([\d.]+) s, user ([\d.]+) s, sys ([\d.]+) s, max RSS (\d+) KiB')
MUT = re.compile(r'^PASS\s+(?:mutant\s+)?(\S+?)(?::| \(|\s)')

def load(log, build):
    secs, final, block, cur = {}, None, {}, None
    for l in open(log, errors='replace'):
        if l.startswith('== '): cur = l[3:].split()[0] if l[3:].split() else None
        elif cur: block.setdefault(cur, []).append(l.rstrip('\n'))
        m = RES.match(l)
        if m: secs[m.group(1)] = dict(exit=int(m.group(2)), wall=float(m.group(3)), cpu=float(m.group(4)) + float(m.group(5)), rss=int(m.group(6)))
        if l.startswith('dcalc-run-all: '): final = l.split(':', 1)[1].strip()
    for n, s in secs.items():
        f = os.path.join(build, n + '.out'); txt = open(f, errors='replace').read() if os.path.exists(f) else ''
        lines = txt.splitlines(); s['has_out'] = os.path.exists(f)
        if not s['has_out']: lines = block.get(n, [])   # section without a build/NAME.out: its PASS/FAIL lines are in the run log
        s['pass'] = sum(l.startswith('PASS') for l in lines); s['fail'] = sum(l.startswith('FAIL') for l in lines)
        s['caught'] = sorted(l.split(':')[0] for l in lines if l.startswith('PASS') and 'mutant' in l) if n.endswith('_mutants') else []
        if n.endswith('_mutants') and not s['caught']:   # review gap 1: wx_sym/wx_dproc/wx_bvtable/wx_small write `PASS  m3 caught by the gates`
            s['caught'] = sorted(m.group(1) for m in map(MUT.match, lines) if m)   # or `PASS  m3: N gate FAILs`, no word "mutant"
    return secs, final

def main(a):
    if len(a) != 4: print(__doc__); return 2
    (old, fo), (new, fn) = load(a[0], a[1]), load(a[2], a[3]); bad = []
    names = sorted(set(old) | set(new), key=lambda n: -(old.get(n) or new.get(n))['cpu'])
    print('| section | old exit | new exit | old PASS/FAIL | new PASS/FAIL | mutants caught old/new | old wall | new wall | same |')
    print('|---|---|---|---|---|---|---|---|---|')
    for n in names:
        o, w = old.get(n), new.get(n)
        if not o or not w: bad.append(n); print('| %s | %s | %s | | | | | | NO (missing in %s) |' % (n, o and o['exit'], w and w['exit'], 'new' if not w else 'old')); continue
        same = o['exit'] == w['exit'] and o['pass'] == w['pass'] and o['fail'] == w['fail'] and o['caught'] == w['caught']
        if not same: bad.append(n)
        print('| %s | %d | %d | %d/%d | %d/%d | %s | %.0f | %.0f | %s |' % (n, o['exit'], w['exit'], o['pass'], o['fail'], w['pass'], w['fail'],
              '%d/%d' % (len(o['caught']), len(w['caught'])) if n.endswith('_mutants') else '-', o['wall'], w['wall'], 'yes' if same else 'NO'))
    tot = lambda s, k: sum(x[k] for x in s.values())
    print('\nold: %d sections, final %s, section wall sum %.0f s, CPU %.0f s, peak child RSS %.0f MiB' % (len(old), fo, tot(old, 'wall'), tot(old, 'cpu'), max(x['rss'] for x in old.values()) / 1024))
    print('new: %d sections, final %s, section wall sum %.0f s, CPU %.0f s, peak child RSS %.0f MiB' % (len(new), fn, tot(new, 'wall'), tot(new, 'cpu'), max(x['rss'] for x in new.values()) / 1024))
    if fo != fn: bad.append('final word')
    print('compare_runs: %s' % ('SAME (%d sections)' % len(names) if not bad else 'DIFFERENT: ' + ', '.join(bad)))
    return 1 if bad else 0

if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))

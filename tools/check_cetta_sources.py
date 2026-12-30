#!/usr/bin/env python3
"""Check that the CeTTa build compiles the same dcalc core sources as the core build
(t-2026-12-30-mettadinc-ex1-codes-repair, acceptance 6).  The core library is OBJS in src/dcalc/Makefile;
the CeTTa build compiles DCALC_CORE_SRC, set by the upstream/cetta/*.patch series applied in git-am order.
The patches are read, not applied: each patch that changes DCALC_CORE_SRC must remove exactly the line the
series had so far (otherwise git am would not apply it either), and the last line is the CeTTa list.
FAIL when a core source is missing from the CeTTa list (the dc_weakest_codes link error of ops_codes.c on
main 93d068e), when the CeTTa list names a file that is not a core source, or when the chain is broken.
  python3 tools/check_cetta_sources.py [--patches DIR] [--core-makefile FILE]
Runs in well under a second and needs no compiler, so dcalc-run-all runs it first."""
import glob, os, re, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
args = sys.argv[1:]
def opt(name, default):
    return args[args.index(name) + 1] if name in args else default
pdir = opt('--patches', os.path.join(ROOT, 'upstream', 'cetta'))
mk = opt('--core-makefile', os.path.join(ROOT, 'src', 'dcalc', 'Makefile'))
fails = []
with open(mk) as fh: text = fh.read().replace('\\\n', ' ')
m = re.search(r'^OBJS\s*=(.*)$', text, re.M)
core = [o[:-2] + '.c' for o in m.group(1).split()] if m else []
if not core: fails.append('no OBJS line in %s' % mk)
cur = None   # the DCALC_CORE_SRC line after the patches read so far
patches = sorted(glob.glob(os.path.join(pdir, '*.patch')))
if not patches: fails.append('no patches in %s' % pdir)
for p in patches:
    with open(p) as fh: lines = fh.read().split('\n')
    minus = [l[1:] for l in lines if l.startswith('-DCALC_CORE_SRC')]
    plus = [l[1:] for l in lines if l.startswith('+DCALC_CORE_SRC')]
    if not minus and not plus: continue
    if len(plus) != 1 or len(minus) > 1: fails.append('%s: %d added and %d removed DCALC_CORE_SRC lines, expected 1 and at most 1' % (os.path.basename(p), len(plus), len(minus))); continue
    if (minus[0] if minus else None) != cur: fails.append('%s: the removed DCALC_CORE_SRC line is not the one the earlier patches leave' % os.path.basename(p))
    cur = plus[0]
cetta = cur.split('=', 1)[1].split() if cur else []
missing = [c for c in core if c not in cetta]
extra = [c for c in cetta if c not in core]
dup = sorted({c for c in cetta if cetta.count(c) > 1})
print('core build (OBJS in %s): %d sources' % (os.path.relpath(mk, ROOT), len(core)))
print('CeTTa build (DCALC_CORE_SRC after %d patches in %s): %d sources' % (len(patches), os.path.relpath(pdir, ROOT), len(cetta)))
if missing: fails.append('core sources missing from the CeTTa build: %s (add them with a new upstream/cetta patch)' % ' '.join(missing))
if extra: fails.append('CeTTa build names sources the core build does not have: %s' % ' '.join(extra))
if dup: fails.append('CeTTa build names a source twice: %s' % ' '.join(dup))
for f in fails: print('FAIL ' + f)
print('cetta sources check: %s' % ('PASS' if not fails else 'FAIL (%d)' % len(fails)))
sys.exit(1 if fails else 0)

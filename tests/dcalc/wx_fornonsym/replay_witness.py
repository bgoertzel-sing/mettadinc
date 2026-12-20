#!/usr/bin/env python3
"""t-2026-12-19-mettadinc-wx-for-nonsym: independent replay of a symbolic-For witness with Ben's reference
evaluator ls_eval.py (doc05 validation bundle), on concrete exact values (fractions.Fraction).
ls_eval imports cvc5 only to build symbolic terms; cvc5 is not installed here, so a stub module stands in for it.
The stub is never reached on concrete values: every value here is a Fraction, a bool or a symbol, and any
cvc5 call would raise (StubCalled).  This file is not part of dcalc; it reads dcalc's printed witness only."""
import os, re, sys, types
from fractions import Fraction
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
BUNDLE = os.path.join(ROOT, 'docs', 'e0', 'docs', '05_live_memory_part2', 'validation_bundle')
class StubCalled(Exception): pass
def _stub(*a, **k): raise StubCalled('cvc5 reached on a concrete witness')
class _TM:
    def __init__(self): pass
    def mkUninterpretedSort(self, *a): return None
    def mkSetSort(self, *a): return None
    def __getattr__(self, n): return _stub
class _Kind:
    def __getattr__(self, n): return n
cv = types.ModuleType('cvc5'); cv.TermManager = _TM; cv.Kind = _Kind(); cv.Term = type('Term', (), {})
sys.modules.setdefault('cvc5', cv)
sys.path.insert(0, BUNDLE)
import ls_eval   # noqa: E402

def parse_values(line):
    m = re.search(r'\(Witness \(Obligation "([^"]*)"\) \(Values (.*?)\)\) \(Assurance', line)
    if not m: return None, None
    vals = {}
    for k, v in re.findall(r'\("([^"]+)" (\S+?)\)', m.group(2)):
        if v in ('True', 'False'): vals[k] = v == 'True'
        elif re.fullmatch(r'-?\d+(/\d+)?', v): vals[k] = Fraction(v)
        else: vals[k] = v
    return m.group(1), vals

def state(w, mod, mach, vals, nm):
    dm, cn = w.states(mod, mach)
    comps = sorted((int(k.split('.')[1]), v) for k, v in vals.items() if k.startswith(nm + '.'))
    if comps: return tuple(v for _, v in comps), dm, cn
    return vals[nm], dm, cn

def replay(paths, mod, req, line):
    """True when the printed witness refutes the request under ls_eval's concrete evaluation."""
    w = ls_eval.World(paths)
    obl, vals = parse_values(line)
    if obl is None: return False, 'no witness'
    kind, subj = req
    rm, rd = w.find(mod, subj)
    mach, enc = w.field(rd, 'Of')[1], w.fn(rm, w.field(rd, 'Encode')[1])
    x, dm, cn = state(w, rm, mach, vals, 'x')
    if w.member(dm, cn, x) is not True: return False, 'x not in the carrier'
    if kind == 'CheckNow':
        y, _, _ = state(w, rm, mach, vals, 'y')
        if w.member(dm, cn, y) is not True: return False, 'y not in the carrier'
        q = obl.split(' ', 1)[1]
        for (om, label, head, fors, mp) in w.entries(rm, mach, 'Observe'):
            if head == q:
                f = w.fn(om, mp)
                return enc(x) == enc(y) and f(x) != f(y), (enc(x), enc(y), f(x), f(y))
        return False, 'query %s not found' % q
    a = obl.split(' ', 1)[1]
    for ent in w.entries(rm, mach, 'Action'):
        om, label, head, fors, mp = ent
        if head != a: continue
        env = {}
        for v, c in fors:
            if v not in vals: return False, 'parameter %s missing' % v
            if w.member(om, c, vals[v]) is not True: return False, 'parameter %s not in %s' % (v, c)
            env[v] = vals[v]
        T = w.fn(om, mp, env)
        if obl.startswith('closed '): return w.member(dm, cn, T(x)) is not True, ('T(x)', T(x))
        y, _, _ = state(w, rm, mach, vals, 'y')
        if w.member(dm, cn, y) is not True: return False, 'y not in the carrier'
        return enc(x) == enc(y) and enc(T(x)) != enc(T(y)), (enc(x), enc(y), enc(T(x)), enc(T(y)))
    return False, 'action %s not found' % a

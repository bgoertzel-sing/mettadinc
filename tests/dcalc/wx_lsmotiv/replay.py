#!/usr/bin/env python3
"""T-LS-MOTIVATION: independent replay of the Refuted witnesses of the symbolic CheckBlockPartition and
CheckImplementation with Ben's reference evaluator ls_eval.py (doc05 validation bundle) on exact Fractions.
Not part of dcalc: it reads only dcalc's printed witness.  cvc5 is stubbed by step 15's replay_witness.py and
raises if it is ever reached.  replay_run also asks ls_eval's own breadth-first search for a shorter violation."""
import os, re, sys
from fractions import Fraction
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'wx_fornonsym'))
import replay_witness   # noqa: E402  (installs the cvc5 stub and imports ls_eval)
ls_eval = replay_witness.ls_eval

def sexp(t):
    toks = re.findall(r'"(?:[^"\\\\]|\\\\.)*"|[()]|[^\s()]+', t); st = [[]]
    for k in toks:
        if k == '(': st.append([])
        elif k == ')': x = st.pop(); st[-1].append(x)
        else: st[-1].append(k)
    return st[0]
def field(l, k): return next((x for x in l if isinstance(x, list) and x and x[0] == k), None)
def val(x):
    if isinstance(x, list): return tuple(val(y) for y in x[1:])
    if x in ('True', 'False'): return x == 'True'
    return Fraction(x) if re.fullmatch(r'-?\d+(/\d+)?', x) else x
def result(line): return sexp(line.split(' => ', 1)[1])[0]

def blocks(w, pm, d, s):
    return [b[1] for b in w.fields(d, 'Block') if w.ev(pm, b[2][2], {b[2][1][0]: s}, {}) is True]
def reach(w, pm, of):
    cm, cn = w.states(pm, of); body = w.carrier_type(cm, cn)[3]
    rm, rmach = w.find(cm, body[1])[0], body[1]
    return cm, rm, rmach, w.ev(cm, body[2][1], {}, {})

# parameter carriers used in the searched machines, read by hand from their declarations (x = 0 or x = 1; x = 1 or x = 2):
# ls_eval enumerates them with cvc5, which is not installed here
VALUES = {'Bit': (Fraction(0), Fraction(1)), 'Two': (Fraction(1), Fraction(2))}
def replay_run(paths, mod, name, of, budget, line):
    """True when the printed run starts at the start, follows the declared actions, has at most budget actions, ends in
    a state in no single block, and no shorter violating run exists by ls_eval's own search."""
    bad = []; w = ls_eval.World(paths); w.enumerate_carrier = lambda m, c, cap=64: [v for v in VALUES[c] if w.member(m, c, v) is True or bad.append(c)]; pm, d = w.find(mod, name); wit = field(result(line), 'Witness')
    run = field(wit, 'Run'); path = field(run, 'Path')[1:]; states = [val(s) for s in field(run, 'States')[1:]]
    if wit[1][1].strip('"') != 'coverage': return False, 'only coverage violations are replayed here'
    cm, rm, rmach, start = reach(w, pm, of); dm, cn = w.states(rm, rmach)
    if states[0] != start: return False, 'the run does not begin at the start'
    if len(path) != len(states) - 1 or len(path) > budget: return False, 'run length'
    ents = {e[2]: e for e in w.entries(rm, rmach, 'Action')}
    for i, a in enumerate(path):
        h, args = (a[0], [val(x) for x in a[1:]]) if isinstance(a, list) else (a, [])
        om, label, head, fors, mp = ents[h]
        if len(args) != len(fors) or any(w.member(om, c, v) is not True for (_, c), v in zip(fors, args)): return False, 'parameters of %s' % h
        if w.fn(om, mp, {v: x for (v, _), x in zip(fors, args)})(states[i]) != states[i + 1]: return False, 'step %d' % i
        if w.member(dm, cn, states[i + 1]) is not True: return False, 'state %d outside the carrier' % (i + 1)
    if any(len(blocks(w, pm, d, s)) != 1 for s in states[:-1]): return False, 'an earlier state already violates'
    if len(blocks(w, pm, d, states[-1])) == 1: return False, 'the last state is in exactly one block'
    seen, hit = w.bfs(rm, rmach, start, depth=len(path) - 1, visit=lambda t, wd, p, l: wd if len(blocks(w, pm, d, t)) != 1 else None)
    if bad: return False, 'a value in VALUES is not a member of %s' % bad[0]
    if seen is None or hit is not None: return False, 'a shorter violating run exists: %s' % (hit,)
    return True, (len(path), [str(states[-1])])

def replay_rep(paths, mod, name, line):
    """True when the printed Representative is the one the partition declares for the printed block and ls_eval
    evaluates the block's own Body on it to False.  A representative inside its block is rejected here."""
    w = ls_eval.World(paths); pm, d = w.find(mod, name); wit = field(result(line), 'Witness')
    if field(wit, 'Obligation')[1].strip('"') != 'membership': return False, 'not a membership witness'
    nm, rep = field(wit, 'Block')[1], val(field(wit, 'Representative')[1])
    bs = [b for b in w.fields(d, 'Block') if b[1] == nm]
    if len(bs) != 1: return False, 'block %s is not declared exactly once' % nm
    _, _, (_, (x,), body), decl = bs[0]
    if w.ev(pm, decl, {}, {}) != rep: return False, 'the declared representative is %s' % (decl,)
    v = w.ev(pm, body, {x: rep}, {})
    return v is False, 'Body of %s at %s is %s' % (nm, rep, v)

def distance(w, im, nm, p, q): return 1 - w.tolerance(im, nm)(p, q)
def replay_pair(paths, mod, name, L, eta, line):
    """True when the printed pair is audited and its output distance exceeds L * input distance + eta."""
    w = ls_eval.World(paths); im, d = w.find(mod, name)
    vals = {k.strip('"'): val(v) for k, v in field(field(result(line), 'Witness'), 'Values')[1:]}
    xh, x, au = vals['xh'], vals['x'], w.field(d, 'Audit')[1]
    if w.member(im, au, xh) is not True or w.member(im, au, x) is not True: return False, 'outside the audit carrier'
    pr = w.field(d, 'Pairs')
    if pr and w.fn(im, pr[1])((xh, x)) is not True: return False, 'not an audited pair'
    g, f = w.fn(im, w.field(d, 'Actual')[1])(xh), w.fn(im, w.field(d, 'Ideal')[1])(x)
    din, dout = distance(w, im, w.field(d, 'InputDistance')[1], xh, x), distance(w, im, w.field(d, 'OutputDistance')[1], g, f)
    if (g, f, din, dout) != (vals['actual'], vals['ideal'], vals['input-distance'], vals['output-distance']): return False, 'printed values differ'
    return dout > L * din + eta, (str(dout), str(din))

def pair_distance(paths, mod, name, x):
    """The output distance at the pair (x, x)."""
    w = ls_eval.World(paths); im, d = w.find(mod, name)
    return distance(w, im, w.field(d, 'OutputDistance')[1], w.fn(im, w.field(d, 'Actual')[1])(x), w.fn(im, w.field(d, 'Ideal')[1])(x))

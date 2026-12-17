#!/usr/bin/env python3
"""Independent replay of dcalc's DecisionProcess answers (t-2026-12-17-mettadinc-wx-dproc-lawmap, T-DPROC).

Shares no code with src/dcalc.  The processes are read by Ben's reference evaluator metta_eval.py (bundle
docs/e0/docs/03_four_worked_examples/validation_bundles/ex4_market_maker: World.process, carrier, measure,
instance) and every number is recomputed with the bundle's model mm.py (evaluate, optimize, check_optimal,
current_witness, update_witness, check_homomorphism, best_through) and kantorovich.py (exact transport;
the reported behavioral distance table is checked to be the unique fixed point).
Hidden-flow averaging and the reading policy (With) are recomputed here from the same World data.
Usage: replay_dproc.py MODULE_FILE DCALC_OUTPUT  -> exit 0 iff every Checked/Refuted DecisionProcess answer
replays; prints 'replay_dproc: N replayed, M not Checked/Refuted, K failed'."""
import os, re, sys
from fractions import Fraction as F
from itertools import product
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'docs/e0/docs/03_four_worked_examples/validation_bundles/ex4_market_maker'))
from metta_eval import World          # noqa: E402  (Ben's reference evaluator)
import mm                             # noqa: E402  (Ben's reference model)
import types                         # noqa: E402
for _name in ('numpy',):             # kantorovich.py imports numpy for its float path only (the exact transport needs none)
    try: __import__(_name)
    except ImportError: sys.modules[_name] = types.ModuleType(_name)
if 'scipy' not in sys.modules:        # kantorovich.py imports scipy's linprog for its float path only; the exact transport
    try: import scipy.optimize        # noqa: F401  (simplex_min over Fractions) is what this replay uses
    except ImportError:
        _sp = types.ModuleType('scipy'); _so = types.ModuleType('scipy.optimize')
        def _no_linprog(*a, **k): raise RuntimeError('scipy linprog is not used by the exact replay')
        _so.linprog = _no_linprog; _sp.optimize = _so; sys.modules['scipy'] = _sp; sys.modules['scipy.optimize'] = _so
from kantorovich import transport     # noqa: E402  (exact optimal transport over Fractions)

def parse(s):
    toks = re.findall(r'"(?:\\.|[^"\\])*"|[()]|[^\s()"]+', s); pos = [0]
    def rd():
        t = toks[pos[0]]; pos[0] += 1
        if t == '(':
            out = []
            while toks[pos[0]] != ')': out.append(rd())
            pos[0] += 1; return out
        return t
    return rd()
def val(x):   # a dcalc value -> the reference evaluator's value
    if isinstance(x, list):
        if x and x[0] == 'Rat': return F(int(x[1]), int(x[2]))
        if x and x[0] == 'Tuple': return tuple(val(y) for y in x[1:])
        raise ValueError('value %r' % (x,))
    return int(x) if re.fullmatch(r'-?\d+', x) else x
def find(t, head):
    if isinstance(t, list):
        if t and t[0] == head: return t
        for y in t:
            r = find(y, head)
            if r is not None: return r
    return None
def table(t):  # (Head (k v) ..) -> {k: v}
    return {val(e[0]): val(e[1]) for e in t[1:]}
class Fail(Exception): pass
def need(c, msg):
    if not c: raise Fail(msg)

class Rep:
    def __init__(self, path):
        self.W = World(path)
    def decl(self, mod, name):
        try: return self.W.lookup(mod, name)
        except Exception: return (None, None)
    def isproc(self, mod, name):
        return isinstance(name, str) and (self.decl(mod, name)[1] or [None])[0] == 'DecisionProcess'
    def proc(self, mod, name):
        S, A, k, r, g = self.W.process(mod, name)
        return mm.Process(name, S, A, k, lambda x, a: sum(v * m for v, m in r(x, a).items()), g), r
    def measure(self, mod, name): return self.W.measure(self.decl(mod, name)[0], name)
    def instance(self, mod, name): return self.W.instance(mod, name)
    def field(self, d, k): return self.W.field(d, k)

def start(V, mu): return sum(p * V[x] for x, p in mu.items())

def replay(R, mod, req, env):
    st = re.search(r'\(Status (\w+)\)', env).group(1)
    if st not in ('Checked', 'Refuted'): return 'skip'
    E = parse(env); V_ = find(E, 'Value'); h = req[0]
    def opt(k):
        for a in req[2:]:
            if isinstance(a, list) and a[0] == k: return a
    if h in ('OptimizePolicy', 'EvaluatePolicy', 'CheckOptimal') and R.isproc(mod, req[1]):
        P, _ = R.proc(mod, req[1])
        if h == 'CheckOptimal':
            pol = R.instance(mod, opt('Policy')[1]); pol = {x: pol(x) for x in P.states}
            s, w, V = mm.check_optimal(P, pol)
            need(s == st, 'CheckOptimal status %s, reference %s' % (st, s))
            need(table(find(V_, 'Values')) == V, 'CheckOptimal values differ')
            if w:
                W = find(V_, 'Witness')
                got = (val(find(W, 'State')[1]), find(W, 'PolicyAction')[1], val(find(W, 'PolicyAction')[2]), find(W, 'BetterAction')[1], val(find(W, 'BetterAction')[2]))
                need(got == w, 'CheckOptimal witness %r, reference %r' % (got, w))
            return 'ok'
        mu = R.measure(mod, opt('Under')[1]); need(st == 'Checked', 'status %s' % st)
        if h == 'OptimizePolicy' and not opt('Through'):
            pol, V, _ = mm.optimize(P)
            need(val(find(V_, 'Optimum')[1]) == start(V, mu), 'Optimum differs: reference %s' % start(V, mu))
            need(table(find(V_, 'Policy')) == pol, 'policy differs: reference %r' % pol)
            need(table(find(V_, 'Values')) == V, 'values differ')
            return 'ok'
        if h == 'OptimizePolicy':
            _, rd = R.decl(mod, opt('Through')[1]); code = R.instance(mod, R.field(rd, 'Encode')[1])
            codes = list(table(find(V_, 'Policy')).keys())
            need(sorted(map(repr, codes)) == sorted(map(repr, set(code(x) for x in P.states))), 'codes differ')
            cp, v, V = mm.best_through(P, code, codes, mu)
            need(val(find(V_, 'Optimum')[1]) == v, 'Optimum (Through) differs: reference %s' % v)
            got = table(find(V_, 'Policy')); Vg = mm.evaluate(P, {x: got[code(x)] for x in P.states})
            need(start(Vg, mu) == v, 'the reported code policy does not attain the optimum')
            return 'ok'
        if opt('Policy'):
            pol = R.instance(mod, opt('Policy')[1]); V = mm.evaluate(P, {x: pol(x) for x in P.states})
            need(val(find(V_, 'PolicyValue')[1]) == start(V, mu), 'PolicyValue differs: reference %s' % start(V, mu))
            return 'ok'
        return replay_with(R, mod, req, V_, P, mu, opt)
    if h in ('PullbackPolicy', 'CheckAbstractionMap'):
        m2, d = R.decl(mod, req[1])
        if not d or d[0] != 'AbstractionMap' or not R.isproc(mod, R.field(d, 'Source')[1]): return 'skip'
        P1, _ = R.proc(mod, R.field(d, 'Source')[1]); P2, _ = R.proc(mod, R.field(d, 'Target')[1]); hm = R.instance(mod, R.field(d, 'Map')[1])
        s, k = mm.check_homomorphism(P1, P2, hm)
        if h == 'CheckAbstractionMap':
            need(s == st, 'CheckAbstractionMap status %s, reference %s' % (st, s))
            if s == 'Checked': need(find(V_, 'Kind')[1] == k, 'kind %s, reference %s' % (find(V_, 'Kind')[1], k))
            return 'ok'
        need(s == st, 'PullbackPolicy status %s, reference homomorphism %s' % (st, s))
        if s != 'Checked': return 'ok'
        pi = R.instance(mod, opt('Policy')[1]); pi = {z: pi(z) for z in P2.states}
        pulled = {x: pi[hm(x)] for x in P1.states}
        need(table(find(V_, 'Policy')) == pulled, 'pulled-back policy differs')
        VM, VN = mm.evaluate(P1, pulled), mm.evaluate(P2, pi)
        need(table(find(V_, 'Values')) == VM and all(VM[x] == VN[hm(x)] for x in P1.states), 'pulled-back values differ')
        surj = set(map(hm, P1.states)) == set(P2.states); o = mm.check_optimal(P2, pi)[0] == 'Checked'
        need(find(V_, 'OptimalForSource')[1] == ('True' if surj and o else 'Unknown'), 'OptimalForSource differs')
        return 'ok'
    if h in ('InduceExact', 'CheckUpdates', 'MeasureBehavioral'):
        m2, d = R.decl(mod, req[1])
        if not d or d[0] != 'Representation' or not R.isproc(mod, R.field(d, 'Of')[1]): return 'skip'
        P, _ = R.proc(mod, R.field(d, 'Of')[1]); code = R.instance(mod, R.field(d, 'Encode')[1])
        _, md = R.decl(mod, R.field(d, 'Encode')[1]); to = R.field(md, 'To')[1]
        try: codes = [c for c in R.W.carrier(mod, to) if c in set(map(code, P.states))]
        except Exception: codes = []
        for x in P.states:
            if code(x) not in codes: codes.append(code(x))
        if h == 'MeasureBehavioral':
            g = val(opt('Discount')[1]) if opt('Discount') else P.gamma
            d0 = lambda x, y: max(min(F(1), abs(P.reward(x, a) - P.reward(y, a))) for a in P.actions)
            # the reported table is THE pseudometric iff it is a fixed point of d -> max(d0, g max_a W_d) (a g-contraction,
            # g < 1): check every pair with the exact transport of kantorovich.py
            D = {}
            for e in find(find(E, 'Evidence'), 'Distances')[1:]: D[(val(e[1]), val(e[2]))] = D[(val(e[2]), val(e[1]))] = val(e[3])
            need(len(D) == len(P.states) * (len(P.states) - 1), 'the distance table does not cover every pair')
            dist = lambda u, v: F(0) if u == v else D[(u, v)]
            for (x, y), dv in D.items():
                t = max([d0(x, y)] + [g * transport(P.kernel(x, a), P.kernel(y, a), dist)[0] for a in P.actions])
                need(t == dv, 'distance of %r %r is not a fixed point: %s vs %s' % (x, y, dv, t))
            pr = [(x, y) for i, x in enumerate(P.states) for y in P.states[i + 1:] if code(x) == code(y)]
            dfc = max([D[p] for p in pr] or [F(0)])
            need(val(find(V_, 'BehavioralDefect')[1]) == dfc, 'BehavioralDefect differs: reference %s' % dfc)
            return 'ok'
        cw = mm.current_witness(P, code) if h == 'InduceExact' else None
        uw = None if cw else mm.update_witness(P, code, codes)
        want = 'Refuted' if (cw or uw) else 'Checked'
        need(st == want, '%s status %s, reference %s' % (h, st, want))
        W = find(V_, 'Witness')
        if cw: need((val(find(W, 'Pair')[1]), val(find(W, 'Pair')[2]), find(W, 'Query')[1][1], val(find(W, 'Values')[1]), val(find(W, 'Values')[2])) == cw, 'current witness differs: reference %r' % (cw,))
        if uw: need((val(find(W, 'Pair')[1]), val(find(W, 'Pair')[2]), find(W, 'Action')[1], val(find(W, 'Code')[1]), val(find(W, 'Masses')[1]), val(find(W, 'Masses')[2])) == uw, 'update witness differs: reference %r' % (uw,))
        if want == 'Checked' and h == 'InduceExact': need(int(find(V_, 'Classes')[1]) == len(codes), 'class count differs')
        return 'ok'
    if h == 'CheckEqual':
        sides = []
        for s_ in req[1:3]:
            if isinstance(s_, list) and s_[0] == 'AverageModel' and R.isproc(mod, s_[1]): sides.append(average(R, mod, s_))
            elif isinstance(s_, str) and R.isproc(mod, s_): P, rl = R.proc(mod, s_); sides.append((P.states, P.actions, P.kernel, rl))
            else: return 'skip'
        (S1, A1, k1, r1), (S2, A2, k2, r2) = sides
        means = bool(opt('Compare')) and opt('Compare')[1] == 'Means'
        wit = None
        for x in S1:
            for a in A1:
                if wit: break
                for y in S1:
                    if k1(x, a).get(y, F(0)) != k2(x, a).get(y, F(0)): wit = ('row', x, a, y); break
                if wit: break
                l1, l2 = r1(x, a), r2(x, a)
                if means:
                    if sum(v * m for v, m in l1.items()) != sum(v * m for v, m in l2.items()): wit = ('mean', x, a)
                    continue
                for v in sorted(set(l1) | set(l2)):
                    if l1.get(v, F(0)) != l2.get(v, F(0)): wit = ('law', x, a, v, l1.get(v, F(0)), l2.get(v, F(0))); break
        need(st == ('Refuted' if wit else 'Checked'), 'CheckEqual status %s, reference %r' % (st, wit))
        if wit and wit[0] == 'law':
            W = find(V_, 'Witness')
            need((val(find(W, 'State')[1]), find(W, 'Action')[1], val(find(W, 'RewardValue')[1]), val(find(W, 'Masses')[1]), val(find(W, 'Masses')[2])) == wit[1:], 'CheckEqual witness differs: reference %r' % (wit,))
        return 'ok'
    return 'skip'

def average(R, mod, s_):
    """(AverageModel P (Through R) (Under H)): the process on the codes, rewards/rows/reward laws averaged over each
    fiber with the weights H of the hidden component; fresh hidden part required."""
    o = {a[0]: a for a in s_[2:] if isinstance(a, list)}
    P, rl = R.proc(mod, s_[1]); _, rd = R.decl(mod, o['Through'][1]); code = R.instance(mod, R.field(rd, 'Encode')[1])
    H = R.measure(mod, o['Under'][1])
    hid = lambda x: next(c for c in x if c in H)
    w = {x: H[hid(x)] for x in P.states}
    codes = []
    for x in P.states:
        if code(x) not in codes: codes.append(code(x))
    for x in P.states:
        for a in P.actions:
            row = P.kernel(x, a); pc = {}
            for y, p in row.items(): pc[code(y)] = pc.get(code(y), F(0)) + p
            need(all(row.get(y, F(0)) == pc.get(code(y), F(0)) * w[y] for y in P.states), 'AverageModel: hidden part not fresh')
    def k(c, a):
        out = {}
        for x in P.states:
            if code(x) == c:
                for y, p in P.kernel(x, a).items(): out[code(y)] = out.get(code(y), F(0)) + w[x] * p
        return {y: p for y, p in out.items() if p}
    def r(c, a):
        out = {}
        for x in P.states:
            if code(x) == c:
                for v, m in rl(x, a).items(): out[v] = out.get(v, F(0)) + w[x] * m
        return {v: m for v, m in out.items() if m}
    return codes, P.actions, k, r

def replay_with(R, mod, req, V_, P, mu, opt):
    """EvaluatePolicy (With O) (Through R): the reported reading policy's true value on the hidden states equals NetValue,
    and no single (code, reading) context gains by another action (the policy-iteration optimality condition)."""
    o = {a[0]: a for a in req[2:] if isinstance(a, list)}
    _, om = R.decl(mod, o['With'][1]); ch = R.field(om, 'Channel')[1]; cost = R.W.ev(mod, R.field(om, 'Cost')[1], {}, {})
    rows = R.W.kernel_rows(mod, ch)
    _, rd = R.decl(mod, o['Through'][1]); code = R.instance(mod, R.field(rd, 'Encode')[1])
    hid = lambda x: next(c for c in x if c in rows)
    pol = table(find(V_, 'Policy'))
    S = P.states; n = len(S); idx = {x: i for i, x in enumerate(S)}
    A = [[F(int(i == j)) for j in range(n)] for i in range(n)]; b = [-cost] * n
    for x in S:
        for r_, pr in rows[hid(x)].items():
            if not pr: continue
            a = pol[(code(x), r_)]; b[idx[x]] += pr * P.reward(x, a)
            for y, p in P.kernel(x, a).items(): A[idx[x]][idx[y]] -= P.gamma * pr * p
    v = mm.solve(A, b); V = {x: v[idx[x]] for x in S}
    need(val(find(V_, 'NetValue')[1]) == start(V, mu), 'NetValue differs: reference %s' % start(V, mu))
    # posterior weights: the fresh hidden law read from the start law (fresh: the same in every fiber)
    pi = {}
    for x, p in mu.items():
        tot = sum(q for y, q in mu.items() if code(y) == code(x))
        if tot: pi[hid(x)] = p / tot
    for c in set(map(code, S)):
        for r_ in {r for h in rows for r in rows[h]}:
            def Q(a): return sum(pi.get(hid(x), F(0)) * rows[hid(x)].get(r_, F(0)) * mm.qval(P, V, x, a) for x in S if code(x) == c)
            need(all(Q(a) <= Q(pol[(c, r_)]) for a in P.actions), 'reading policy not optimal at context %r %r' % (c, r_))
    return 'ok'

def main(path, output):
    R = Rep(path); n_ok = n_skip = n_bad = 0
    for line in open(output):
        if ' => ' not in line: continue
        head, env = line.rstrip('\n').split(' => ', 1); mod, rq = head.split(' ', 1); req = parse(rq)
        if not isinstance(req, list):   # a Derive name: replay its request
            _, dd = R.decl(mod, req); req = dd[2] if dd and dd[0] == 'Derive' else [req]
        try:
            r = replay(R, mod, req, env)
            if r == 'ok': n_ok += 1
            else: n_skip += 1
        except Exception as ex:   # noqa: BLE001  every failure of the replay is a failed answer
            n_bad += 1; print('REPLAY FAIL %s %s: %s' % (mod, rq[:80], ex))
    print('replay_dproc: %d replayed, %d not Checked/Refuted, %d failed' % (n_ok, n_skip, n_bad))
    return 1 if n_bad else 0

if __name__ == '__main__':
    sys.exit(main(sys.argv[1], sys.argv[2]))

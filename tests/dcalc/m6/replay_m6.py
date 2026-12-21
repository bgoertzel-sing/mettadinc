#!/usr/bin/env python3
"""Independent replay of M6 Contracts answers (t-2026-11-13-mettadinc-m6).

usage: replay_m6.py fixture.metta dcalc.out
Own s-expression reader and own rational evaluator (no dcalc code).  Every Checked/Refuted
CheckImplementation or ThenContracts row that claims (Replayed True) is recomputed from the
fixture: the affine bound E(f-hat(xh), f(x)) <= L*D(xh, x) + eta over every ordered audited pair
(spec section 9, OneMinusAbsoluteDifference distances = |a - b|), and Proposition 9.1 for
compositions.  Exit 0 iff every such row is ACCEPTed."""
import sys
from fractions import Fraction as Q

def toks(t):
    i, n = 0, len(t)
    while i < n:
        c = t[i]
        if c.isspace(): i += 1
        elif c == ';':
            while i < n and t[i] != '\n': i += 1
        elif c in '()': yield c; i += 1
        elif c == '"':
            j = i + 1
            while j < n and t[j] != '"': j += 2 if t[j] == '\\' else 1
            yield t[i:j + 1]; i = j + 1
        else:
            j = i
            while j < n and not t[j].isspace() and t[j] not in '()"': j += 1
            yield t[i:j]; i = j
def read_all(text):
    st = [[]]
    for k in toks(text):
        if k == '(': st.append([])
        elif k == ')': x = st.pop(); st[-1].append(x)
        else: st[-1].append(k)
    return st[0]
def head(t): return t[0] if isinstance(t, list) and t and isinstance(t[0], str) else None
def field(t, h):
    for x in (t[1:] if isinstance(t, list) else []):
        if head(x) == h: return x
    return None
def val(x):
    """own value reading: integers and (Rat p q) -> Fraction, (Tuple ...) -> tuple, other symbols -> str"""
    if isinstance(x, str):
        try: return Q(int(x))
        except ValueError: return x
    if head(x) == 'Rat' and len(x) == 3: return Q(int(x[1]), int(x[2]))
    if head(x) == 'Tuple': return tuple(val(e) for e in x[1:])
    raise ValueError('not a value: %r' % (x,))
rat = val
# FiniteSets packet symbols as receipt sets (spec Example 4.3): Empty {}, UOnly {u}, VOnly {v}, Both {u, v}
RSET = {'Empty': frozenset(), 'UOnly': frozenset('u'), 'VOnly': frozenset('v'), 'Both': frozenset('uv')}
RSYM = {v: k for k, v in RSET.items()}

WX_DKINDS = ('Carrier', 'Map', 'Tolerance', 'MethodSystem', 'Transfer', 'Derive')
def wx_syms(x):
    if isinstance(x, str): yield x
    elif isinstance(x, list):
        for y in x: yield from wx_syms(y)
def wx_import_closure(hname, home, names, form):
    # WX-TRANSFER D4, written independently of api.c: Only names, plus the home closure of Only-named MethodSystem/Transfer/Derive;
    # a closure dependency (not in Only) that the importer declares differently is renamed <Home>__<name>, an identical one is reused
    # only when nothing it mentions is renamed (deep closure equality, review 1 F1).
    hd = {e[1]: e for e in home if head(e) in WX_DKINDS}
    own = {e[1]: e for e in form[2:] if isinstance(e, list) and len(e) > 1 and isinstance(e[1], str) and head(e) in WX_DKINDS}
    need = set(); todo = []
    for n in names:   # WX-TRANSFER-2: every Only name seeds the closure (Grid needs Coord); an Only Map not through its (To C)
        if n in hd:
            need.add(n); todo += [x for f in hd[n][2:] if not (head(hd[n]) == 'Map' and head(f) == 'To') for x in wx_syms(f) if x in hd]
    while todo:
        n = todo.pop()
        if n in need: continue
        need.add(n); todo += [x for x in wx_syms(hd[n][2:]) if x in hd and x not in need]
    ren = {n: '%s__%s' % (hname, n) for n in need - names if n in own and own[n] != hd[n]}
    # review 1 F1: an identical importer declaration is reused only if no home name it mentions is renamed (grow to a fixpoint)
    grew = True
    while grew:
        grew = False
        for n in sorted(need - names - set(ren)):
            if n in own and any(x in ren for x in wx_syms(hd[n][2:])):
                ren[n] = '%s__%s' % (hname, n); grew = True
    def rn(x): return ren.get(x, x) if isinstance(x, str) else [rn(y) for y in x] if isinstance(x, list) else x
    return [rn(e) for e in home if e[1] in names or (e[1] in need and (e[1] not in own or e[1] in ren))]

class Mod:
    def __init__(self, form, forms):
        self.name = form[1]; self.cdecl = {}; self.maps = {}; self.impl = {}; self.derive = {}; self.tol = {}
        decls = []
        # WX-TRANSFER-2 Do3: an Only-imported name the module also declares makes the module invalid (no verdict replays)
        own = {e[1] for e in form[2:] if isinstance(e, list) and len(e) > 1 and isinstance(e[1], str) and head(e) in WX_DKINDS}
        self.dup = sorted(n for d in form[2:] if head(d) == 'Import' and field(d, 'Only') for n in field(d, 'Only')[1:] if n in own)
        for d in form[2:]:
            only = field(d, 'Only') if head(d) == 'Import' else None
            if only and d[1] in forms and d[1] != form[1]:
                names = set(only[1:])
                home = [e for e in forms[d[1]][2:] if isinstance(e, list) and len(e) > 1 and isinstance(e[1], str) and head(e) != 'Import']
                decls += wx_import_closure(d[1], home, names, form)   # WX-TRANSFER D4
            else: decls.append(d)
        self.raw = {(head(d), d[1]): d for d in decls if isinstance(d, list) and len(d) > 1 and isinstance(d[1], str)}
        for d in decls:
            h = head(d)
            if h == 'Carrier': self.cdecl[d[1]] = d[3]
            elif h == 'Map' and len(d) == 5:
                if head(d[4]) == 'Body': self.maps[d[1]] = (field(d, 'From')[1], 'body', d[4][1][0], d[4][2])
                elif head(d[4]) in ('Cases', 'Table'):
                    try:
                        if any(s.startswith('$') for c in d[4][1:] for s in wx_syms(c)): raise ValueError('pattern rows')
                        self.maps[d[1]] = (field(d, 'From')[1], 'cases', {val(c[0]): val(c[1]) for c in d[4][1:]}, None)   # Table rows are (key value) like Cases
                    except ValueError: self.maps[d[1]] = (field(d, 'From')[1], 'rows', [(c[0], c[1]) for c in d[4][1:]], None)   # WX-TRANSFER-2: pattern rows
            elif h == 'Implementation': self.impl[d[1]] = {k: field(d, k)[1] for k in ('Ideal', 'Actual', 'Audit', 'InputDistance', 'OutputDistance')}
            elif h == 'Derive': self.derive[d[1]] = d[2]
            elif h == 'Tolerance': self.tol[d[1]] = head(d[3])
    def dom(self, c):
        k = repr(c); memo = self.__dict__.setdefault('_dom', {})
        if k not in memo: memo[k] = self.dom1(c)
        return memo[k]
    def dom1(self, c):
        if isinstance(c, str):
            b = self.cdecl[c]
            if head(b) == 'Enum': return [val(e) for e in b[1:]]
            if head(b) == 'Product': return self.prod(b[1:])
            if head(b) == 'Subset' and len(b) == 3: return [x for x in self.dom(b[1]) if self.app(b[2], x) == 'True']   # WX-TRANSFER-2
            raise ValueError('carrier %s not replayable' % c)
        if head(c) == 'Product': return self.prod(c[1:])
        raise ValueError('carrier %r not replayable' % (c,))
    def prod(self, fs):   # last factor fastest
        out = [()]
        for f in fs: out = [p + (y,) for p in out for y in self.dom(f)]
        return out
    # WX-TRANSFER-2: own reading of the Crisp map fragment ex3 uses: Cases rows with $-patterns, If (lazy), Eq, Lt, Le,
    # Not, And, Or, Tuple, Sub, map calls; values: Fraction, tuple, symbol str ('True'/'False' for Bool)
    def match(self, p, v, env):
        if isinstance(p, str) and p.startswith('$'): env[p] = v; return True
        if head(p) == 'Tuple': return isinstance(v, tuple) and len(v) == len(p) - 1 and all(self.match(q, w, env) for q, w in zip(p[1:], v))
        return val(p) == v
    def ev2(self, b, env):
        if isinstance(b, str): return env[b] if b.startswith('$') else val(b)
        op = head(b)
        if op == 'Rat': return val(b)
        if op == 'Tuple': return tuple(self.ev2(e, env) for e in b[1:])
        if op == 'If' and len(b) == 4: c = self.ev2(b[1], env); return self.ev2(b[2] if c == 'True' else b[3], env) if c in ('True', 'False') else self.bad('If on %r' % (c,))
        if op == 'Not': return {'True': 'False', 'False': 'True'}[self.ev2(b[1], env)]
        if op in ('And', 'Or'): xs = [self.ev2(e, env) for e in b[1:]]; return 'True' if (all if op == 'And' else any)(x == 'True' for x in xs) else 'False'
        if op in ('Eq', 'Lt', 'Le') and len(b) == 3:
            x, y = self.ev2(b[1], env), self.ev2(b[2], env)
            return 'True' if (x == y if op == 'Eq' else x < y if op == 'Lt' else x <= y) else 'False'
        if op in ('Add', 'Sub', 'Mul') and len(b) == 3:
            x, y = self.ev2(b[1], env), self.ev2(b[2], env)
            return x + y if op == 'Add' else x - y if op == 'Sub' else x * y
        if op == 'GetTuple' and len(b) == 3: return self.ev2(b[1], env)[int(b[2])]
        if op in self.maps and len(b) == 2: return self.app(op, self.ev2(b[1], env))
        self.bad('operator %r' % (op,))
    def bad(self, m): raise ValueError(m)
    def ev(self, b, var, v):
        if b == var: return v
        if isinstance(b, str) or head(b) == 'Rat': return val(b)
        op = head(b)
        if op in ('Add', 'Sub', 'Mul', 'Div') and len(b) == 3:
            x, y = self.ev(b[1], var, v), self.ev(b[2], var, v)
            if not (isinstance(x, Q) and isinstance(y, Q)): raise ValueError('%s on non-rationals' % op)
            return x + y if op == 'Add' else x - y if op == 'Sub' else x * y if op == 'Mul' else x / y
        if op == 'GetTuple' and len(b) == 3: return self.ev(b[1], var, v)[int(b[2])]
        if op == 'ReceiptUnion' and len(b) == 3: return RSYM[RSET[self.ev(b[1], var, v)] | RSET[self.ev(b[2], var, v)]]
        if op in self.maps and len(b) == 2: return self.app(op, self.ev(b[1], var, v))
        raise ValueError('Body operator %r' % (op,))
    def app(self, f, v):
        frm, kind, a, body = self.maps[f]
        if v not in self.dom(frm): raise ValueError('%s applied outside its From carrier' % f)
        if kind == 'rows':   # WX-TRANSFER-2
            for p, e in a:
                env = {}
                if self.match(p, v, env): return self.ev2(e, env)
            raise ValueError('%s has no row for %r' % (f, v))
        if kind == 'body':
            try: return self.ev(body, a, v)
            except (ValueError, TypeError, KeyError): return self.ev2(body, {a: v})   # WX-TRANSFER-2: the Crisp fragment
        return a[v]
    def dist(self, t, a, b):
        k = self.tol.get(t)
        if k == 'Trivial': return Q(0)
        if k == 'Discrete': return Q(0) if a == b else Q(1)
        if k == 'OneMinusAbsoluteDifference' and isinstance(a, Q) and isinstance(b, Q): return min(Q(1), abs(a - b))  # spec l.686-694: d = 1 - max(0, 1-|p-q|) = min(1, |p-q|) (D4)
        raise ValueError('distance %s not replayable' % t)
    def worst(self, name, L, eta):
        """(holds, first violating (xh, x, gap, bound) or None)"""
        I = self.impl[name]; X = self.dom(I['Audit'])
        for a in X:
            for b in X:
                gap = self.dist(I['OutputDistance'], self.app(I['Actual'], a), self.app(I['Ideal'], b)); bound = L * self.dist(I['InputDistance'], a, b) + eta
                if gap > bound: return False, (a, b, gap, bound)
        return True, None

def need(c, msg):
    if not c: raise AssertionError(msg)

# ---- M6 Hives (crisp kernel hives), own semantics ----
HIVE_OPS = ('CheckKernelCoherence', 'Holonomy', 'ConsensusCost', 'LeastCoherentRefinement')
def hive(M, name):
    if isinstance(name, list):
        need(head(name) == 'Output' and name[2] == 'Hive' and head(M.derive[name[1]]) == 'KernelOf', 'not a derived kernel hive')
        memo = M.__dict__.setdefault('_kmemo', {}); k = repr(M.derive[name[1]])   # wx-ex3-graded speed fix: one derived kernel per module
        if k not in memo: memo[k] = kernel_of(M, M.derive[name[1]])
        return memo[k]
    d = M.raw[('KernelHive', name)]; mem = [x for x in d[2:] if head(x) == 'Member']; names = [x[1] for x in mem]
    W = field(d, 'Weights'); w = {e[0]: val(e[1]) for e in W[1:]} if W else {n: Q(1, len(mem)) for n in names}
    need(set(w) == set(names) and sum(w.values()) == 1, 'member weights')
    car, nodes, wt, H = {}, [], {}, {}
    for x in mem:
        nm, c, t, ms = x[1:5]; tk = head(M.raw[('Tolerance', t)][3])
        need(head(M.raw[('Measure', ms)][3]) == 'Uniform', 'measure %s not replayable' % ms)
        need(tk in ('Discrete', 'Trivial'), 'member tolerance %s not replayable' % t)
        car[nm] = M.dom(c)
        for v in car[nm]: nodes.append((nm, v)); wt[(nm, v)] = w[nm] / len(car[nm])
        for a in car[nm]:
            for b in car[nm]: H[((nm, a), (nm, b))] = Q(1) if a == b or tk == 'Trivial' else Q(0)
    for x in d[2:]:
        if head(x) == 'Correspondence' and x[4] == 'Measured':
            for e in field(M.raw[('CrossKernel', x[3])], 'Entries')[1:]:
                a, b, v = val(e[0]), val(e[1]), val(e[2]); H[((x[1], a), (x[2], b))] = H[((x[2], b), (x[1], a))] = v
    need(all((a, b) in H for a in nodes for b in nodes), 'kernel not fully measured')
    return names, car, nodes, wt, H
def holo(car, H, cyc):
    s = u = cyc[0]; R = {(a, b): a == b for a in car[s] for b in car[s]}
    for v in cyc[1:] + [s]:
        R = {(a, c): any(R[(a, b)] and H[((u, b), (v, c))] == 1 for b in car[u]) for a in car[s] for c in car[v]}; u = v
    return R
def trans_bad(nodes, H):
    """[] if H(a,c) >= H(a,b) + H(b,c) - 1 for every triple, else [first failing (a, b, c)]; exact (common denominator)"""
    D = 1
    for v in H.values(): q = Q(v); D = D * q.denominator // __import__('math').gcd(D, q.denominator)
    R = [[int(Q(H[(a, c)]) * D) for c in nodes] for a in nodes]
    for ia, a in enumerate(nodes):
        ra = R[ia]
        for ib, b in enumerate(nodes):
            hab = ra[ib] - D; rb = R[ib]
            if any(x < hab + y for x, y in zip(ra, rb)):
                ic = next(ic for ic in range(len(nodes)) if ra[ic] < hab + rb[ic]); return [(a, b, nodes[ic])]
    return []
def kern_ok(K, R): return {(val(e[0]), val(e[1])): val(e[2]) == 1 for e in field(K, 'Entries')[1:]} == R
def node(n): need(head(n) == 'Node', 'not a Node'); return (n[1], val(n[2]))
def replay_hive(M, req, res, st):
    h = head(req); names, car, nodes, wt, H = hive(M, req[1]); ev = field(res, 'Evidence')
    if h != 'CheckKernelCoherence': need(st == 'Checked', '%s replays Checked rows only' % h)
    if h == 'CheckKernelCoherence':
        bad = trans_bad(nodes, H)   # wx-ex3-graded speed fix: same test H(a,c) < H(a,b) + H(b,c) - 1, exact integers, first witness only
        if st == 'Checked': need(not bad, 'Checked but %s is not transitive' % (bad[:1],)); return 'transitive over %d triples' % len(nodes) ** 3
        need(bad, 'Refuted but the kernel is transitive'); a, b, c = map(node, field(field(ev, 'Witness'), 'Triple')[1:4])
        need(H[(a, c)] < H[(a, b)] + H[(b, c)] - 1, 'witness triple is transitive')
        hk = field(ev, 'Holonomy')
        if hk: need(kern_ok(field(hk, 'Kernel'), holo(car, H, names)), 'evidence holonomy differs')
        return 'intransitive triple replayed'
    if h == 'Holonomy':
        need(st == 'Checked', 'Holonomy replays Checked rows only')
        need(kern_ok(field(field(res, 'Value'), 'Kernel'), holo(car, H, list(req[2][1:]))), 'holonomy kernel differs'); return 'holonomy recomposed'
    if h == 'ConsensusCost':
        C = {k: v == 1 for k, v in H.items()}
        for k in nodes:
            for a in nodes:
                if C[(a, k)]:
                    for b in nodes:
                        if C[(k, b)]: C[(a, b)] = True
        cost = sum(wt[a] * wt[b] for a in nodes for b in nodes if C[(a, b)] and H[(a, b)] == 0)
        need(rat(field(res, 'Value')[1]) == cost, 'closure cost is %s' % cost); return 'closure cost recomputed'
    if h == 'LeastCoherentRefinement':
        cert = field(ev, 'Certificate'); X = {(a, b): Q(1 if a == b else 0) for a in nodes for b in nodes}
        for p in field(cert, 'Kept')[1:]: a, b = node(p[1]), node(p[2]); X[(a, b)] = X[(b, a)] = rat(p[3])
        need(all(0 <= X[k] <= H[k] for k in X), 'kept pair outside [0, H]')
        need(all(X[(a, c)] >= X[(a, b)] + X[(b, c)] - 1 for a in nodes for b in nodes for c in nodes), 'refinement not transitive')
        E = [(a, b) for i, a in enumerate(nodes) for b in nodes[i + 1:] if H[(a, b)] == 1]
        cov = {frozenset(e): Q(0) for e in E}; Dv = Q(0)
        for t in field(cert, 'Dual')[1:]:
            y = rat(t[-1]); need(y >= 0, 'negative dual'); Dv += y
            if head(t) == 'Edge': ks = [frozenset((node(t[1]), node(t[2])))]
            else:
                a, b, c = node(t[1]), node(t[2]), node(t[3]); need(H[(a, c)] == 0, 'dual triple closes on an identified pair'); ks = [frozenset((a, b)), frozenset((b, c))]
            for k in ks:
                if k in cov: cov[k] += y
        need(all(cov[frozenset((a, b))] >= wt[a] * wt[b] for a, b in E), 'dual infeasible')
        P = sum(wt[a] * wt[b] * X[(a, b)] for a, b in E); T = sum(wt[a] * wt[b] for a, b in E)
        need(P == Dv, 'primal %s != dual %s' % (P, Dv)); need(rat(field(cert, 'PrimalValue')[1]) == P and rat(field(cert, 'DualValue')[1]) == Dv, 'certificate values differ')
        need(rat(field(res, 'Value')[1]) == 2 * (T - P), 'cost is not 2(EdgeMass - kept)'); return 'optimality certificate replayed (primal = dual)'
    raise AssertionError('no hive rule for %s' % h)

# ---- M6 Transfers (spec 10.2/10.4), own semantics ----
TRANSFER_OPS = ('CheckTransfer', 'CheckValuePullback', 'LibraryGap', 'ComposeTransfers', 'CheckTransferHive', 'KernelOf', 'FindTransfers', 'TransportSkill')   # WX-FINDTRANSFERS: the last two
class LMap(dict):   # WX-TRANSFER-2: a map read as a table, evaluated on demand (pattern rows, Body maps)
    def __init__(self, M, name): super().__init__(); self.M, self.name = M, name
    def __missing__(self, k): v = self.M.app(self.name, k); self[k] = v; return v
def cases(M, name):
    mp = M.maps[name]
    if mp[1] == 'cases': return mp[2]
    return LMap(M, name)
def msys(M, name):
    d = M.raw[('MethodSystem', name)]
    return dict(d=d, X=M.dom(field(d, 'States')[1]), A=M.dom(field(d, 'Methods')[1]), r=cases(M, field(d, 'Response')[1]))
def tload(M, name):
    d = M.raw[('Transfer', name)]
    return dict(name=name, a=msys(M, field(d, 'Source')[1]), b=msys(M, field(d, 'Target')[1]), an=field(d, 'Source')[1], bn=field(d, 'Target')[1],
                phi=cases(M, field(d, 'StatePullback')[1]), iota=cases(M, field(d, 'MethodPushforward')[1]))
def tdist(met, u, v): return (Q(0) if u == v else Q(1)) if met == 'RewardLawTV' else abs(u - v)
def tcheck(M, T, met):
    """(observer failure or None, defect, worst (b, a))"""
    A, B = T['a'], T['b']
    for o in B['d'][2:]:
        if head(o) != 'Observe': continue
        oa = [x for x in A['d'][2:] if head(x) == 'Observe' and x[1] == o[1]]; need(oa, 'observer %s missing on source' % o[1])
        fb, fa = cases(M, o[2]), cases(M, oa[0][2])
        for b in B['X']:
            if fa[T['phi'][b]] != fb[b]: return (o[1], b), None, None
    best, w = Q(0), None
    for b in B['X']:
        for a in A['A']:
            d = tdist(met, A['r'][(T['phi'][b], a)], B['r'][(b, T['iota'][a])])
            if d > best: best, w = d, (b, a)
    return None, best, w
def metric(req):
    ms = [o[1] for o in req[2:] if head(o) == 'Metric']; return ms[-1] if ms else 'RewardLawTV'
def within(req):   # WX-TRANSFER: (Within d) bound, default 0 (spec l.4731)
    ws = [o for o in req[2:] if head(o) == 'Within']; need(len(ws) <= 1, 'more than one Within'); return Q(val(ws[0][1])) if ws else Q(0)
def gauge(M, th, nm, S):
    gens = []
    for x in th[2:]:
        if head(x) == 'Gauge' and x[1] == nm:
          for syn in x[2:]:   # WX-TRANSFER-2: (Gauge Member Symmetry ...)
            sy = M.raw[('Symmetry', syn)]; need(field(sy, 'Of')[1] == nm, 'symmetry of another system')
            s, a = cases(M, field(sy, 'States')[1]), cases(M, field(sy, 'Methods')[1])
            if not all(S['r'][(s[x_], a[m])] == S['r'][(x_, m)] for x_ in S['X'] for m in S['A']): return None
            gens.append((s, a))
    G = {(tuple(S['X']), tuple(S['A']))}; grow = True
    while grow:
        grow = False
        for gs, ga in list(G):
            for s, a in gens:
                p = (tuple(s[dict(zip(S['X'], gs))[x_]] for x_ in S['X']), tuple(a[dict(zip(S['A'], ga))[m]] for m in S['A']))
                if p not in G: G.add(p); grow = True
    return [(dict(zip(S['X'], gs)), dict(zip(S['A'], ga))) for gs, ga in G]
def gauge_from(M, th, mem, S):
    """wx-ex3-graded (doc03 l.1931-1936, registry GaugeFrom): the gauge declared at one member, carried along every declared
    edge by conjugation (methods iota g iota^-1, states phi^-1 g phi), forward or backward from members already reached;
    None if a member is not reached, an edge map is not a bijection, or the transport around a declared cycle does not
    return the declared group.  Written separately from the engine's th_gfrom."""
    gfs = [x for x in th[2:] if head(x) == 'GaugeFrom']; need(len(gfs) == 1, 'one GaugeFrom')
    base = gfs[0][1]
    G = {base: gauge(M, ['TransferHive', th[1], ['Gauge'] + list(gfs[0][1:])], base, S[base])}
    if G[base] is None: return None
    E = [tload(M, x[1]) for x in th[2:] if head(x) == 'Edge']
    for T in E:   # edge maps may be lazy (LMap): tabulate them on the target states / source methods first
        T['phi'] = {y: T['phi'][y] for y in S[T['bn']]['X']}; T['iota'] = {m: T['iota'][m] for m in S[T['an']]['A']}
    for T in E:
        if sorted(T['phi'].values(), key=repr) != sorted(S[T['an']]['X'], key=repr) or sorted(T['iota'].values(), key=repr) != sorted(S[T['bn']]['A'], key=repr): return None
    def fwd(T, g):
        s, a = g; pinv = {v: k for k, v in T['phi'].items()}
        return ({y: pinv[s[T['phi'][y]]] for y in T['phi']}, {T['iota'][m]: T['iota'][a[m]] for m in a})
    def bwd(T, g):
        s, a = g; pinv = {v: k for k, v in T['phi'].items()}; iinv = {v: k for k, v in T['iota'].items()}
        return ({x: T['phi'][s[pinv[x]]] for x in pinv}, {m: iinv[a[T['iota'][m]]] for m in T['iota']})
    grow = True
    while grow:
        grow = False
        for T in E:
            if T['an'] in G and T['bn'] not in G: G[T['bn']] = [fwd(T, g) for g in G[T['an']]]; grow = True
            elif T['bn'] in G and T['an'] not in G: G[T['an']] = [bwd(T, g) for g in G[T['bn']]]; grow = True
    if any(n not in G for n in mem): return None
    for x in th[2:]:
        if head(x) != 'Cycle': continue
        cyc = x[1:]; cur = G[cyc[0]]
        for j in range(len(cyc)):
            T = next(T for T in E if T['an'] == cyc[j] and T['bn'] == cyc[(j + 1) % len(cyc)]); cur = [fwd(T, g) for g in cur]
        if any(g not in G[cyc[0]] for g in cur): return None
    return G
def thive(M, name):
    """own verdict for a transfer hive: (coherent, {cycle tuple: (state map, method map)})"""
    th = M.raw[('TransferHive', name)]; mem = [x[1] for x in th[2:] if head(x) == 'Member']; S = {n: msys(M, n) for n in mem}
    G = {n: gauge(M, th, n, S[n]) for n in mem}
    if any(head(x) == 'GaugeFrom' for x in th[2:]): G = gauge_from(M, th, mem, S)   # wx-ex3-graded
    if G is None or any(g is None for g in G.values()): return False, {}
    E = [tload(M, x[1]) for x in th[2:] if head(x) == 'Edge']
    for T in E:
        need(T['an'] in S and T['bn'] in S, 'edge joins a non-member')
        if tcheck(M, T, 'RewardLawTV')[1] != 0: return False, {}
        GA, GB = G[T['an']], G[T['bn']]
        inter = lambda ga, gb: all(  # Def 10.2: method parts only
            T['iota'][ga[1][a]] == gb[1][T['iota'][a]] for a in S[T['an']]['A'])
        if not all(any(inter(ga, gb) for gb in GB) for ga in GA) or not all(any(inter(ga, gb) for ga in GA) for gb in GB): return False, {}
    hol = {}
    for x in th[2:]:
        if head(x) != 'Cycle': continue
        cyc = x[1:]; es = [next(T for T in E if T['an'] == cyc[j] and T['bn'] == cyc[(j + 1) % len(cyc)]) for j in range(len(cyc))]
        U = S[cyc[0]]; hs, ha = {}, {}
        for s in U['X']:
            y = s
            for T in reversed(es): y = T['phi'][y]
            hs[s] = y
        for a in U['A']:
            y = a
            for T in es: y = T['iota'][y]
            ha[a] = y
        hinv = {v: k for k, v in ha.items()}   # spec Def 10.2: (phi, iota^-1) must lie in G
        if len(hinv) != len(ha) or (hs, hinv) not in G[cyc[0]]: return False, {}
        hol[tuple(cyc)] = (hs, ha)
    return True, hol
def ents(e): return {val(x[1]): val(x[2]) for x in e[1:]}
def kernel_of(M, kreq):
    th = M.raw[('TransferHive', kreq[1])]; sat = any(head(o) == 'Saturate' for o in kreq[2:])
    mem = [x[1] for x in th[2:] if head(x) == 'Member']; S = {n: msys(M, n) for n in mem}
    G = {n: (gauge(M, th, n, S[n]) if sat else [({x: x for x in S[n]['X']}, {m: m for m in S[n]['A']})]) for n in mem}
    if sat and any(head(x) == 'GaugeFrom' for x in th[2:]):   # wx-ex3-graded
        G = gauge_from(M, th, mem, S); need(G is not None, 'GaugeFrom transport around a cycle does not return the declared gauge')
    need(all(g is not None for g in G.values()), 'declared gauge is not a symmetry')
    al = {n: {(x, y): max(1 - max(tdist('RewardLawTV', S[n]['r'][(x, m)], S[n]['r'][(y, g[1][m])]) for m in S[n]['A']) for g in G[n]) for x in S[n]['X'] for y in S[n]['X']} for n in mem}   # wx-ex3-graded: d = RewardLawTV (spec Def 10.3, doc03 oracle)
    H = {((n, x), (n, y)): v for n in mem for (x, y), v in al[n].items()}
    for x in th[2:]:
        if head(x) != 'Edge': continue
        T = tload(M, x[1]); i, j = T['an'], T['bn']
        c = {(u, v): 1 - max(tdist('RewardLawTV', S[i]['r'][(u, m)], S[j]['r'][(v, T['iota'][m])]) for m in S[i]['A']) for u in S[i]['X'] for v in S[j]['X']}
        # wx-ex3-graded speed fix: max over (p, q) of min(al_i, c, al_j) taken in two stages (min distributes over max; same values)
        t = {(u, q): max(min(al[i][(u, p)], c[(p, q)]) for p in S[i]['X']) for u in S[i]['X'] for q in S[j]['X']} if sat else None
        for u in S[i]['X']:
            for v in S[j]['X']:
                k = max(min(t[(u, q)], al[j][(q, v)]) for q in S[j]['X']) if sat else c[(u, v)]
                H[((i, u), (j, v))] = H[((j, v), (i, u))] = k
    car = {n: S[n]['X'] for n in mem}; nodes = [(n, x) for n in mem for x in car[n]]; wt = {(n, x): Q(1, len(mem)) / len(car[n]) for n, x in nodes}
    need(all((a, b) in H for a in nodes for b in nodes), 'derived kernel not fully measured')
    return mem, car, nodes, wt, H
# ---- WX-FINDTRANSFERS (t-2026-12-16-mettadinc-wx-findtransfers): FindTransfers and TransportSkill, recomputed
def wxf_tr(M, an, bn, phi, iota):
    return dict(name=phi, a=msys(M, an), b=msys(M, bn), an=an, bn=bn, phi=cases(M, phi), iota=cases(M, iota))
def wxf_total(T):
    """None if phi maps every target state into the source states and iota every source method into the target methods"""
    for b in T['b']['X']:
        try: v = T['phi'][b]
        except (ValueError, KeyError): v = None
        if v not in T['a']['X']: return ('State', b)
    for a in T['a']['A']:
        try: v = T['iota'][a]
        except (ValueError, KeyError): v = None
        if v not in T['b']['A']: return ('Method', a)
    return None
def wxf_exact(M, T, met, wb):
    """(exact?, defect or None, total-failure, observer-failure, worst pair)"""
    nt = wxf_total(T)
    if nt: return False, None, nt, None, None
    obs, d, w = tcheck(M, T, met)
    return obs is None and d <= wb, d, None, obs, w
def replay_find(M, req, res, st):
    need(st == 'Checked', 'FindTransfers answers Checked only (an empty search is Checked with Count 0)')
    S, Tn, cs = req[1], req[2], req[3]; need(head(cs) == 'Candidates', 'no Candidates'); met, wb = metric(req), within(req)
    want, excl = [], {}
    for p in cs[1:]:
        T = wxf_tr(M, S, Tn, p[0], p[1]); ok, d, nt, obs, w = wxf_exact(M, T, met, wb)
        if ok: want.append((p[0], p[1], d))
        else: excl[(p[0], p[1])] = (T, d, nt, obs)
    V = field(res, 'Value'); got = [(field(c, 'StatePullback')[1], field(c, 'MethodPushforward')[1], rat(field(c, 'Defect')[1])) for c in field(V, 'Candidates')[1:]]
    need(got == want, 'candidate list differs (own: %s)' % [w[:2] for w in want])
    need(val(field(V, 'Count')[1]) == len(want) and val(field(V, 'Of')[1]) == len(cs) - 1, 'Count/Of differ')
    E = field(field(res, 'Evidence'), 'Excluded'); gx = {}
    for c in E[1:]: gx[(field(c, 'StatePullback')[1], field(c, 'MethodPushforward')[1])] = c
    need(set(gx) == set(excl), 'excluded set differs')
    for k, c in gx.items():
        T, d, nt, obs = excl[k]; W = field(c, 'Witness'); N = field(c, 'NotTotal')
        if N:
            need(nt is not None, '%s %s: NotTotal but the maps are total' % k)
            for kk, mp, dom in (('State', 'phi', T['a']['X']), ('Method', 'iota', T['b']['A'])):
                if field(N, kk):
                    e = val(field(N, kk)[1])
                    try: v = T[mp][e]
                    except (ValueError, KeyError): v = None
                    need(v not in dom, '%s %s: NotTotal witness is mapped inside' % k)
            continue
        need(nt is None and W is not None, '%s %s: no witness' % k)
        if field(W, 'Observer'): need(obs is not None and field(W, 'Observer')[1] == obs[0], 'observer witness differs'); continue
        b, a = val(field(W, 'State')[1]), val(field(W, 'Method')[1])
        dd = tdist(met, T['a']['r'][(T['phi'][b], a)], T['b']['r'][(b, T['iota'][a])])
        need(dd == d and rat(field(W, 'Defect')[1]) == d and d > wb, '%s %s: witness defect is not the maximum %s' % (k[0], k[1], d))
    return 'FindTransfers recomputed (%d of %d exact)' % (len(want), len(cs) - 1)
def replay_transport(M, req, res, st):
    need(st == 'Checked', 'TransportSkill answers Checked only')
    x, pi = req[1], req[2]
    if isinstance(x, str): Ts = [tload(M, x)]; ps = [[ 'CheckTransfer', x]]
    else:
        need(head(x) == 'Output' and x[2] == 'Transfer', 'transfer is not (Output D Transfer)'); p = M.derive[x[1]]
        if head(p) == 'CheckTransfer': ps = [p]
        else: need(head(p) == 'ComposeTransfers', 'premise is neither CheckTransfer nor ComposeTransfers'); ps = [M.derive[o[1]] for o in p[1:]]
        for q in ps: need(head(q) == 'CheckTransfer', 'composite premise is not a CheckTransfer')
        Ts = [tload(M, q[1]) for q in ps]
    for T, q in zip(Ts, ps):
        ok, d, nt, obs, w = wxf_exact(M, T, metric(q), within(q)); need(ok and d == 0, 'transfer %s is not exact' % T['name'])
    need(all(Ts[k]['bn'] == Ts[k + 1]['an'] for k in range(len(Ts) - 1)), 'transfers do not chain')
    A, B = Ts[0]['a'], Ts[-1]['b']; P = cases(M, pi); own = {}
    for y in B['X']:
        z = y
        for T in reversed(Ts): z = T['phi'][z]
        s = P[z]; need(s in A['A'], 'skill value outside the source methods'); ns = s
        for T in Ts: ns = T['iota'][ns]
        need(B['r'][(y, ns)] == A['r'][(z, s)], 'certified equality fails at %s' % (y,)); own[y] = ns
    V = field(res, 'Value'); TS = field(V, 'TransportedSkill')
    need(field(TS, 'Source')[1] == Ts[0]['an'] and field(TS, 'Target')[1] == Ts[-1]['bn'], 'source/target differ')
    need(ents(field(TS, 'Entries')) == own, 'transported skill table differs')
    same = field(A['d'], 'States') == field(B['d'], 'States') and field(A['d'], 'Methods') == field(B['d'], 'Methods'); C = field(V, 'Changed')
    need(bool(C) == same and bool(field(V, 'SameStateReward')) == same, 'Changed/SameStateReward listed iff the carriers coincide')
    if same:
        ch = [y for y in B['X'] if own[y] != P[y]]
        need([val(v) for v in field(C, 'States')[1:]] == ch and val(field(C, 'Count')[1]) == len(ch) and val(field(C, 'Of')[1]) == len(B['X']), 'changed states differ (own %d)' % len(ch))
        R = field(V, 'SameStateReward'); rd = [y for y in B['X'] if B['r'][(y, own[y])] != A['r'][(y, P[y])]]
        need(R is not None and [val(v) for v in field(R, 'States')[1:]] == rd and val(field(R, 'Differs')[1]) == len(rd) and val(field(R, 'Of')[1]) == len(B['X']), 'same-state reward comparison differs (own %d)' % len(rd))
    return 'TransportSkill recomputed (%d states)' % len(own)
def replay_transfer(M, req, res, st):
    h = head(req); ev = field(res, 'Evidence')
    if h == 'FindTransfers': return replay_find(M, req, res, st)
    if h == 'TransportSkill': return replay_transport(M, req, res, st)
    if h == 'KernelOf':   # review-1 F4: the construction certificate is recomputed entry by entry
        need(st == 'Checked', 'KernelOf replays Checked rows only')
        mem, car, nodes, wt, H = kernel_of(M, req)
        con = field(field(res, 'Evidence'), 'Construction'); need(con is not None, 'no construction certificate')
        nl = [node(n) for n in field(con, 'Nodes')[1:]]
        need(len(nl) == len(nodes) and set(nl) == set(nodes), 'node list differs')
        got = {}
        for e in field(con, 'Entries')[1:]: got[(node(e[1]), node(e[2]))] = e[3]
        need(len(got) == len(nodes) * (len(nodes) + 1) // 2, 'entry count differs')
        for (a, b), v in got.items(): need(v != 'Unmeasured' and val(v) == H[(a, b)], 'entry %s %s differs' % (a, b))
        rel = sum(1 for v in got.values() if val(v) == 1)
        need(val(field(con, 'Related')[1]) == rel and val(field(con, 'Unmeasured')[1]) == 0, 'Related/Unmeasured counts differ')
        return 'KernelOf construction recomputed (%d entries)' % len(got)
    if h == 'CheckTransfer':
        T = tload(M, req[1]); met = metric(req); obs, d, w = tcheck(M, T, met); wb = within(req)
        if st == 'Checked':
            need(obs is None and d <= wb, 'Checked but defect %s > bound %s / observer %s' % (d, wb, obs)); need(rat(field(field(res, 'Value'), 'Defect')[1]) == d, 'Value defect is not %s' % d)
            if any(head(o) == 'Within' for o in req[2:]): need(rat(field(field(res, 'Value'), 'Within')[1]) == wb, 'Value Within is not %s' % wb); return 'defect %s <= %s (%s)' % (d, wb, met)
            return 'exact transfer (%s)' % met
        need(obs is not None or d > wb, 'Refuted but the defect %s is within %s' % (d, wb)); W = field(ev, 'Witness')
        if field(W, 'Observer'):
            b = val(field(W, 'State')[1]); o = field(W, 'Observer')[1]; need(obs is not None and o == obs[0], 'observer witness differs')
            oa = [x for x in T['a']['d'][2:] if head(x) == 'Observe' and x[1] == o][0]; ob = [x for x in T['b']['d'][2:] if head(x) == 'Observe' and x[1] == o][0]
            need(cases(M, oa[2])[T['phi'][b]] != cases(M, ob[2])[b], 'observer witness is preserved'); return 'observer witness replayed'
        need(obs is None, 'observer failure not reported'); b, a = val(field(W, 'State')[1]), val(field(W, 'Method')[1])
        dd = tdist(met, T['a']['r'][(T['phi'][b], a)], T['b']['r'][(b, T['iota'][a])])
        need(dd == d and rat(field(W, 'Defect')[1]) == d, 'witness defect is not the maximum %s' % d); return 'defect witness replayed (%s)' % d
    if h == 'CheckValuePullback':
        T = tload(M, req[1]); bad = [b for b in T['b']['X'] if max(T['b']['r'][(b, m)] for m in T['b']['A']) != max(T['a']['r'][(T['phi'][b], a)] for a in T['a']['A'])]
        need((st == 'Checked') == (not bad), 'value pullback verdict differs'); return 'optimal values compared'
    if h == 'LibraryGap':
        need(st == 'Checked', 'LibraryGap replays Checked rows only'); T = tload(M, req[1]); B = T['b']
        g = max(max(B['r'][(b, m)] for m in B['A']) - max(B['r'][(b, T['iota'][a])] for a in T['a']['A']) for b in B['X'])
        need(rat(field(res, 'Value')[1]) == g, 'gap is %s' % g); return 'library gap recomputed'
    if h == 'ComposeTransfers':
        need(st == 'Checked', 'ComposeTransfers replays Checked rows only'); Ts, tot, mets = [], Q(0), set()
        for o in req[1:]:
            need(head(o) == 'Output' and o[2] == 'Transfer' and head(M.derive[o[1]]) == 'CheckTransfer', 'premise is not a CheckTransfer Derive')
            p = M.derive[o[1]]; T = tload(M, p[1]); obs, d, w = tcheck(M, T, metric(p)); need(obs is None and d <= within(p), 'premise %s is not Checked' % p[1]); Ts.append(T); tot += d
            if d: mets.add(metric(p))   # WX-TRANSFER D3: a defect-0 premise counts under every metric (doc03 l.2106-2108)
        need(len(mets) <= 1, 'non-exact premises use different metrics')
        need(all(Ts[k]['bn'] == Ts[k + 1]['an'] for k in range(len(Ts) - 1)), 'transfers do not chain')
        V = field(field(res, 'Value'), 'Transfer'); ph, io = {}, {}
        for x in Ts[-1]['b']['X']:
            y = x
            for T in reversed(Ts): y = T['phi'][y]
            ph[x] = y
        for a in Ts[0]['a']['A']:
            y = a
            for T in Ts: y = T['iota'][y]
            io[a] = y
        need(ents(field(field(V, 'StatePullback'), 'Entries')) == ph and ents(field(field(V, 'MethodPushforward'), 'Entries')) == io, 'composite maps differ')
        need(rat(field(V, 'Defect')[1]) == tot, 'composite defect is not the sum'); return 'Poly composition recomputed'
    if h == 'CheckTransferHive':
        ok, hol = thive(M, req[1]); need((st == 'Checked') == ok, 'transfer hive verdict differs (own: %s)' % ok)
        if ok:
            got = {tuple(x[1][1:]): (ents(field(field(x, 'States'), 'Entries')), ents(field(field(x, 'Methods'), 'Entries'))) for x in field(res, 'Value')[1:]}
            need(got == hol, 'holonomies differ')
        return 'transfer hive recomputed'
    raise AssertionError('no transfer rule for %s' % h)

def replay(M, req, res):
    st = field(res, 'Status')[1]; h = head(req)
    if h == 'CheckImplementation':
        L, eta = rat(req[2][1]), rat(req[2][2]); ok, w = M.worst(req[1], L, eta)
        if st == 'Checked':
            need(ok, 'Checked but pair %s violates the bound' % (w,))
            g = field(field(res, 'Value'), 'Grade'); need(g and (rat(g[1]), rat(g[2])) == (L, eta), 'Value Grade differs from the request')
            return 'affine bound over %d audited pairs' % len(M.dom(M.impl[req[1]]['Audit'])) ** 2
        need(st == 'Refuted' and not ok, 'Refuted but every audited pair meets the bound')
        wit = field(field(field(res, 'Evidence'), 'Witness'), 'Pair'); W = field(field(res, 'Evidence'), 'Witness')
        a, b = rat(field(wit, 'Audited')[1]), rat(field(wit, 'Reference')[1]); I = M.impl[req[1]]
        need(a in M.dom(I['Audit']) and b in M.dom(I['Audit']), 'witness pair is not audited')
        gap = M.dist(I['OutputDistance'], M.app(I['Actual'], a), M.app(I['Ideal'], b)); bound = L * M.dist(I['InputDistance'], a, b) + eta
        need(gap > bound, 'witness pair meets the bound'); need(rat(field(W, 'OutputGap')[1]) == gap and rat(field(W, 'Bound')[1]) == bound, 'witness numbers differ')
        return 'violating pair replayed'
    if h == 'ThenContracts':
        need(st == 'Checked', 'ThenContracts replays Checked rows only')
        prem = []
        for o in req[1:3]:
            need(head(o) == 'Output' and o[2] == 'Value' and o[1] in M.derive, 'premise is not (Output Derive Value)')
            p = M.derive[o[1]]; need(head(p) == 'CheckImplementation', 'premise is not CheckImplementation')
            L, eta = rat(p[2][1]), rat(p[2][2]); ok, w = M.worst(p[1], L, eta); need(ok, 'premise %s does not hold: %s' % (p[1], w)); prem.append((p[1], L, eta))
        (n1, L1, e1), (n2, L2, e2) = prem; I1, I2 = M.impl[n1], M.impl[n2]
        need(I1['OutputDistance'] == I2['InputDistance'], 'distances do not chain')
        for x in M.dom(I1['Audit']):
            for f in (I1['Ideal'], I1['Actual']): need(M.app(f, x) in M.dom(I2['Audit']), 'value of %s outside %s audit' % (f, n2))
        g = field(field(res, 'Value'), 'Grade'); need(g and (rat(g[1]), rat(g[2])) == (L2 * L1, L2 * e1 + e2), 'composite Grade is not Proposition 9.1')
        return 'Proposition 9.1 composite grade'
    if h in HIVE_OPS: return replay_hive(M, req, res, st)
    if h in TRANSFER_OPS: return replay_transfer(M, req, res, st)
    raise AssertionError('no replay rule for %s' % h)

def main(fx, out):
    forms = read_all(open(fx, encoding='utf-8').read()); fm = {f[1]: f for f in forms if head(f) == 'DC.Module'}; mods = {}
    bad = rows = 0
    for line in open(out, encoding='utf-8').read().splitlines():
        if ' => ' not in line: continue
        res = read_all(line.split(' => ', 1)[1])[0]; st = field(res, 'Status')[1]
        asr = field(res, 'Assurance'); rep = field(asr, 'Replayed') if asr else None
        _c = field(res, 'Claim') if isinstance(res, list) else None
        req0 = _c[1] if isinstance(_c, list) and len(_c) > 1 else None
        if req0 is None and st in ('Checked', 'Refuted'):   # review-2 F5: a verdict with an empty Claim is malformed; identify the request from the line
            try: _lq = read_all(line.split(' => ', 1)[0].split(' ', 1)[1])[0]
            except Exception: _lq = None
            if head(_lq) in ('KernelOf', 'CheckImplementation', 'ThenContracts') + HIVE_OPS + TRANSFER_OPS or isinstance(_lq, str):   # WX-TRANSFER-2: a named request (ex3 CandidatesCA) too
                rows += 1; bad += 1; print('REJECT    %s: %s verdict with an empty Claim' % (line.split(' => ')[0][:80], st)); continue
        if st in ('Checked', 'Refuted') and head(req0) == 'KernelOf' and (not rep or rep[1] != 'True'):   # review-2 F5: a KernelOf verdict must carry a replayable construction
            rows += 1; bad += 1; print('REJECT    %s: KernelOf %s without Replayed True' % (line.split(' => ')[0][:80], st)); continue
        if st not in ('Checked', 'Refuted') or not rep or rep[1] != 'True': continue
        mod = line.split(' ', 1)[0]; req = field(res, 'Claim')[1]
        if head(req) not in ('CheckImplementation', 'ThenContracts') + HIVE_OPS + TRANSFER_OPS: continue   # other milestones have their own replayers
        rows += 1
        try:
            if mod not in mods: mods[mod] = Mod(fm[mod], fm)
            need(not mods[mod].dup, '%s imports and redeclares %s: InvalidInput, not a verdict' % (mod, ','.join(mods[mod].dup)))
            print('ACCEPT    %s' % replay(mods[mod], req, res))
        except (AssertionError, ValueError, KeyError, IndexError, TypeError, ZeroDivisionError) as e:
            bad += 1; print('REJECT    %s: %s' % (line.split(' => ')[0][:80], e))
    print('replay_m6: %d rows, %d not accepted -> %s' % (rows, bad, 'PASS' if rows and not bad else 'FAIL'))
    return 1 if bad or not rows else 0
if __name__ == '__main__': sys.exit(main(sys.argv[1], sys.argv[2]))

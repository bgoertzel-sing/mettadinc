#!/usr/bin/env python3
"""Independent replay of the WX-SYM symbolic results (t-2026-12-16-mettadinc-wx-sym), called from replay_sym.py.

Shares no code with src/dcalc; stdlib only.  Map bodies are re-evaluated bit-sliced (class BS: one big int per
state bit, holding that bit for every state at once; the same BitVectors fragment as replay_sym.SymM.ev).  Replayed:
  - projection obligations (InduceExact / Defects): every Proof form is checked as in replay_sym.proofs_ok;
    every witness pair is replayed on plain integers; the Encode map is checked to be the stated bit
    projection and both obligations are spot-checked on random fibre pairs;
  - read-off tests (discrete quotients): one test per cone bit, each with its Proof, each spot-checked on
    random states; the class count is 2^bits on a full carrier (on a reach carrier: bounded by 2^bits,
    the reachable count itself is not recomputed, see wx_sym/REPORT.md);
  - cone enumerations: cone closure and observation support spot-checked, then all 2^K cone
    configurations enumerated, reach scope recomputed by breadth-first search, Moore rounds recomputed;
    Classes, Rounds, ConeConfigurations and ReachableConeConfigurations must agree."""
import random
from array import array
from replay import find, show, Fail, need

SPOT = 4096   # random states per spot check (fixed seeds: deterministic)

# ---- bit-sliced evaluation: a word of width w over n states is a list of w planes; plane k is an n-bit int whose
# bit s is bit k of the word at state s.  An untyped literal is ('L', value).
class BS:
    def __init__(self, S, n): self.S, self.n, self.F = S, n, (1 << n) - 1
    def planes(self, v, w):
        if isinstance(v, tuple): return [self.F if (v[1] >> k) & 1 else 0 for k in range(w)]
        need(len(v) <= w or not any(v[w:]), 'value wider than its carrier'); return (v + [0] * w)[:w]
    def ev(self, t, var, X):
        F = self.F
        if isinstance(t, str):
            if t == var: return list(X)
            need(t.isdigit(), 'unknown symbol %s' % t); return ('L', int(t))
        h = t[0]; a = lambda k: self.ev(t[k], var, X)
        def bit(v): return (F if v[1] & 1 else 0) if isinstance(v, tuple) else v[0]
        if h == 'BitAt': v = a(1); i = int(t[2]); need(not isinstance(v, tuple) and i < len(v), 'BitAt range'); return [v[i]]
        if h == 'Slice': v = a(1); i, j = int(t[2]), int(t[3]); need(not isinstance(v, tuple) and i <= j < len(v), 'Slice range'); return v[i:j + 1]
        if h == 'Gather':
            v = a(1); idx = [int(i) for i in t[2:]]; need(not isinstance(v, tuple) and idx and all(i < len(v) for i in idx), 'Gather range'); return [v[i] for i in idx]
        if h == 'SwapBits': v = list(a(1)); i, j = int(t[2]), int(t[3]); v[i], v[j] = v[j], v[i]; return v
        if h == 'RotateRange': v = list(a(1)); i, j = int(t[2]), int(t[3]); return v[:i] + [v[j]] + v[i:j] + v[j + 1:]
        if h == 'SetBit': v = list(a(1)); b = a(3); i = int(t[2]); need(i < len(v), 'SetBit range'); v[i] = bit(b); return v
        if h == 'Parity':
            r = 0
            for p in a(1): r ^= p
            return [r]
        if h == 'IsZero':
            r = 0
            for p in a(1): r |= p
            return [F ^ r]
        if h == 'Not': return [F ^ bit(a(1))]
        if h in ('And', 'Or', 'Xor'):
            p, q = a(1), a(2)
            if isinstance(p, tuple) and isinstance(q, tuple): return ('L', p[1] & q[1] if h == 'And' else p[1] | q[1] if h == 'Or' else p[1] ^ q[1])
            w = len(q) if isinstance(p, tuple) else len(p); p, q = self.planes(p, w), self.planes(q, w)
            return [x & y if h == 'And' else x | y if h == 'Or' else x ^ y for x, y in zip(p, q)]
        if h == 'Eq':
            p, q = a(1), a(2); w = max(len(x) for x in (p, q) if not isinstance(x, tuple)) if not (isinstance(p, tuple) and isinstance(q, tuple)) else 64
            r = F
            for x, y in zip(self.planes(p, w), self.planes(q, w)): r &= F ^ (x ^ y)
            return [r]
        if h == 'If':
            c = bit(a(1)); p, q = a(2), a(3)
            w = len(q) if isinstance(p, tuple) else len(p); p, q = self.planes(p, w), self.planes(q, w)
            return [(c & x) | ((F ^ c) & y) for x, y in zip(p, q)]
        raise Fail('Body operator %s outside the BitVectors fragment' % h)
    def apply(self, mname, X):
        m = self.S.map[mname]; return self.planes(self.ev(m['body'], m['var'], X), self.S.car[m['to']]['w'])
    def run(self, mach, X, word):
        for l in word: X = self.apply(self.S.act(mach, l), X)
        return X
    def rand(self, W, seed):
        g = random.Random(seed); return [g.getrandbits(self.n) for _ in range(W)]
    def lanes(self, P):
        """transpose planes (at most 64) into one int per state (array of 8-byte lanes)."""
        need(len(P) <= 64, 'more than 64 planes'); nb = (self.n + 7) // 8; V = 0
        for j, p in enumerate(P): V |= int.from_bytes(b''.join(LANE8[x] for x in p.to_bytes(nb, 'little')), 'little') << j
        r = array('Q'); r.frombytes(V.to_bytes(8 * 8 * nb, 'little')); return r[:self.n]

LANE8 = [b''.join((1 if (x >> k) & 1 else 0).to_bytes(8, 'little') for k in range(8)) for x in range(256)]

def proj(bits, X): return [X[b] for b in bits]

def spot(S, W, seed=7):
    B = BS(S, SPOT); return B, B.rand(W, seed)

def fibre_mates(B, bits, X, seed=11):
    """states agreeing with X on the given bits, random elsewhere."""
    R = B.rand(len(X), seed); bs = set(bits); return [X[i] if i in bs else R[i] for i in range(len(X))]

def bits_of(S, enc):
    """state bits read by a projection Encode map (Gather / Slice / BitAt of the variable), else None."""
    m = S.map[enc]; b = m['body']
    if isinstance(b, list) and len(b) >= 3 and b[1] == m['var']:
        if b[0] == 'Gather': return [int(i) for i in b[2:]]
        if b[0] == 'Slice': return list(range(int(b[2]), int(b[3]) + 1))
        if b[0] == 'BitAt': return [int(b[2])]
    return None

def ints(f): return [int(v) for v in f[1:]]

def check_update_witness(S, mach, enc, w):
    x, y = ints(find(w, 'Pair')); cx, cy = ints(find(w, 'Codes')); mp = S.act(mach, find(w, 'Action')[1])
    l, r = int(find(w, 'Left')[1]), int(find(w, 'Right')[1])
    need(x != y and S.apply(enc, x) == cx == cy == S.apply(enc, y), 'update witness pair does not share its code')
    need(S.apply(enc, S.apply(mp, x)) == l and S.apply(enc, S.apply(mp, y)) == r and l != r, 'update witness: the action does not split the codes')

def check_current_witness(S, mach, enc, w):
    x, y = ints(find(w, 'Pair')); cx, cy = ints(find(w, 'Codes')); om = dict(S.mach[mach]['obs'])[find(w, 'Observe')[1]]
    need(x != y and S.apply(enc, x) == cx == cy == S.apply(enc, y), 'current witness pair does not share its code')
    need(S.apply(om, x) == int(find(w, 'Left')[1]) != int(find(w, 'Right')[1]) == S.apply(om, y), 'current witness: observations do not differ')

def check_behavioral_witness(S, mach, enc, w):
    x, y = ints(find(w, 'Pair')); word = find(w, 'Word')[1:]; om = dict(S.mach[mach]['obs'])[find(w, 'Observe')[1]]
    need(x != y and S.apply(enc, x) == S.apply(enc, y), 'behavioral witness pair does not share its code')
    need(S.apply(om, S.run(mach, x, word)) != S.apply(om, S.run(mach, y, word)), 'behavioral witness: the word does not separate the pair')

def spot_obligations(S, mach, enc, bits, which):
    """random fibre pairs: same code -> same observations (Current) and same successor codes (Update)."""
    B, X = spot(S, S.W(mach)); Y = fibre_mates(B, bits, X)
    need(B.apply(enc, X) == proj(bits, X), 'Encode %s is not the projection onto its bits' % enc)
    if 'Current' in which:
        for p, om in S.mach[mach]['obs']: need(B.apply(om, X) == B.apply(om, Y), 'spot check: observation %s differs on a fibre' % p)
    if 'Update' in which:
        for l, mp in S.mach[mach]['act']: need(proj(bits, B.apply(mp, X)) == proj(bits, B.apply(mp, Y)), 'spot check: action %s splits a fibre' % l)

def replay_projection(S, req, env, st, proofs_ok):
    """InduceExact / Defects on a projection representation."""
    h = req[0]; rd = S.decl[req[1]]; mach = find(rd, 'Of')[1]; enc = find(rd, 'Encode')[1]; evd = find(env, 'Evidence')
    bits = bits_of(S, enc); need(bits is not None, 'Encode %s is not a bit projection' % enc)
    if h == 'InduceExact' and st == 'Refuted':
        ob = find(find(find(env, 'Value'), 'Refutation'), 'Obligation')[1]; w = find(evd, 'Witness')
        if ob == 'Update': check_update_witness(S, mach, enc, find(w, 'UpdateWitness'))
        else: need(ob == 'Current', 'unknown obligation %s' % ob); check_current_witness(S, mach, enc, find(w, 'CurrentWitness'))
        return 'ok'
    if h == 'InduceExact':
        cert = find(evd, 'Certificate'); need(ints(find(cert, 'Bits')) == bits, 'certificate bits differ from the Encode projection')
        proofs_ok(evd); v = find(find(env, 'Value'), 'ExactAbstraction')
        need(int(find(v, 'States')[1]) == 1 << len(bits) and find(v, 'Encode')[1] == enc, 'States/Encode differ from the projection')
        na, nt = ints(find(cert, 'ActingActions')); need(nt == len(S.mach[mach]['act']) and 0 <= na <= nt, 'ActingActions out of range')
        spot_obligations(S, mach, enc, bits, ('Current', 'Update')); return 'ok'
    if h == 'MeasureBehavioral' and st == 'Checked':   # review 1 note: a crisp behavioral defect of 1, attained by a replayed witness
        v = find(find(env, 'Value'), 'DefectMeasurement'); need(v is not None and find(v, 'Kind') == ['Kind', 'Behavioral'], 'MeasureBehavioral value malformed')
        d = ints(find(find(v, 'Defect'), 'Interval')); w = find(v, 'Witness')
        need(d == [1, 1] and w is not None, 'MeasureBehavioral: only a defect of 1 with a witness has a replay (a defect of 0 needs a proof)')
        need(find(evd, 'Witness') == w, 'MeasureBehavioral: the evidence witness differs from the value witness')
        check_behavioral_witness(S, mach, enc, w); return 'ok'
    need(h == 'Defects' and st == 'Checked', 'symbolic request %s has no replay' % h)
    val = find(find(env, 'Value'), 'Defects'); parts = {p[1]: p for p in evd[1:] if isinstance(p, list) and p[0] == 'Part'}
    zero = []
    for k in ('Current', 'Update', 'Behavioral'):
        d = ints(find(find(val, k), 'Interval')); p = parts.get(k); need(p is not None and d[0] == d[1] and d[0] in (0, 1), 'Defects part %s malformed' % k)
        wit = [x for x in p[2:] if x[0] in ('CurrentWitness', 'UpdateWitness', 'Witness')]
        if d[0] == 1:
            need(len(wit) == 1, 'Defects %s = 1 without a witness' % k)
            {'CurrentWitness': check_current_witness, 'UpdateWitness': check_update_witness, 'Witness': check_behavioral_witness}[wit[0][0]](S, mach, enc, wit[0])
        else: need(not wit, 'Defects %s = 0 with a witness' % k); zero.append(k)
    if zero: proofs_ok(evd); spot_obligations(S, mach, enc, bits, [k for k in zero if k != 'Behavioral'])
    return 'ok'

def reach_info(S, mach):
    rc = S.car[S.mach[mach]['states']]['reach']; return rc   # (reach machine, start state) or None

def replay_readoff(S, mach, env, cert, proofs_ok):
    """discrete quotient by read-off tests: bit b of the state = observation bit after a word (or its negation)."""
    W = S.W(mach); r = find(find(env, 'Value'), 'Refinement'); K = int(find(r, 'ConeBits')[1]); ncl = int(find(r, 'Classes')[1])
    need(find(r, 'Discrete') == ['Discrete', 'True'], 'read-off certificate without Discrete True')
    tests = find(cert, 'Tests')[1:]; tb = sorted(int(find(t, 'Bit')[1]) for t in tests)
    need(len(tb) == K and len(set(tb)) == K and all(0 <= b < W for b in tb), 'read-off tests do not cover every cone bit once')
    B, X = spot(S, W); obs = dict(S.mach[mach]['obs'])
    if K < W:   # review 1 F2: the bits outside the cone never matter, proved (ConeExact), not taken from BDD supports
        cx = find(cert, 'ConeExact'); need(cx is not None, 'read-off quotient on a cone narrower than the carrier without a ConeExact proof')
        need(ints(find(cx, 'Bits')) == tb, 'ConeExact bits differ from the read-off test bits')
        prs = [x for x in cx[1:] if isinstance(x, list) and x[0] == 'Proof']; rc = reach_info(S, mach)
        same = rc is not None and [m for _, m in S.mach[rc[0]]['act']] == [m for _, m in S.mach[mach]['act']]
        need(len(prs) == (2 if rc and not same else 1), 'ConeExact needs %d proof(s) (the machine%s), %d given' % (2 if rc and not same else 1, ' and the reach machine' if rc and not same else '', len(prs)))
        for x in prs: proofs_ok(['ConeExact', x])
        Y = fibre_mates(B, tb, X); Ra = S.mach[rc[0]]['act'] if rc else []
        for p, om in S.mach[mach]['obs']: need(B.apply(om, X) == B.apply(om, Y), 'spot check: observation %s reads outside the cone' % p)
        for l, mp in S.mach[mach]['act'] + Ra: need(proj(tb, B.apply(mp, X)) == proj(tb, B.apply(mp, Y)), 'spot check: action %s is not closed on the cone' % l)
    else: need(tb == list(range(W)), 'read-off tests do not cover every cone bit once')
    for t in tests:
        proofs_ok(t); b = int(find(t, 'Bit')[1]); o = find(t, 'Observe'); k = int(o[2]); neg = find(t, 'Reads')[1]
        need(neg in ('Plain', 'Negated'), 'Reads must be Plain or Negated')
        ov = B.apply(obs[o[1]], B.run(mach, X, find(t, 'Word')[1:])); need(k < len(ov), 'read-off observation bit out of range')
        need(ov[k] == (X[b] ^ B.F if neg == 'Negated' else X[b]), 'spot check: read-off test for bit %d fails' % b)
    if reach_info(S, mach) is None: need(ncl == 1 << K, 'a discrete quotient of the full carrier has 2^%d classes' % K)
    else: need(1 <= ncl <= 1 << K, 'reachable class count out of range')
    return 'ok'

def replay_cone(S, mach, env, cert, proofs_ok):
    """cone enumeration: closure spot check, all 2^K configurations, reach scope by BFS, Moore rounds."""
    W = S.W(mach); r = find(find(env, 'Value'), 'Refinement'); cone = ints(find(cert, 'Cone')); K = len(cone)
    need(K <= 20 and cone == sorted(set(cone)) and all(0 <= b < W for b in cone), 'cone malformed or too wide to replay')
    proofs_ok(cert); acts = S.mach[mach]['act']; rc = reach_info(S, mach); Ra = S.mach[rc[0]]['act'] if rc else []
    na, nt = ints(find(cert, 'ActingActions')); need(nt == len(acts) and 0 <= na <= nt, 'ActingActions out of range')
    B0, X0 = spot(S, W); Y0 = fibre_mates(B0, cone, X0)
    for p, om in S.mach[mach]['obs']: need(B0.apply(om, X0) == B0.apply(om, Y0), 'spot check: observation %s reads outside the cone' % p)
    for l, mp in acts + Ra: need(proj(cone, B0.apply(mp, X0)) == proj(cone, B0.apply(mp, Y0)), 'spot check: action %s is not closed on the cone' % l)
    n = 1 << K; B = BS(S, n); X = [0] * W
    for j, b in enumerate(cone):   # plane of cone bit j over the configurations s = 0..n-1: bit j of s
        h = 1 << j; q, P = ((1 << h) - 1) << h, 2 * h
        while P < n: q |= q << P; P *= 2
        X[b] = q
    obs = B.lanes([q for _, om in S.mach[mach]['obs'] for q in B.apply(om, X)])
    succ = [B.lanes(proj(cone, B.apply(mp, X))) for _, mp in acts if proj(cone, B.apply(mp, X)) != proj(cone, X)]
    need(len(succ) == na, 'acting actions on the cone: %d recomputed, %d stated' % (len(succ), na))
    scope = list(range(n))
    if rc:
        rs = [B.lanes(proj(cone, B.apply(mp, X))) for _, mp in Ra]
        s0 = sum(((rc[1] >> b) & 1) << j for j, b in enumerate(cone)); seen = {s0}; fr = [s0]
        while fr:
            nx = []
            for x in fr:
                for t in rs:
                    y = t[x]
                    if y not in seen: seen.add(y); nx.append(y)
            fr = nx
        scope = sorted(seen)
        need(int(find(r, 'ReachableConeConfigurations')[1]) == len(scope), 'reachable cone configurations: %d recomputed' % len(scope))
    need(int(find(r, 'ConeConfigurations')[1]) == n, 'ConeConfigurations differs from 2^%d' % K)
    ids = {}; blk = {s: ids.setdefault(obs[s], len(ids)) for s in scope}; ncl = len(ids); rounds = 0
    while True:
        ids = {}; nb = {s: ids.setdefault((blk[s],) + tuple(blk.get(t[s], -1) for t in succ), len(ids)) for s in scope}
        if len(ids) == ncl: break
        blk, ncl, rounds = nb, len(ids), rounds + 1
    need(int(find(r, 'Classes')[1]) == ncl, 'Classes: %d recomputed' % ncl)
    need(int(find(r, 'Rounds')[1]) == rounds, 'Rounds: %d recomputed' % rounds)
    return 'ok'
